"""Structured scenarios independent of canonical C4 views."""

from .safety import safe_text
from .scene import Scene, Box, Edge, header, place_frame_titles, place_legend
from .style import BODY, FRAME, INK, MUTED, Label, TextLine, element_icon, element_role, wrap_to_width

GROUPS = {"alt", "opt", "loop", "par"}
# Sequence spacing: between messages, around frames, inside frames, and per nesting level.
STEP_GAP, FRAME_GAP, FRAME_PAD, FRAME_INSET = 90, 40, 20, 12


def validate_scenario(scenario, model):
    if (
        not isinstance(scenario, dict)
        or scenario.get("schema_version") != "architecture-scenario/v1"
        or not isinstance(scenario.get("name"), str)
        or not isinstance(scenario.get("participants"), list)
        or not scenario["participants"]
        or len(set(scenario["participants"])) != len(scenario["participants"])
    ):
        raise ValueError("Expected scenario/v1 name and unique participants")
    ids = {e["id"] for e in model["elements"]}
    unknown = [p for p in scenario["participants"] if p not in ids]
    if unknown:
        valid = sorted(ids)
        more = f" (and {len(valid) - 20} more)" if len(valid) > 20 else ""
        raise ValueError(
            "Unknown scenario participant: "
            + ", ".join(repr(str(p)) for p in unknown)
            + "; valid element ids: "
            + ", ".join(valid[:20])
            + more
        )

    def walk(steps, depth):
        if depth > 12 or not isinstance(steps, list) or not steps:
            raise ValueError("Scenario steps must be nonempty; nesting limit 12")
        for step in steps:
            if not isinstance(step, dict):
                raise ValueError("Step must be a mapping")
            if step.get("type", "message") in {"message", "response"}:
                if (
                    set(step) - {"type", "from", "to", "description"}
                    or step.get("from") not in scenario["participants"]
                    or step.get("to") not in scenario["participants"]
                    or not isinstance(step.get("description"), str)
                    or not step["description"].strip()
                ):
                    raise ValueError("Invalid message")
            elif step.get("type") in GROUPS:
                if (
                    set(step) - {"type", "condition", "steps", "branches"}
                    or not isinstance(step.get("condition"), str)
                    or not step["condition"].strip()
                ):
                    raise ValueError("Group requires a condition")
                walk(step.get("steps"), depth + 1)
                branches = step.get("branches", [])
                if (
                    not isinstance(branches, list)
                    or branches
                    and step["type"] not in {"alt", "par"}
                ):
                    raise ValueError("Branches require alt or par")
                for branch in branches:
                    if (
                        not isinstance(branch, dict)
                        or set(branch) - {"condition", "steps"}
                        or not isinstance(branch.get("condition"), str)
                        or not branch["condition"].strip()
                    ):
                        raise ValueError("Invalid branch")
                    walk(branch.get("steps"), depth + 1)
            else:
                raise ValueError("Unknown scenario step")

    walk(scenario.get("steps"), 0)
    return scenario


def scenario_mermaid(scenario, model):
    validate_scenario(scenario, model)
    from .renderers import _quoted

    names = {e["id"]: e["name"] for e in model["elements"]}
    aliases = {p: f"p{i}" for i, p in enumerate(scenario["participants"])}

    def clean(text):
        # ";" ends a sequence statement; encode it between quoted parts so the entity
        # codes _quoted emits keep their own semicolons.
        return "#59;".join(_quoted(part)[1:-1] for part in safe_text(text).split(";"))

    lines = ["sequenceDiagram"] + [
        f"  participant {aliases[p]} as {clean(names[p])}" for p in aliases
    ]

    def walk(steps, indent):
        for step in steps:
            kind = step.get("type", "message")
            if kind in GROUPS:
                lines.append(indent + kind + " " + clean(step["condition"]))
                walk(step["steps"], indent + "  ")
                for branch in step.get("branches", []):
                    lines.append(
                        indent
                        + ("else" if kind == "alt" else "and")
                        + " "
                        + clean(branch["condition"])
                    )
                    walk(branch["steps"], indent + "  ")
                lines.append(indent + "end")
            else:
                lines.append(
                    indent
                    + aliases[step["from"]]
                    + ("-->>" if kind == "response" else "->>")
                    + aliases[step["to"]]
                    + ": "
                    + clean(step["description"])
                )

    walk(scenario["steps"], "  ")
    return "\n".join(lines) + "\n"


def scenario_plantuml(scenario, model):
    validate_scenario(scenario, model)
    from .renderers import _puml_text

    names = {e["id"]: e["name"] for e in model["elements"]}
    aliases = {p: f"p{i}" for i, p in enumerate(scenario["participants"])}
    lines = ["@startuml"] + [
        f'participant "{_puml_text(names[p])}" as {aliases[p]}' for p in aliases
    ]

    def walk(steps, indent):
        for step in steps:
            kind = step.get("type", "message")
            if kind in GROUPS:
                lines.append(indent + kind + " " + _puml_text(step["condition"]))
                walk(step["steps"], indent + "  ")
                # PlantUML separates both alt and par branches with else.
                for branch in step.get("branches", []):
                    lines.append(indent + "else " + _puml_text(branch["condition"]))
                    walk(branch["steps"], indent + "  ")
                lines.append(indent + "end")
            else:
                lines.append(
                    indent
                    + aliases[step["from"]]
                    + (" --> " if kind == "response" else " -> ")
                    + aliases[step["to"]]
                    + ": "
                    + _puml_text(step["description"])
                )

    walk(scenario["steps"], "")
    lines.append("@enduml")
    return "\n".join(lines) + "\n"


def scenario_markdown(scenario, model):
    """The Mermaid sequence diagram with a table of its messages in order."""
    from .report import _table, markdown_diagram, markdown_text

    mermaid = scenario_mermaid(scenario, model)
    names = {e["id"]: e["name"] for e in model["elements"]}
    rows = []

    def walk(steps, groups):
        for step in steps:
            kind = step.get("type", "message")
            if kind in GROUPS:
                for branch in (step, *step.get("branches", [])):
                    walk(branch["steps"], (*groups, f"{kind}: {branch['condition']}"))
            else:
                ends = names[step["from"]], names[step["to"]]
                rows.append((len(rows) + 1, *ends, step["description"], kind, "; ".join(groups)))

    walk(scenario["steps"], ())
    lines = markdown_diagram(scenario["name"], mermaid, model["system"]["name"])
    lines += ["", "## Messages", ""]
    columns = ("Step", "From", "To", "Description", "Type", "Condition")
    lines += _table(columns, [tuple(map(markdown_text, row)) for row in rows])
    return "\n".join(lines) + "\n"


def scenario_scene(scenario, model):
    validate_scenario(scenario, model)
    elements = {e["id"]: e for e in model["elements"]}
    names = {ident: e["name"] for ident, e in elements.items()}
    width = max(660, 320 * len(scenario["participants"]) + 96)
    title_lines, subtitle_lines, top = header(scenario["name"], model["system"]["name"], width - 96)
    scene = Scene(
        scenario["name"],
        width,
        400,
        title_lines=title_lines,
        subtitle_lines=subtitle_lines,
        content_top=top,
        sequence=True,
    )
    positions = {p: 208 + i * 320 for i, p in enumerate(scenario["participants"])}
    for p, x in positions.items():
        ink = "#ffffff" if element_role(elements[p]) == "system" else INK
        lab = Label(
            [TextLine(t, FRAME + 1, True, ink) for t in wrap_to_width(names[p], 180, FRAME + 1, bold=True)],
            icon=element_icon(elements[p]),
            align="center" if elements[p]["type"] in {"person", "trigger"} else "left",
        )
        half = (lab.width + 28) / 2
        scene.boxes.append(
            Box(p, "card", x - half, top, 2 * half, max(64, lab.height + 24), lab, element=elements[p])
        )
    # y is the bottom of the content placed so far; every step starts below it with
    # a gap, so frames, branch dividers and message labels never share a line.
    y = max(b.y + b.height for b in scene.boxes)
    # Frame and branch IDs never reuse an element ID (a participant may be called `group-2`).
    taken = set(names)

    def free(base):
        ident, suffix = base, 2
        while ident in taken:
            ident, suffix = f"{base}-{suffix}", suffix + 1
        taken.add(ident)
        return ident

    def walk(steps, depth=0, parent=None, bounds=(0, width)):
        nonlocal y
        previous = None
        for step in steps:
            kind = step.get("type", "message")
            if previous is None:
                y += FRAME_PAD if parent else FRAME_GAP
            elif kind in GROUPS or previous in GROUPS:
                y += FRAME_GAP
            else:
                y += STEP_GAP
            previous = kind
            if kind in GROUPS:
                ident = free("group-" + str(len(scene.boxes)))
                # Nested frames are inset per depth so every level stays visible.
                left = 55 + depth * FRAME_INSET
                inner = width - 2 * left
                top = y
                title = Label(
                    [
                        TextLine(kind + ": " + t, BODY, True, MUTED)
                        for t in wrap_to_width(step["condition"], inner - 70)
                    ]
                )
                box = Box(ident, "frame", left, top, inner, 0, title, parent)
                scene.boxes.append(box)
                y = top + 10 + title.height
                inside = (left, left + inner)
                walk(step["steps"], depth + 1, ident, inside)
                for branch in step.get("branches", []):
                    y += FRAME_PAD
                    scene.edges.append(
                        Edge(
                            "divider-" + str(len(scene.edges)),
                            ident,
                            ident,
                            [(left, y), (left + inner, y)],
                            kind="lifeline",
                        )
                    )
                    lab = Label(
                        [
                            TextLine(t, BODY, True, MUTED)
                            for t in wrap_to_width(
                                ("else: " if kind == "alt" else "and: ")
                                + branch["condition"],
                                inner - 70,
                            )
                        ]
                    )
                    scene.boxes.append(
                        Box(
                            free("branch-" + str(len(scene.boxes))),
                            "panel-title",
                            left + 20,
                            y + 4,
                            inner - 40,
                            lab.height + 24,
                            lab,
                            ident,
                        )
                    )
                    y += lab.height + 28
                    walk(branch["steps"], depth + 1, ident, inside)
                y += FRAME_PAD
                box.height = y - top
            else:
                x1, x2 = positions[step["from"]], positions[step["to"]]
                lab = Label(
                    [
                        TextLine(t, BODY, False, INK)
                        for t in wrap_to_width(step["description"], 240, BODY)
                    ],
                    align="center",
                )
                # Keep the label inside the innermost frame so it never covers a border.
                low, high = bounds
                box = Box(
                    "message-label-" + str(len(scene.edges)),
                    "edge-label",
                    max(low + 8, min((x1 + x2) / 2 - 130, high - 268)),
                    y,
                    260,
                    lab.height + 10,
                    lab,
                )
                y += lab.height + 20
                if x1 == x2:
                    points = [(x1, y), (x1 + 110, y), (x1 + 110, y + 60), (x1, y + 60)]
                else:
                    points = [(x1, y), (x2, y)]
                scene.edges.append(
                    Edge(
                        "message-" + str(len(scene.edges)),
                        step["from"],
                        step["to"],
                        points,
                        box,
                        kind=kind,
                    )
                )
                y = points[-1][1]

    walk(scenario["steps"])
    y += STEP_GAP
    # Lifelines are separate visual strokes and never dependencies in the model.
    cards = {b.id: b for b in scene.boxes if b.role == "card"}
    for p, x in positions.items():
        start = cards[p].y + cards[p].height  # a tall card pushes its lifeline down
        scene.edges.insert(
            0, Edge("lifeline-" + p, p, p, [(x, start), (x, y)], kind="lifeline")
        )
    scene.key_y = y + 8
    place_legend(scene)
    # Group titles and branch conditions must not sit on a lifeline.
    place_frame_titles(scene, roles=("frame", "panel-title"))
    return scene
