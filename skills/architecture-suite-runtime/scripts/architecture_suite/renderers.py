"""Portable Mermaid, PlantUML and Markdown text plus shared-scene exports. Rasterization is strictly offline."""

from __future__ import annotations
import base64
from contextlib import ExitStack, contextmanager
import io
import json
import math
import os
import re
from pathlib import Path
import shutil
import sys
import tempfile
import time
from PIL import Image, ImageChops

try:  # optional: without Playwright, PNGs use an installed Chrome/Edge (ChromeCli)
    from playwright.sync_api import Error as BrowserError, sync_playwright
except ImportError:
    BrowserError = sync_playwright = None
from .scene import build_view_scene_elk, scene_collisions
from .aws import ASSETS, icon_bytes, verify_assets
from .emit import _claimed, edge_look, render_scene_drawio, render_scene_svg, render_scene_vsdx
from .model import VIEW_FOLDERS, deployment_view_id, slugify
from .overview_layout import (
    build_cloud_scene,
    build_overview_scene,
    normalize_overview_styles,
    panel_groups,
)
from .readability import layout_warnings, readability_findings, score_scene
from .report import _table, markdown_diagram, markdown_text
from .safety import SafetyError, contained_path, run_bounded, safe_text
from .style import (
    FONT_FAMILY,
    INK,
    NO_CALLER,
    ON_DARK,
    PATH,
    STANDARD,
    Look,
    box_style,
    claim_cue,
    element_visual,
    instances_text,
    service_name,
    summary_parts,
)

ARTIFACT_LEVELS = (
    "all",
    "system",
    "container",
    "component",
    "code",
    "overview",
    "deployment",
)
ARTIFACT_VIEW_TYPES = {
    "system": "context",
    "container": "container",
    "component": "component",
    "code": "code",
}
MAX_PNG_WIDTH = 6000
MAX_PNG_PIXELS = 24_000_000
MIN_PNG_SCALE = 0.5
EXTENSIONS = {"mermaid": "mmd", "drawio": "drawio", "png": "png", "svg": "svg", "visio": "vsdx", "plantuml": "puml", "markdown": "md"}


def normalize_artifact_level(level: str = "all") -> str:
    if level not in ARTIFACT_LEVELS:
        raise ValueError("Unknown artifact level")
    return level


def container_direction(model: dict) -> str:
    """The containers view's direction. Overview and deployment diagrams have no view of
    their own; every level that draws them keeps the containers view, so a model written
    with --direction reproduces them at any --level."""
    return next(
        (v.get("direction", "auto") for v in model["views"] if v["type"] == "container"),
        "auto",
    )


def directed_model(model: dict, direction: str | None) -> dict:
    """The model with every view set to `direction` (auto, down or right), if given."""
    if not direction:
        return model
    return {**model, "views": [{**v, "direction": direction} for v in model["views"]]}


SPLIT_ABOVE = 20  # containers in one view


def group_pages(model: dict, base: str, view: dict) -> list[tuple[str, dict]]:
    """One more page for each group of a containers view too large to read at once."""
    groups = {}
    for e in model["elements"]:
        if e["type"] == "container" and e["id"] in view["element_ids"]:
            groups.setdefault(e.get("group"), []).append(e["id"])
    if sum(map(len, groups.values())) <= SPLIT_ABOVE or len(groups.keys() - {None}) < 2:
        return []
    pages, taken = [], set()
    for name in groups:
        if name:
            ident = slugify(name)
            while ident in taken:
                ident += "-2"
            taken.add(ident)
            title = f"{model['system']['name']} · {name}"
            pages.append((f"{base}-{ident}", {**view, "id": f"{view['id']}-{ident}", "group": name, "title": title}))
    return pages


def diagram_specs(
    model: dict, overview_styles=None, level: str = "all"
) -> list[tuple[str, dict]]:
    normalize_artifact_level(level)
    shared = container_direction(model)
    specs = [
        (f"{VIEW_FOLDERS[v['type']]}/{v['id']}", v)
        for v in model["views"]
        if level == "all" or v["type"] == ARTIFACT_VIEW_TYPES.get(level)
    ]
    for base, view in list(specs):
        if view["type"] == "container":
            at = specs.index((base, view)) + 1
            specs[at:at] = group_pages(model, base, view)
    if level in {"all", "overview"}:
        specs.extend(
            (
                f"05-overview/overview-{s}",
                {
                    "type": "overview",
                    "style": s,
                    "id": "overview-" + s,
                    # Small-multiples panels keep their own directions; its text
                    # follows them when they agree and reads left to right otherwise.
                    "direction": "auto" if s == "small-multiples" else shared,
                },
            )
            for s in normalize_overview_styles(overview_styles)
        )
    if level in {"all", "deployment"} and model.get("deployment"):
        deployment = model["deployment"]
        placed = {i["environment"] for i in deployment["instances"]}
        # One view per environment with instances: 06-deployment/ for the shorthand's
        # `default`, 06-deployment-<env>/ for a named one.
        for env in deployment["environments"]:
            if env["id"] in placed:
                ident = deployment_view_id(env["id"])
                specs.append(
                    (
                        f"06-{ident}/{ident}",
                        {
                            "type": "deployment",
                            "id": ident,
                            "environment": env["id"],
                            "direction": shared,
                        },
                    )
                )
    return specs


def expected_artifact_paths(
    model: dict, formats: set[str], overview_styles=None, level: str = "all"
) -> list[str]:
    if not formats or set(formats) - set(EXTENSIONS):
        raise ValueError("Unsupported output format")
    return [
        base + "." + EXTENSIONS[f]
        for base, _ in diagram_specs(model, overview_styles, level)
        for f in sorted(formats)
    ]


def _scene(model, view, view_scenes=None, look: Look = STANDARD):
    direction = view.get("direction", "auto")
    if view["type"] == "overview":
        return build_overview_scene(model, view["style"], view_scenes, direction, look)
    if view["type"] == "deployment":
        return build_cloud_scene(model, direction, view.get("environment"), look)
    return build_view_scene_elk(model, view, look)


def _built(
    model: dict,
    overview_styles=None,
    level: str = "all",
    direction: str | None = None,
    look: Look = STANDARD,
) -> list:
    """(base, view, scene) for every spec, each scene built once; the small-multiples
    overview reuses the model views' scenes (they come first in diagram_specs). A
    `direction` overrides every diagram's own."""
    model = directed_model(model, direction)
    built, view_scenes = [], {}
    for base, view in diagram_specs(model, overview_styles, level):
        scene = _scene(model, view, view_scenes, look)
        if view["type"] not in {"overview", "deployment"}:
            view_scenes[view["id"]] = scene
        built.append((base, view, scene))
    return built


def _escaped(value):
    # Mermaid entity codes prevent labels from becoming syntax, directives, or HTML.
    return "".join(f"#{ord(c)};" if c in '"<>&{}[]|`\\\n\r#' else c for c in str(value))


def _quoted(value):
    return '"' + _escaped(value) + '"'


def _quoted_lines(lines):
    """A subgraph title: Mermaid draws it with white-space nowrap, so an encoded newline
    shows as a space; each line is escaped on its own and joined with a real line break."""
    return '"' + "<br/>".join(_escaped(line) for line in lines) + '"'


def _direction(view: dict, scene) -> str:
    """The scene's laid-out direction; scenes ELK did not lay out use the view's."""
    return scene.direction or view.get("direction", "auto")


def _text_title(scene) -> str:
    """The title of a text format, with the draft banner that the picture has below it."""
    return " · ".join(x for x in (scene.title, scene.banner) if x)


def render_mermaid(model: dict, view: dict, *, scene=None) -> str:
    """A portable flowchart with the picture's text, scopes, shapes, colours and arrows."""
    scene = scene or _scene(model, view)
    ids = {b.id: f"n{i}" for i, b in enumerate(scene.boxes)}
    children = {}
    for b in scene.boxes:
        children.setdefault(b.parent_id, []).append(b)
    lines = [
        # Front matter titles the diagram; a JSON string is valid YAML and stays text.
        "---",
        "title: " + json.dumps(_text_title(scene), ensure_ascii=False),
        "---",
        "%% Architecture Suite schema 3.1; portable layout is independent of ELK",
        # The direction ELK used carries over, so the text reads like the picture.
        "flowchart TB" if _direction(view, scene) == "down" else "flowchart LR",
    ]

    roles = {}  # role -> (its visual, the nodes that have it)

    def emit(boxes, indent):
        for b in boxes:
            if b.role == "frame":
                lines.append(
                    indent
                    + f"subgraph {ids[b.id]}[{_quoted_lines(ln.text for ln in b.label.lines)}]"
                )
                emit(children.get(b.id, []), indent + "  ")
                # Mermaid requires a member for an otherwise empty frame.
                if not children.get(b.id):
                    lines.append(
                        indent
                        + f"  {ids[b.id]}_empty[{_quoted('No established contents')}]"
                    )
                lines.append(indent + "end")
            else:
                text = _quoted(b.label.unwrapped())
                shape = box_style(b)[0]
                opening, closing = {
                    "cylinder": ("[(", ")]"),
                    "pill": ("([", "])"),
                    "figure": ("([", "])"),
                }.get(shape, ("[", "]"))
                lines.append(indent + f"{ids[b.id]}{opening}{text}{closing}")
                if visual := element_visual(b.element):
                    roles.setdefault(visual.kind, (visual, []))[1].append(ids[b.id])

    panels = panel_groups(scene)
    if panels:
        # Small multiples: one subgraph per panel (generated IDs never match a node ID).
        for number, (title, roots) in enumerate(panels):
            lines.append(f"  subgraph panel_{number}[{_quoted(title.label.plain())}]")
            emit(roots, "    ")
            lines.append("  end")
    else:
        emit(children.get(None, []), "  ")
    for edge in scene.edges:
        # A deployment link with no description or technology has no label: a bare arrow.
        text = f"|{_quoted(edge.label.label.unwrapped())}| " if edge.label else " "
        lines.append(
            f"  {ids[edge.source_id]} -->{text}{ids[edge.destination_id]}"
        )
    for kind, (visual, members) in roles.items():
        ink = ON_DARK if kind == "system" else INK
        lines.append(f"  classDef {kind} fill:{visual.fill},stroke:{visual.stroke},color:{ink}")
        lines.append(f"  class {','.join(members)} {kind}")
    path = [str(i) for i, edge in enumerate(scene.edges) if edge.steps]
    if path:
        lines.append(f"  linkStyle {','.join(path)} stroke:{PATH},stroke-width:{edge_look(scene, scene.edges[int(path[0])])[1]}px")
    # Claims that are not observed: a dotted outline or arrow, and text on the card.
    claimed = [ids[b.id] for b in scene.boxes if b.role != "frame" and _claimed(b)]
    links = [str(i) for i, edge in enumerate(scene.edges) if _claimed(edge)]
    if claimed:
        lines.append("  classDef claim stroke-dasharray:3 3")
        lines.append(f"  class {','.join(claimed)} claim")
    if links:
        lines.append(f"  linkStyle {','.join(links)} stroke-dasharray:3 3")
    return "\n".join(lines) + "\n"


def _puml_text(value) -> str:
    """A value that stays text inside a quoted PlantUML macro argument."""
    # Unicode escapes keep quotes, backslashes and creole tags (<b>) from becoming syntax,
    # and stop the preprocessor from running %functions() or expanding $variables.
    escapes = {
        '"': "<U+0022>",
        "\\": "<U+005C>",
        "%": "<U+0025>",
        "$": "<U+0024>",
        "<": "<U+003C>",
        ">": "<U+003E>",
        "\r": "",
        "\n": "\\n",
    }
    # safe_text first, as every other format does: redact credentials, drop control chars.
    return "".join(escapes.get(c, c) for c in safe_text(value or ""))


# C4-PlantUML macros: (plain, cylinder, pill) per element type.
PLANTUML_CARDS = {
    "container": ("Container", "ContainerDb", "ContainerQueue"),
    "component": ("Component", "ComponentDb", "ComponentQueue"),
    "code": ("Component", "ComponentDb", "ComponentQueue"),
}


def render_plantuml(model: dict, view: dict, *, scene=None) -> str:
    """C4-PlantUML text from the shared scene; PlantUML computes its own layout."""
    scene = scene or _scene(model, view)
    ids = {b.id: f"n{i}" for i, b in enumerate(scene.boxes)}
    children = {}
    for b in scene.boxes:
        children.setdefault(b.parent_id, []).append(b)
    deployment = view["type"] == "deployment"
    library = (
        "C4_Deployment"
        if deployment
        else "C4_Component"
        if view["type"] in {"component", "code", "overview"}
        else "C4_Container"
    )
    claims = any(_claimed(b) for b in scene.boxes) or any(_claimed(e) for e in scene.edges)
    lines = [
        "@startuml",
        "' Architecture Suite schema 3.1; PlantUML computes its own layout",
        "title " + _puml_text(_text_title(scene)),
        f"!include <C4/{library}>",
        "LAYOUT_TOP_DOWN()"
        if _direction(view, scene) == "down"
        else "LAYOUT_LEFT_RIGHT()",
    ]
    if claims:
        lines += [
            'AddElementTag("claim", $borderStyle=DashedLine(), '
            '$legendText="claim not observed (inferred, proposed or unknown)")',
            'AddRelTag("claim", $lineStyle=DashedLine(), '
            '$legendText="claim not observed (inferred, proposed or unknown)")',
        ]
        if any(b.role == "frame" and _claimed(b) for b in scene.boxes):
            # Boundaries take their own tag kind.
            lines.append(
                'AddBoundaryTag("claim", $borderStyle=DashedLine(), '
                '$legendText="claim not observed (inferred, proposed or unknown)")'
            )

    if any(e.steps for e in scene.edges):
        lines.append(
            f'AddRelTag("path", $lineColor="{PATH}", $textColor="{INK}", $lineThickness="3", '
            '$legendText="main path, in order")'
        )

    def args(*values, tagged=False, path=False):
        quoted = ", ".join(f'"{_puml_text(v)}"' for v in values)
        tags = "+".join(t for t, used in (("path", path), ("claim", tagged)) if used)
        return quoted + (f', $tags="{tags}"' if tags else "")

    def emit(boxes, indent):
        for b in boxes:
            element = b.element or {}
            alias = ids[b.id]
            name = element.get("name") or b.label.plain()
            if b.role == "frame":
                kind = element.get("type")
                tagged = _claimed(b)
                # A claim that is not observed keeps its status text and dashed tag.
                label = " ".join(x for x in (name, claim_cue(element)) if x)
                if deployment:
                    # Deployment_Node(alias, label, type, descr): the count is the description.
                    count = "\n".join(x for x in (instances_text(element), *element.get("notes", [])) if x)
                    opening = (
                        f"Deployment_Node({alias}, "
                        f"{args(label, kind or '', *([count] if count else []), tagged=tagged)})"
                    )
                elif kind == "software_system":
                    opening = f"System_Boundary({alias}, {args(label, tagged=tagged)})"
                elif kind == "container":
                    opening = f"Container_Boundary({alias}, {args(label, tagged=tagged)})"
                else:
                    opening = f"Boundary({alias}, {args(label, kind or '', tagged=tagged)})"
                lines.append(indent + opening + " {")
                emit(children.get(b.id, []), indent + "  ")
                lines.append(indent + "}")
                continue
            kind = element.get("type")
            cue = claim_cue(element)
            description = "\n".join(
                x
                for x in (
                    element.get("description") if "%c4Description%" in dict(b.label.rows) else "",
                    *element.get("members", []),
                    "Shown twice" if element.get("shown_twice") else "",
                    *element.get("notes", []),
                    NO_CALLER if element.get("unstarted") else "",
                    cue,
                )
                if x
            )
            tagged = _claimed(b)
            # The same parts as the card's one line, where neither repeats the other.
            technology = ", ".join(x for x in summary_parts(element) if x)
            if kind == "infrastructure_node":
                # C4_Deployment's Node(alias, label, type, description): the role is the type.
                macro = "Node"
                text = "\n".join(x for x in (technology, description) if x)
                body = args(name, element.get("kind", ""), text, tagged=tagged)
            elif kind in PLANTUML_CARDS:
                shape = {"cylinder": 1, "pill": 2}.get(box_style(b)[0], 0)
                macro = PLANTUML_CARDS[kind][shape]
                body = args(name, technology, description, tagged=tagged)
            else:
                macro = "Person" if kind == "person" else "System"
                macro += "_Ext" if element.get("external") or kind == "trigger" else ""
                # These macros take no technology, so the product leads the description.
                text = "\n".join(x for x in (technology, description) if x)
                body = args(name, text, tagged=tagged)
            lines.append(indent + f"{macro}({alias}, {body})")

    panels = panel_groups(scene)
    if panels:
        # Small multiples: one rectangle per panel (generated IDs never match a node alias).
        for number, (title, roots) in enumerate(panels):
            lines.append(f'rectangle "{_puml_text(title.label.plain())}" as panel_{number} {{')
            emit(roots, "  ")
            lines.append("}")
    else:
        emit(children.get(None, []), "")
    for edge in scene.edges:
        text = edge.label.label.unwrapped() if edge.label else ""
        lines.append(
            f"Rel({ids[edge.source_id]}, {ids[edge.destination_id]}, "
            + args(text, tagged=_claimed(edge), path=bool(edge.steps))
            + ")"
        )
    lines += ["SHOW_LEGEND()", "@enduml"]
    return "\n".join(lines) + "\n"


def render_markdown(model: dict, view: dict, *, scene=None) -> str:
    """The Mermaid diagram with tables of the elements and flows that this view draws."""
    scene = scene or _scene(model, view)
    references = evidence_references(model)
    relationships = {r["id"]: r for r in model["relationships"]}
    boxes = {b.id: b for b in scene.boxes if b.element}

    def key(box) -> str:
        """One row for a card shown twice, or for an element in several small multiples."""
        e = box.element
        if e["type"] == "group":  # its id is unique only in its own panel
            return box.id
        return e["element_id"] if e.get("shown_twice") and "element_id" in e else e["id"]

    def around(box) -> list[str]:
        """The names of the frames around a box, outermost first."""
        names = []
        while box := boxes.get(box.parent_id):
            names.insert(0, box.element["name"])
        return names

    namesakes = {}
    for box in boxes.values():
        namesakes.setdefault((box.role == "frame", box.element["name"]), []).append(box)

    def name(ident) -> str:
        """The box's name, with the frames that tell it from others of that name."""
        if not (box := boxes.get(ident)):
            return ""
        text = box.element["name"]
        same = namesakes[box.role == "frame", text]
        if len({key(b) for b in same}) == 1:
            return text
        shared = len(os.path.commonprefix([around(b) for b in same]))
        place = " > ".join(around(box)[shared:])
        return f"{text} ({place})" if place else text

    def claim(item) -> tuple:
        ids = item.get("evidence_ids", [])
        flow = relationships.get(item.get("linked_relationship_id"))
        if flow and not ids and item.get("status") == flow.get("status"):
            ids = flow.get("evidence_ids", [])  # the claim is that of the flow it draws
        return item.get("status"), "; ".join(references.get(i, i) for i in ids)

    elements, flows = {}, {}
    for box in boxes.values():
        e = box.element
        elements.setdefault(
            key(box),
            (
                e["name"],
                ("external " if e.get("external") else "") + e["type"].replace("_", " "),
                name(box.parent_id),
                e.get("technology"),
                service_name(e),
                e.get("description"),
                *claim(e),
            ),
        )
    for edge in scene.edges:
        if not (r := edge.element):
            continue
        # A deployment link has its own claim; a merged C4 arrow has one for each flow.
        for number, flow in enumerate(("environment" not in r and r.get("flows")) or [r]):
            flows.setdefault(
                (r["id"], number),
                (
                    name(edge.source_id),
                    name(edge.destination_id),
                    flow.get("description"),
                    flow.get("technology"),
                    *claim(flow),
                ),
            )
    lines = markdown_diagram(
        _text_title(scene), render_mermaid(model, view, scene=scene), scene.subtitle
    )
    for heading, columns, rows in (
        (
            "Elements",
            ("Name", "Type", "Inside", "Technology", "Cloud service", "Description", "Status", "Evidence"),
            elements,
        ),
        ("Flows", ("From", "To", "Description", "Technology", "Status", "Evidence"), flows),
    ):
        if rows:
            lines += ["", "## " + heading, ""]
            lines += _table(columns, [tuple(map(markdown_text, row)) for row in rows.values()])
    return "\n".join(lines) + "\n"


def render_svg(model: dict, view: dict) -> str:
    return render_scene_svg(_scene(model, view))


def layout_measurements(
    model: dict, overview_styles=None, level: str = "all", direction: str | None = None
) -> dict:
    return {
        base: {"width": scene.width, "height": scene.height, **score_scene(scene)}
        for base, _, scene in _built(model, overview_styles, level, direction)
    }


def layout_report(
    model: dict,
    overview_styles=None,
    level: str = "all",
    direction: str | None = None,
    look: Look = STANDARD,
) -> dict:
    return _layout_report(_built(model, overview_styles, level, direction, look))


def _layout_report(built) -> dict:
    """Verification for already-built (base, view, scene) triples."""
    results = {}
    for base, view, scene in built:
        results[base] = {
            "findings": scene_collisions(scene) + readability_findings(scene),
            # Reported to the user but not part of "ok", so they never block publishing.
            "warnings": layout_warnings(scene),
            **score_scene(scene),
        }
    return {"ok": not any(v["findings"] for v in results.values()), "diagrams": results}


BROWSER_CHOICES = ("auto", "resvg", "playwright", "chrome", "chrome-cli")
BROWSER_HELP = (
    "No usable browser for PNG export; run python -m playwright install chromium, "
    "or install Google Chrome or Microsoft Edge"
)
LAUNCH_ARGS = [
    "--disable-background-networking",
    "--disable-component-update",
    "--no-proxy-server",
]


def browser_choice() -> str:
    """The ARCHITECTURE_SUITE_BROWSER setting (the CLI's --browser)."""
    choice = os.environ.get("ARCHITECTURE_SUITE_BROWSER", "auto")
    if choice not in BROWSER_CHOICES:
        raise SafetyError(
            "ARCHITECTURE_SUITE_BROWSER must be auto, resvg, playwright, chrome or chrome-cli"
        )
    return choice


def _browser_setting() -> str:
    """The choice that picks a real browser; resvg is not one, so it means auto here."""
    choice = browser_choice()
    return "auto" if choice == "resvg" else choice


def _system_chrome_candidates() -> list[Path]:
    if sys.platform == "win32":
        roots = [
            os.environ.get(name)
            for name in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")
        ]
        return [
            Path(root) / exe
            for exe in (
                "Google/Chrome/Application/chrome.exe",
                "Microsoft/Edge/Application/msedge.exe",
            )
            for root in roots
            if root
        ]
    if sys.platform == "darwin":
        return [
            Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
            Path("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"),
        ]
    names = (
        "google-chrome",
        "google-chrome-stable",
        "chromium",
        "chromium-browser",
        "microsoft-edge",
    )
    return [Path(found) for found in map(shutil.which, names) if found]


def find_system_chrome() -> Path | None:
    """An installed Chrome or Edge: ARCHITECTURE_SUITE_CHROME, else the usual locations."""
    override = os.environ.get("ARCHITECTURE_SUITE_CHROME")
    if override:
        path = Path(override).expanduser()
        if not path.is_file():
            raise SafetyError(f"ARCHITECTURE_SUITE_CHROME is not a file: {path}")
        return path
    return next((path for path in _system_chrome_candidates() if path.is_file()), None)


def _playwright_api():
    return None if sync_playwright is None else (sync_playwright, BrowserError)


def _bundled_chromium(p) -> Path | None:
    path = Path(p.chromium.executable_path)
    return path if path.is_file() else None


def _resolve_browser(choice, api, bundled):
    """(engine, executable) for this choice, or None when no browser is usable.

    auto prefers Playwright's own Chromium, then Playwright driving an installed
    Chrome/Edge, then that browser's own headless mode when Playwright is missing.
    """
    if api is None and choice in {"playwright", "chrome"}:
        raise SafetyError(
            f"--browser {choice} needs the playwright package; rerun bootstrap "
            "or use --browser chrome-cli"
        )
    if choice == "playwright" or (choice == "auto" and bundled is not None):
        return ("playwright", bundled) if bundled is not None else None
    system = find_system_chrome()
    if system is None:
        return None
    return ("chrome-cli" if api is None else "chrome"), system


class ChromeCli:
    """Chrome or Edge driven through its own headless screenshot mode, without Playwright.

    Compared with Playwright, offline is enforced by the page's CSP and a DNS block
    rather than request routing, rendering waits a fixed virtual-time budget rather
    than for document.fonts.ready, and each screenshot starts a new browser.
    """

    def __init__(self, executable: Path):
        self.executable = Path(executable)

    # Headless Chrome paints only part of a short window (an 80 px tall window paints
    # 2 rows), so small captures use a larger window and are cropped afterwards.
    MIN_WINDOW = 400

    def screenshot(
        self, html: str, width: int, height: int, *, transparent: bool = False
    ) -> bytes:
        window = (max(width, self.MIN_WINDOW), max(height, self.MIN_WINDOW))
        folder = Path(tempfile.mkdtemp(prefix="architecture-suite-chrome-"))
        try:
            page, output = folder / "page.html", folder / "page.png"
            page.write_text(html, encoding="utf-8")
            run_bounded(
                [
                    str(self.executable),
                    "--headless",
                    "--disable-gpu",
                    "--hide-scrollbars",
                    "--no-first-run",
                    "--no-default-browser-check",
                    "--disable-extensions",
                    *LAUNCH_ARGS,
                    "--host-resolver-rules=MAP * ~NOTFOUND",
                    f"--user-data-dir={folder / 'profile'}",
                    f"--window-size={window[0]},{window[1]}",
                    "--default-background-color="
                    + ("00000000" if transparent else "ffffffff"),
                    "--virtual-time-budget=5000",
                    f"--screenshot={output}",
                    page.as_uri(),
                ],
                timeout_seconds=60.0,
            )
            if not output.is_file():
                raise SafetyError("Headless Chrome wrote no screenshot")
            with Image.open(output) as image:
                if image.size != window:
                    raise SafetyError(
                        f"Headless Chrome screenshot is {image.size}, expected {window}"
                    )
                if window == (width, height):
                    return output.read_bytes()
                buffer = io.BytesIO()
                image.crop((0, 0, width, height)).save(buffer, format="PNG")
                return buffer.getvalue()
        finally:
            _remove_tree(folder)


def _remove_tree(folder: Path, attempts: int = 10) -> None:
    """Remove a ChromeCli temp folder, waiting briefly for browser processes to
    release profile files (Windows refuses to delete files that are still open)."""
    for _ in range(attempts - 1):
        try:
            shutil.rmtree(folder)
            return
        except FileNotFoundError:
            return
        except OSError:
            time.sleep(0.2)
    shutil.rmtree(folder, ignore_errors=True)


def _chrome_cli(executable: Path | None = None) -> ChromeCli:
    executable = executable or find_system_chrome()
    if executable is None:
        raise SafetyError(BROWSER_HELP)
    return ChromeCli(executable)


class Resvg:
    """Rasterizes SVG with resvg, without a browser (the default PNG engine).

    resvg ignores the SVG's CSS @font-face, so Inter is loaded from the TTF files and the
    font stack (Suite, Arial, sans-serif) falls through to sans-serif, set to Inter.
    resvg reads local files named by an href, so anything but a data: URI or an
    in-document #reference is refused, as the browser page's CSP does.
    """

    _NESTED = re.compile(
        r'(<image\b[^>]*?\bwidth="([\d.]+)"[^>]*?\bhref=")data:image/svg\+xml;base64,([^"]+)"'
    )
    _EXTERNAL = re.compile(
        r"""\bhref\s*=\s*["'](?!data:|#)|url\(\s*["']?(?!data:|#)""", re.IGNORECASE
    )

    def __init__(self):
        try:
            import resvg_py
        except ImportError as error:
            raise SafetyError(
                "PNG export needs the resvg_py package; rerun bootstrap"
            ) from error
        self._render = resvg_py.svg_to_bytes
        self._icons: dict[tuple[str, int], str] = {}

    def _raster_icons(self, svg: str, width: int) -> str:
        """Nested SVG icons become PNGs at twice their drawn size: resvg gives each
        nested SVG image a layer as large as the whole canvas, which took a 9 MP
        deployment view from 1.4 s to 10 s."""
        root = re.search(r'<svg\b[^>]*?\bwidth="([\d.]+)"', svg)
        scale = width / float(root.group(1)) if root else 1.0

        def swap(match):
            side = max(1, round(2 * float(match.group(2)) * scale))
            key = (match.group(3), side)
            if key not in self._icons:
                icon = base64.b64decode(match.group(3)).decode("utf-8")
                png = self.png(icon, side, side, transparent=True)
                self._icons[key] = base64.b64encode(png).decode()
            return f'{match.group(1)}data:image/png;base64,{self._icons[key]}"'

        return self._NESTED.sub(swap, svg)

    def png(self, svg: str, width: int, height: int, *, transparent=False) -> bytes:
        svg = re.sub(r"</?a\b[^>]*>", "", svg)  # a link means nothing in a picture
        if self._EXTERNAL.search(svg):
            raise SafetyError("SVG refers to an external resource; refusing to rasterize")
        svg = self._raster_icons(svg, width)
        try:
            with tempfile.TemporaryDirectory() as empty:
                data = self._render(
                    svg_string=svg,
                    width=width,
                    height=height,
                    background=None if transparent else "#ffffff",
                    skip_system_fonts=True,
                    font_files=[str(ASSETS / "font.ttf"), str(ASSETS / "font-semibold.ttf")],
                    sans_serif_family=FONT_FAMILY,
                    resources_dir=empty,
                )
        except ValueError as error:
            raise SafetyError(f"resvg could not render the SVG: {error}") from error
        with Image.open(io.BytesIO(data)) as image:
            if image.size == (width, height):
                return data
            # resvg rounds a fractional drawing size down, the caller's size is rounded
            # up (as a browser viewport is): pad the 1 px margin.
            fill = (0, 0, 0, 0) if transparent else (255, 255, 255, 255)
            canvas = Image.new("RGBA", (width, height), fill)
            canvas.paste(image.convert("RGBA"), (0, 0))
            out = io.BytesIO()
            canvas.save(out, "PNG")
            return out.getvalue()


@contextmanager
def raster_page():
    """What PNG and Visio icon export draw with: resvg for auto and resvg, otherwise
    the chosen browser. auto falls back to a browser when resvg_py is missing."""
    choice = browser_choice()
    if choice in {"auto", "resvg"}:
        try:
            engine = Resvg()
        except SafetyError:
            if choice == "resvg":
                raise
        else:
            yield engine
            return
    with browser_page() as page:
        yield page


@contextmanager
def browser_page():
    """A real browser page: Playwright, or a ChromeCli without Playwright. ELK layout
    without Node and --browser playwright|chrome|chrome-cli PNG export use it."""
    choice = _browser_setting()
    api = None if choice == "chrome-cli" else _playwright_api()
    if api is None:
        _resolve_browser(choice, api, None)  # explains a missing playwright package
        yield _chrome_cli()
        return
    sync_playwright, BrowserError = api
    fallback = None
    try:
        with sync_playwright() as p:
            found = _resolve_browser(choice, api, _bundled_chromium(p))
            if found is None:
                raise SafetyError(
                    "Local Chromium unavailable; run python -m playwright install chromium"
                    if choice == "playwright"
                    else BROWSER_HELP
                )
            engine, executable = found

            def launch(engine, executable):
                return p.chromium.launch(
                    headless=True,
                    executable_path=None if engine == "playwright" else str(executable),
                    args=LAUNCH_ARGS,
                )

            try:
                browser = launch(engine, executable)
            except BrowserError:
                if choice != "auto":
                    raise
                browser = None
                if engine == "playwright":
                    # auto means "the first that works": only now look for an
                    # installed browser, so a stale override cannot break Chromium.
                    system = find_system_chrome()
                    if system is None:
                        raise
                    engine, executable = "chrome", system
                    try:
                        browser = launch(engine, executable)
                    except BrowserError:
                        pass
                if browser is None:
                    fallback = executable  # the installed browser's own CLI
            if browser is not None:
                try:
                    context = browser.new_context(offline=True, device_scale_factor=1)
                    context.route("**/*", lambda route: route.abort())
                    yield context.new_page()
                finally:
                    browser.close()
    except BrowserError as exc:
        raise SafetyError(
            "Local browser unavailable or rendering failed; run python -m playwright "
            "install chromium, or use --browser chrome with Google Chrome or Microsoft Edge"
        ) from exc
    if fallback is not None:
        yield _chrome_cli(fallback)


def find_browser() -> Path | None:
    """The browser executable browser_page() will use, or None when there is none."""
    choice = _browser_setting()
    api = None if choice == "chrome-cli" else _playwright_api()
    if api is None:
        found = _resolve_browser(choice, api, None)
    else:
        with api[0]() as p:
            found = _resolve_browser(choice, api, _bundled_chromium(p))
    return found[1] if found else None


def validate_png(path: Path) -> tuple[int, int]:
    with Image.open(path) as im:
        im.load()
        if (
            im.format != "PNG"
            or min(im.size) < 10
            or im.width > MAX_PNG_WIDTH
            or im.width * im.height > MAX_PNG_PIXELS
        ):
            raise SafetyError("Invalid PNG dimensions or format")
        rgb = im.convert("RGB")
        diff = ImageChops.difference(rgb, Image.new("RGB", rgb.size, "white")).convert(
            "L"
        )
        ink = sum(count for value, count in enumerate(diff.histogram()) if value > 20)
        if ink / (im.width * im.height) < 0.002:
            raise SafetyError("PNG is blank or nearly blank")
        return im.size


def render_svg_png(
    svg_file: str | Path, png_file: Path, width: float, height: float, *, page=None
) -> None:
    svg = (
        svg_file.read_text(encoding="utf-8") if isinstance(svg_file, Path) else svg_file
    )
    path = png_file
    width, height = math.ceil(width), math.ceil(height)
    # Large overviews are shrunk to fit the caps, but not below half size (text gets unreadable).
    scale = min(
        1, MAX_PNG_WIDTH / max(width, 1), math.sqrt(MAX_PNG_PIXELS / max(width * height, 1))
    )
    if min(width, height) <= 0 or scale < MIN_PNG_SCALE:
        raise SafetyError(
            f"{Path(png_file).name} ({width}x{height}) exceeds PNG size limits "
            f"({MAX_PNG_WIDTH} px wide, {MAX_PNG_PIXELS // 1_000_000} MP) even at half size; "
            "use --format mermaid,svg,drawio for this view, or a smaller --overview-style "
            "such as executive"
        )
    fit = ""
    if scale < 1:
        width, height = math.floor(width * scale), math.floor(height * scale)
        fit = f"<style>body>svg{{display:block;width:{width}px;height:{height}px}}</style>"

    html = (
        '<html><head><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; img-src data:; font-src data:; style-src \'unsafe-inline\'">'
        + fit
        + '</head><body style="margin:0">'
        + svg
        + "</body></html>"
    )

    def capture(active):
        if isinstance(active, Resvg):
            path.write_bytes(active.png(svg, width, height))
            return
        if isinstance(active, ChromeCli):
            path.write_bytes(active.screenshot(html, width, height))
            return
        active.set_viewport_size({"width": width, "height": height})
        active.set_content(
            html,
            wait_until="load",
            timeout=30000,
        )
        active.evaluate(
            "async () => { await document.fonts.ready; await Promise.all([...document.images].map(i=>i.decode().catch(()=>{}))); }"
        )
        active.screenshot(path=str(path), animations="disabled", timeout=30000)

    if page is None:
        with raster_page() as active:
            capture(active)
    else:
        capture(page)
    validate_png(path)


def rasterize_icons(scene, page) -> dict[str, bytes]:
    """PNG copies of the scene's SVG icons at twice their largest drawn size."""
    sizes = {}
    for box in scene.boxes:
        if box.label.icon:
            sizes[box.label.icon] = max(sizes.get(box.label.icon, 0), box.label.icon_size)
    for item in scene.legend:
        if item.icon:
            sizes.setdefault(item.icon, 20)
    icons = {}
    for name, size in sorted(sizes.items()):
        side = 2 * size
        uri = base64.b64encode(icon_bytes(name)).decode()
        html = (
            '<html><head><meta http-equiv="Content-Security-Policy" '
            "content=\"default-src 'none'; img-src data:; style-src 'unsafe-inline'\">"
            '</head><body style="margin:0">'
            f'<img src="data:image/svg+xml;base64,{uri}" width="{side}" height="{side}" '
            'style="display:block"></body></html>'
        )
        if isinstance(page, Resvg):
            icons[name] = page.png(icon_bytes(name).decode("utf-8"), side, side, transparent=True)
            continue
        if isinstance(page, ChromeCli):
            icons[name] = page.screenshot(html, side, side, transparent=True)
            continue
        page.set_viewport_size({"width": side, "height": side})
        page.set_content(
            html,
            wait_until="load",
            timeout=30000,
        )
        page.evaluate(
            "async () => { await Promise.all("
            "[...document.images].map(i=>i.decode().catch(()=>{}))); }"
        )
        icons[name] = page.screenshot(
            omit_background=True, animations="disabled", timeout=30000
        )
    return icons


def evidence_references(model: dict) -> dict[str, str]:
    """Evidence id -> its reference, for exporters that carry evidence on each shape."""
    # A reference is optional in the model; without one the id stands for itself.
    return {e["id"]: e.get("reference") or e["id"] for e in model.get("evidence", [])}


def scene_vsdx(scene, *, page=None, evidence=None) -> bytes:
    """Visio export; icons are rasterized offline, only when the scene has some."""
    if not any(box.label.icon for box in scene.boxes):
        return render_scene_vsdx(scene, evidence=evidence)
    if page is None:
        with raster_page() as active:
            return render_scene_vsdx(scene, rasterize_icons(scene, active), evidence)
    return render_scene_vsdx(scene, rasterize_icons(scene, page), evidence)


def render_artifacts(
    model: dict,
    output: Path,
    formats: set[str],
    overview_styles=None,
    level: str = "all",
    *,
    allow_layout_findings: bool = False,
    direction: str | None = None,
    look: Look = STANDARD,
) -> dict:
    """Write the artifacts, building each scene once; returns the layout verification.
    A `direction` overrides every diagram's reading direction."""
    verify_assets()
    expected_artifact_paths(model, formats, overview_styles, level)
    built = _built(model, overview_styles, level, direction, look)
    verification = _layout_report(built)
    if not verification["ok"] and not allow_layout_findings:
        raise SafetyError(
            "Layout verification failed; inspect verify findings before publishing"
        )
    with ExitStack() as stack:
        page = stack.enter_context(raster_page()) if "png" in formats else None
        for base, view, scene in built:
            for fmt in sorted(formats):
                path = contained_path(output, base + "." + EXTENSIONS[fmt])
                path.parent.mkdir(parents=True, exist_ok=True)
                if fmt == "visio":
                    # Icon-free drawings need no rasterizing; share one engine otherwise.
                    if page is None and any(b.label.icon for b in scene.boxes):
                        page = stack.enter_context(raster_page())
                    path.write_bytes(
                        scene_vsdx(scene, page=page, evidence=evidence_references(model))
                    )
                elif fmt == "png":
                    render_svg_png(
                        render_scene_svg(scene),
                        path,
                        scene.width,
                        scene.height,
                        page=page,
                    )
                else:
                    content = (
                        render_mermaid(model, view, scene=scene)
                        if fmt == "mermaid"
                        else render_plantuml(model, view, scene=scene)
                        if fmt == "plantuml"
                        else render_markdown(model, view, scene=scene)
                        if fmt == "markdown"
                        else render_scene_drawio(scene, evidence_references(model))
                        if fmt == "drawio"
                        else render_scene_svg(scene)
                    )
                    path.write_text(content, encoding="utf-8", newline="\n")
    return verification


def write_rendered_artifacts(*args, **kwargs) -> list[str]:
    verification = render_artifacts(*args, **kwargs)
    return [
        f"{base}: {finding['code']}: {', '.join(finding.get('elements', []))}"
        for base, value in verification["diagrams"].items()
        for finding in value["findings"]
    ]
