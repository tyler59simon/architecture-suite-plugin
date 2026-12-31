"""Shared absolute geometry for SVG, PNG, Draw.io, and verification."""

from __future__ import annotations
from dataclasses import asdict, dataclass, field, replace
import math
from .model import OUTSIDE_TYPES
from .style import (
    BODY,
    CLAIM_CUES,
    DRAFT_BANNERS,
    PLACEMENT_BANNERS,
    STANDARD,
    SUBTITLE,
    TITLE,
    Label,
    Look,
    Visual,
    claim_cue,
    edge_label,
    element_label,
    element_role,
    element_visual,
    frame_label,
    text_width,
    wrap_to_width,
)
from .lanes import flow_steps, lanes, path_direction, plan_steps, reading_order, split_callers, whole_path
from .layout_host import layout_graph

PAGE_MARGIN = 48
CARD_PAD = 14  # a card's side gap to its icon or text
CARD_PAD_Y = 12
FRAME_TEXT_TOP = 12  # a frame's top edge to its title text
FRAME_TITLE_INSET = 16  # side gap of a title at a frame's left or right
TITLE_LINE, SUBTITLE_LINE = 32, 22  # header line heights
LEGEND_ROW, SWATCH = 26, (24, 16)
BADGE = 11  # radius of a step number
PRIORITIES = ("straightness", "shortness")  # what the main path gets first


@dataclass
class Box:
    id: str
    role: str
    x: float
    y: float
    width: float
    height: float
    label: Label
    parent_id: str | None = None
    element: dict | None = None
    title_dx: float = 0  # a frame title's offset from the frame's centre line


@dataclass
class Edge:
    id: str
    source_id: str
    destination_id: str
    points: list[tuple[float, float]]
    label: Box | None = None
    kind: str = "dependency"
    status: str | None = None
    element: dict | None = None  # the relationship it draws, when it draws one
    steps: list[int] = field(default_factory=list)  # its numbers on the main path
    step_at: tuple[float, float] | None = None  # centre of its number badge


@dataclass
class LegendItem:
    """One swatch of the legend, placed on the page: a role's shape, or an outline style."""

    text: str
    x: float
    y: float
    visual: Visual | None = None
    icon: str | None = None
    dashed: bool = False
    path: bool = False


@dataclass
class Scene:
    title: str
    width: float
    height: float
    boxes: list[Box] = field(default_factory=list)
    edges: list[Edge] = field(default_factory=list)
    title_lines: list[str] = field(default_factory=list)
    subtitle: str = ""  # what the subject does
    subtitle_lines: list[str] = field(default_factory=list)  # the same, wrapped for the page
    legend: list[LegendItem] = field(default_factory=list)
    banner: str = ""  # one claim that holds for the whole diagram
    content_top: float = 100
    key_y: float = 0
    sequence: bool = False  # a scenario: arrows are messages in time order
    direction: str = ""  # "down" or "right" when ELK laid it out; "" otherwise

    def as_dict(self) -> dict:
        return asdict(self)


def build_scene(
    title: str,
    elements: list[dict],
    relationships: list[dict],
    *,
    parents: dict[str, str] | None = None,
    frames: dict[str, dict] | None = None,
    direction: str = "auto",
    feedback: bool = False,
    label_ends: dict[str, str] | None = None,
    subtitle: str = "",
    look: Look = STANDARD,
    ordered: bool = True,
) -> Scene:
    """`ordered` follows the flows from each caller; without it, elements keep plan order."""
    parents, frames = parents or {}, frames or {}
    relationships = whole_path(relationships, {n for e in elements for n in e.get("inner_steps", [])})
    elements, relationships, frames, banner = draft(elements, relationships, frames)
    elements, relationships = split_callers(elements, relationships, parents, frames)
    if ordered:
        elements, relationships = reading_order(elements, relationships, parents)
    args = (
        (title, subtitle, banner), elements, relationships, parents, frames,
        (direction, feedback, look),
    )
    scene = _laid_out(*args, {}, label_ends)
    # ELK ignores minimum sizes of nested frames, so a narrow frame can be narrower than
    # its title, or leave the title no place beside an entering edge. Widen those frames'
    # sides and lay out once more.
    widen = {
        b.id: max(
            _title_overflow(b),
            _title_shortfall(scene, b) if frame_title_crossings(scene, b) else 0,
        )
        for b in scene.boxes
        if b.role == "frame"
    }
    widen = {k: v for k, v in widen.items() if v > 0}
    return _laid_out(*args, widen, label_ends) if widen else scene


def draft(elements, relationships, frames) -> tuple[list, list, dict, str]:
    """The arguments and a banner. When every card and arrow carries the same claim, such as
    a scan of source code, one line under the title says it once and the cues go. In a
    deployment, every node and placement with the same claim is enough: the arrows keep theirs."""
    owned = [e for e in elements if element_visual(e) and element_role(e) != "system"]
    nodes = [f for f in frames.values() if "environment" in f and f.get("type") != "cloud"]
    scopes = nodes + [f for f in frames.values() if f.get("type") in {"container", "component"}]
    # A deployment link that is only a plan's `links` entry makes no claim of its own.
    claims = [r for r in relationships if r.get("status") or r.get("evidence_ids") or r.get("linked_relationship_id")]
    cues = {claim_cue(i) for i in (*owned, *scopes, *claims)}
    if len({claim_cue(r) for r in claims} - {""}) > 1:  # one dotted line cannot say which
        relationships = [{**r, "say_claim": True} for r in relationships]
    deployment = any("environment" in f for f in frames.values())
    placed = [e for e in owned if e["type"] not in OUTSIDE_TYPES or "element_id" in e] if deployment else []

    def placement(card):
        return claim_cue({"status": card["placement_status"]} if "placement_status" in card else card)

    where = {placement(e) for e in placed} | {claim_cue(n) for n in nodes}
    cues |= where
    cue = next(iter(cues)) if len(cues) == 1 and len(owned) + len(scopes) > 1 else ""

    def quiet(item):
        return {**item, "in_draft": True}

    if not cue and len(where) == 1 and "" not in where:
        # A card keeps its mark when the part itself, and not only its place, is unconfirmed.
        ids = {e["id"] for e in placed if not claim_cue({"status": e.get("element_status")})}
        return (
            [quiet(e) if e["id"] in ids else e for e in elements],
            relationships,
            {k: quiet(v) for k, v in frames.items()},
            PLACEMENT_BANNERS[next(iter(where))],
        )
    if not cue:
        return elements, relationships, frames, ""

    return (
        [quiet(e) for e in elements],
        [quiet(r) for r in relationships],
        {k: quiet(v) for k, v in frames.items()},
        DRAFT_BANNERS[cue],
    )


PACK_GAP = 28
PACK_ORDER = {"person": 0, "trigger": 0, "": 1, "system": 1, "external": 9}  # "" is a frame


def pack(node, roles, widen, top=0) -> dict:
    """A place for everything in a diagram without arrows: rows inside each frame, frames
    first and then cards of one role together; people above the system, others below it.
    Returns the node with the x, y, width and height that ELK would give it."""
    children = sorted(node.get("children", []), key=lambda c: (PACK_ORDER.get(roles[c["id"]], 5), roles[c["id"]]))
    for child in children:
        if child.get("children"):
            pack(child, roles, widen, child["height"] - 80 + 30)
    area = sum((c["width"] + PACK_GAP) * (c["height"] + PACK_GAP) for c in children)
    target = max([math.sqrt(area * 1.6), *(c["width"] for c in children)])
    side = 24 + widen.get(node["id"], 0)
    x, y, row, right, kind = side, max(top, 24), 0, 0, None
    for child in children:
        rank = PACK_ORDER.get(roles[child["id"]], 5) if not top else None
        if x > side and (x + child["width"] - side > target or rank != kind):
            x, y, row = side, y + row + PACK_GAP, 0
        child["x"], child["y"], kind = x, y, rank
        x += child["width"] + PACK_GAP
        right, row = max(right, x - PACK_GAP), max(row, child["height"])
    node["width"] = max(node.get("width", 0), right + side)
    node["height"] = max(node.get("height", 0) if not children else 0, y + row + 24)
    return node


GRID_FROM = 4  # this many unconnected siblings make a grid


def grid_links(nodes, parents, relationships, direction) -> list[dict]:
    """Links that ELK sees and nobody else: they put siblings without any arrow in rows and
    columns, cards of one role together. Without them ELK makes one long column."""
    busy = {end for r in relationships for end in (r["source_id"], r["destination_id"])}
    for ident in list(busy):
        while ident in parents:
            ident = parents[ident]
            busy.add(ident)
    siblings: dict[str | None, list] = {}
    for ident in nodes:
        if ident not in busy:
            siblings.setdefault(parents.get(ident), []).append(ident)
    links = []
    for group in siblings.values():
        if len(group) < GRID_FROM:
            continue
        group.sort(key=lambda i: nodes[i])
        columns = math.ceil(math.sqrt(len(group) * 0.7))  # a card is wider than high
        # ELK's layers are columns when it lays out to the right, and rows when down.
        step = columns if direction == "down" else math.ceil(len(group) / columns)
        links += [
            {"id": f"__grid_{a}", "sources": [a], "targets": [b]}
            for a, b in zip(group, group[step:])
        ]
    return links


def _laid_out(
    titles, elements, relationships, parents, frames, layout, widen, label_ends=None
) -> Scene:
    title, subtitle, banner = titles
    direction, feedback, look = layout
    elements_by_id = {e["id"]: e for e in elements}
    labels = {
        e["id"]: element_label(
            e, look, inherited=frames.get(parents.get(e["id"]), {}).get("technology", "")
        )
        for e in elements
    }
    labels.update({ident: frame_label(value) for ident, value in frames.items()})
    nodes = {}
    for ident, label in labels.items():
        if ident in frames:
            nodes[ident] = {
                "id": ident,
                "width": max(200, label.width + 48),
                "height": label.height + 80,
                "children": [],
                "layoutOptions": {
                    "elk.nodeSize.constraints": "MINIMUM_SIZE",
                    "elk.nodeSize.minimum": f"({max(200, label.width + 48)},{label.height + 80})",
                    "elk.padding": f"[top={label.height + 30},left={24 + widen.get(ident, 0)},"
                    f"bottom=24,right={24 + widen.get(ident, 0)}]",
                },
            }
        else:
            nodes[ident] = {
                "id": ident,
                "width": max(120, label.width + 2 * CARD_PAD),
                "height": label.height + 2 * CARD_PAD_Y,
            }
    root = {
        "id": "__architecture_suite_root__",
        "children": [],
        "edges": [],
        "layoutOptions": {
            "elk.algorithm": "layered",
            "elk.direction": "DOWN" if direction == "down" else "RIGHT",
            "elk.hierarchyHandling": "INCLUDE_CHILDREN",
            "elk.edgeRouting": "ORTHOGONAL",
            "elk.spacing.nodeNode": "36",
            "elk.layered.spacing.nodeNodeBetweenLayers": "56",
            "elk.spacing.edgeNode": "18",
            "elk.spacing.edgeEdge": "16",
            "elk.layered.spacing.edgeEdgeBetweenLayers": "16",
            "elk.layered.considerModelOrder.strategy": "NODES_AND_EDGES",
            "elk.randomSeed": "1",
            "elk.padding": "[top=24,left=24,bottom=24,right=24]",
            # Cycle-closing edges routed around the nodes: a candidate in choose_scene.
            **({"elk.layered.feedbackEdges": "true"} if feedback else {}),
        },
    }
    partitions = lanes(elements, relationships, parents, frames)
    if partitions:
        root["layoutOptions"]["elk.partitioning.activate"] = "true"
    for ident, lane in partitions.items():
        nodes[ident].setdefault("layoutOptions", {})["elk.partitioning.partition"] = lane
    for ident, node in nodes.items():
        parent = parents.get(ident)
        (nodes[parent] if parent in frames else root)["children"].append(node)
    forward = path_direction(relationships)
    edge_labels = {}
    by_relationship = {r["id"]: r for r in relationships}
    for r in relationships:
        if r["source_id"] not in nodes or r["destination_id"] not in nodes:
            continue
        label = edge_label(r, look)
        elk_labels = []
        if label:
            edge_labels[r["id"]] = label
            elk_labels.append(
                {
                    "text": label.plain(),
                    "width": label.width + 12,
                    "height": label.height + 8,
                    "layoutOptions": {
                        "elk.edgeLabels.placement": (label_ends or {}).get(r["id"], "CENTER")
                    },
                }
            )
        root["edges"].append(
            {
                "id": r["id"],
                "sources": [r["source_id"]],
                "targets": [r["destination_id"]],
                "labels": elk_labels,
                **(
                    {
                        "layoutOptions": {
                            **{f"elk.layered.priority.{k}": "10" for k in PRIORITIES},
                            "elk.layered.priority.direction": str(forward.get(r["id"], 0)),
                        }
                    }
                    if flow_steps(r)
                    else {}
                ),
            }
        )
    roles = {
        i: "" if i in frames else element_role(elements_by_id[i]) for i in labels
    }
    if root["edges"]:
        root["edges"] += grid_links(roles, parents, relationships, direction)
        graph = layout_graph(root)
    else:
        graph = pack(root, roles, widen)
    title_lines, subtitle_lines, top = header(title, subtitle, max(560, graph["width"]), banner)
    scene = Scene(
        title,
        max(660, graph["width"] + 2 * PAGE_MARGIN),
        0,
        title_lines=title_lines,
        subtitle=subtitle,
        subtitle_lines=subtitle_lines,
        banner=banner,
        content_top=top,
        key_y=graph["height"] + top + 16,
        direction="down" if direction == "down" else "right",
    )

    def visit(parent, ox, oy):
        for node in parent.get("children", []):
            ident = node["id"]
            x, y = ox + node["x"], oy + node["y"]
            scene.boxes.append(
                Box(
                    ident,
                    "frame" if ident in frames else "card",
                    x,
                    y,
                    node["width"],
                    node["height"],
                    labels[ident],
                    parents.get(ident),
                    elements_by_id.get(ident, frames.get(ident)),
                )
            )
            visit(node, x, y)
        for edge in parent.get("edges", []):
            if edge["id"] not in by_relationship:
                continue  # a grid link
            container = next(
                (b for b in scene.boxes if b.id == edge.get("container")), None
            )
            ex, ey = (container.x, container.y) if container else (ox, oy)
            points = []
            for section in edge.get("sections", []):
                points.extend(
                    (ex + p["x"], ey + p["y"])
                    for p in [
                        section["startPoint"],
                        *section.get("bendPoints", []),
                        section["endPoint"],
                    ]
                )
            label_box = None
            if edge.get("labels"):
                lab = edge["labels"][0]
                label_box = Box(
                    edge["id"] + "-label",
                    "edge-label",
                    ex + lab["x"],
                    ey + lab["y"],
                    lab["width"],
                    lab["height"],
                    edge_labels[edge["id"]],
                )
            scene.edges.append(
                Edge(
                    edge["id"],
                    edge["sources"][0],
                    edge["targets"][0],
                    points,
                    label_box,
                    status=by_relationship[edge["id"]].get("status"),
                    element=by_relationship[edge["id"]],
                    steps=flow_steps(by_relationship[edge["id"]]),
                )
            )

    visit(graph, PAGE_MARGIN, top)
    place_steps(scene)
    place_frame_titles(scene)
    place_legend(scene)
    return scene


def place_steps(scene: Scene) -> None:
    """Put each step number on its arrow, close to the start: on the first stretch long
    enough to hold it, clear of the cards, the arrow labels and the other numbers."""
    taken = [b for b in scene.boxes if b.role == "card"] + [e.label for e in scene.edges if e.label]
    for edge in scene.edges:
        if not edge.steps or len(edge.points) < 2:
            continue
        places = []
        for a, b in zip(edge.points, edge.points[1:]):
            length = math.dist(a, b)
            for gap in range(BADGE + 5, int(length) - BADGE, 8):
                t = gap / length
                places.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        around = [Box("", "", x - BADGE, y - BADGE, 2 * BADGE, 2 * BADGE, Label()) for x, y in places]
        clear = [b for b in around if not any(_overlap(b, other, 0) for other in taken)]
        chosen = (clear or around or [None])[0]
        if chosen:
            edge.step_at = (chosen.x + BADGE, chosen.y + BADGE)
            taken.append(chosen)


def step_fraction(edge: Edge) -> float:
    """How far along its arrow a step number sits, from 0 (start) to 1 (end)."""
    before = 0.0
    total = math.fsum(math.dist(a, b) for a, b in zip(edge.points, edge.points[1:]))
    for a, b in zip(edge.points, edge.points[1:]):
        length = math.dist(a, b)
        if length and math.isclose(math.dist(a, edge.step_at) + math.dist(edge.step_at, b), length, abs_tol=0.01):
            return (before + math.dist(a, edge.step_at)) / total
        before += length
    return 0.0


def header(title: str, subtitle: str, width: float, banner: str = "") -> tuple[list[str], list[str], float]:
    """(title lines, subtitle lines, top of the content below them)."""
    titles = wrap_to_width(title, width, TITLE, bold=True)
    subtitles = wrap_to_width(subtitle, min(width, 900), SUBTITLE) if subtitle else []
    top = PAGE_MARGIN + len(titles) * TITLE_LINE + (len(subtitles) + bool(banner)) * SUBTITLE_LINE + 8
    return titles, subtitles, top


LEGEND_TEXT = {
    "person": "Person",
    "trigger": "Schedule or event that starts a flow",
    "system": "This system",
    "external": "External system",
    "service": "Application or service",
    "component": "Component",
    "code": "Class or function",
    "network": "Network service",
    "database": "Database or cache",
    "storage": "Object storage",
    "messaging": "Queue or event stream",
    "ml": "Machine learning",
    "security": "Security service",
}


def place_legend(scene: Scene) -> None:
    """A row of swatches for the looks this scene uses, and the page height below it.
    A scene with one kind of box and no special outline needs no legend."""
    used = {}
    for box in scene.boxes:
        visual = element_visual(box.element) if box.role == "card" else None
        if visual:
            used.setdefault(visual.kind, visual)
    items = [
        (text, used[kind], f"Suite-{'event' if kind == 'trigger' else kind}"
         if used[kind].shape == "figure" else None, False)
        for kind, text in LEGEND_TEXT.items()
        if kind in used
    ]
    if len(items) < 2:
        items = []
    cues = {claim_cue(i.element) for i in (*scene.boxes, *scene.edges) if i.element}
    items += [
        (cue, None, None, True)
        for cue in dict.fromkeys(CLAIM_CUES.values())
        if cue in cues
    ]
    if any(e.steps for e in scene.edges):
        items.insert(0, ("Main path, in order", None, None, False))
    scene.legend, x, y = [], PAGE_MARGIN, scene.key_y + 16
    for text, visual, icon, dashed in items:
        width = SWATCH[0] + 8 + text_width(text, BODY)
        if x > PAGE_MARGIN and x + width > scene.width - PAGE_MARGIN:
            x, y = PAGE_MARGIN, y + LEGEND_ROW
        scene.legend.append(LegendItem(text, x, y, visual, icon, dashed, not (visual or icon or dashed)))
        x += width + 24
    scene.height = (y + LEGEND_ROW if items else scene.key_y) + 28


def _titled(box: Box) -> bool:
    return box.role in {"frame", "panel-title"}


def label_origin(box: Box) -> tuple[float, float]:
    """Top left of a box's icon and text, as every emitter draws them."""
    label = box.label
    x = box.x + (box.width - label.width) / 2 + box.title_dx
    if _titled(box):
        return x, box.y + FRAME_TEXT_TOP
    if label.align == "left":
        x = box.x + CARD_PAD
    return x, box.y + label.top_pad + (box.height - label.height) / 2


def icon_place(box: Box) -> tuple[float, float]:
    """Top left of a box's icon."""
    x, y = label_origin(box)
    label = box.label
    if label.beside:
        return x, y + max(0, min(label.text_height, 44) - label.icon_size) / 2
    return box.x + (box.width - label.icon_size) / 2, y


def text_place(box: Box) -> tuple[float, float]:
    """(x, top) of a box's text: the left edge of left-aligned text, else its centre."""
    x, y = label_origin(box)
    label = box.label
    if label.beside:
        return x + label.icon_size + label.ICON_GAP, y + max(0, label.icon_size - label.text_height) / 2
    if label.align == "left":
        return x, y
    return box.x + box.width / 2 + box.title_dx, y + (label.icon_size + 6 if label.icon else 0)


def text_top(box: Box) -> float:
    """Distance from a box's top edge to its first text line."""
    return text_place(box)[1] - box.y


def _title_band(box: Box, x: float, width: float) -> Box:
    """The strip from x to x + width at the height of a box's text, with a 4 px margin."""
    height = sum(line.height for line in box.label.lines)
    top = box.y + text_top(box)
    return Box("title", "", x, top - 2, width, height + 4, Label())


def _title_obstacles(scene: Scene, band: Box):
    """(edge id, rectangle) for each edge segment or edge label that crosses `band`."""
    for edge in scene.edges:
        rects = [edge.label] if edge.label else []
        rects += [
            Box(
                "segment", "", min(a[0], b[0]) - 0.5, min(a[1], b[1]) - 0.5,
                abs(a[0] - b[0]) + 1, abs(a[1] - b[1]) + 1, Label(),
            )
            for a, b in zip(edge.points, edge.points[1:])
        ]
        for rect in rects:
            if _overlap(rect, band, 0):
                yield edge.id, rect


def frame_title_crossings(scene: Scene, box: Box, dx: float | None = None) -> list[str]:
    """Edges whose route or label crosses a frame's title, with the title at `dx`
    (default: where it is). ELK brings edges into nested children through the frame's
    top padding, where the title is drawn."""
    dx = box.title_dx if dx is None else dx
    width = box.label.width
    band = _title_band(box, box.x + (box.width - width) / 2 + dx - 4, width + 8)
    return list(dict.fromkeys(ident for ident, _ in _title_obstacles(scene, band)))


def _title_overflow(box: Box) -> int:
    """How much wider each side of a frame must be to hold its title with side gaps."""
    return max(0, math.ceil((box.label.width + 2 * FRAME_TITLE_INSET - box.width) / 2))


def _title_shortfall(scene: Scene, box: Box) -> float:
    """How much wider each side of a frame must be for its title to sit, at the frame's
    left or right, clear of the edges crossing its title strip."""
    rects = [r for _, r in _title_obstacles(scene, _title_band(box, box.x, box.width))]
    if not rects:
        return 0
    need = FRAME_TITLE_INSET + box.label.width + 8
    left = box.x + need - min(r.x for r in rects)
    right = max(r.x + r.width for r in rects) - (box.x + box.width - need)
    return max(0, round(min(left, right))) + 2


def place_frame_titles(scene: Scene, roles=("frame",)) -> None:
    """Put each frame title at the frame's left unless an edge crosses it; then try its
    right and its centre, taking the first clear place (fewest crossings if none).
    `roles` names the boxes whose text is placed this way."""
    for box in scene.boxes:
        if box.role not in roles:
            continue
        free = (box.width - box.label.width) / 2 - FRAME_TITLE_INSET
        if free <= 0:
            continue
        places = (-free, free, 0)
        box.title_dx = min(
            places,
            key=lambda dx: (len(frame_title_crossings(scene, box, dx)), places.index(dx)),
        )


def _overlap(a: Box, b: Box, tolerance: float = 0.5) -> bool:
    return (
        min(a.x + a.width, b.x + b.width) - max(a.x, b.x) > tolerance
        and min(a.y + a.height, b.y + b.height) - max(a.y, b.y) > tolerance
    )


def scene_collisions(scene: Scene) -> list[dict]:
    findings = []
    by_id = {b.id: b for b in scene.boxes}

    def ancestors(box):
        result = set()
        parent = box.parent_id
        while parent in by_id and parent not in result:
            result.add(parent)
            parent = by_id[parent].parent_id
        return result

    def add(code, ids):
        findings.append({"code": code, "elements": ids})

    for i, box in enumerate(scene.boxes):
        if (
            box.x < 0
            or box.y < scene.content_top
            or box.x + box.width > scene.width + 0.5
            or box.y + box.height > scene.key_y
        ):
            add("page-bounds", [box.id])
        if box.role != "frame" and (
            box.label.width + 16 > box.width or box.label.height + 16 > box.height
        ):
            add("label-bounds", [box.id])
        if box.parent_id in by_id:
            parent = by_id[box.parent_id]
            if not (
                box.x > parent.x
                and box.y >= parent.y + parent.label.height + 16
                and box.x + box.width < parent.x + parent.width
                and box.y + box.height < parent.y + parent.height
            ):
                add("containment", [box.id, parent.id])
        for other in scene.boxes[i + 1 :]:
            if (
                other.id not in ancestors(box)
                and box.id not in ancestors(other)
                and _overlap(box, other)
            ):
                add("box-overlap", [box.id, other.id])
    labels = [e.label for e in scene.edges if e.label]
    for i, label in enumerate(labels):
        if label.label.width > label.width or label.label.height > label.height:
            add("edge-label-bounds", [label.id])
        if (
            label.x < 0
            or label.y < scene.content_top
            or label.x + label.width > scene.width
            or label.y + label.height > scene.key_y
        ):
            add("edge-label-page", [label.id])
        for box in scene.boxes:
            if box.role != "frame" and _overlap(label, box):
                add("edge-label-overlap", [label.id, box.id])
        for other in labels[i + 1 :]:
            if _overlap(label, other):
                add("edge-label-overlap", [label.id, other.id])
    for edge in scene.edges:
        for a, b in zip(edge.points, edge.points[1:]):
            segment = Box(
                "segment",
                "",
                min(a[0], b[0]) - 0.5,
                min(a[1], b[1]) - 0.5,
                abs(a[0] - b[0]) + 1,
                abs(a[1] - b[1]) + 1,
                Label(),
            )
            for box in scene.boxes:
                if (
                    box.role == "card"
                    and box.id not in {edge.source_id, edge.destination_id}
                    and _overlap(segment, box, 0)
                ):
                    add("edge-through-card", [edge.id, box.id])
            for label in labels:
                if edge.label is not label and _overlap(segment, label, 0):
                    add("edge-through-label", [edge.id, label.id])
    segments = [
        (e.id, a, b) for e in scene.edges for a, b in zip(e.points, e.points[1:])
    ]
    for i, (ident, a, b) in enumerate(segments):
        for other, c, d in segments[i + 1 :]:
            if ident == other:
                continue
            if a[0] == b[0] == c[0] == d[0]:
                overlap = min(max(a[1], b[1]), max(c[1], d[1])) - max(
                    min(a[1], b[1]), min(c[1], d[1])
                )
            elif a[1] == b[1] == c[1] == d[1]:
                overlap = min(max(a[0], b[0]), max(c[0], d[0])) - max(
                    min(a[0], b[0]), min(c[0], d[0])
                )
            else:
                continue
            if overlap > 8:
                add("edge-shared-track", [ident, other])
    return findings


def build_view_scene_elk(model: dict, view: dict, look: Look = STANDARD):
    by_id = {e["id"]: e for e in model["elements"]}
    boundary = view.get("boundary_id")
    elements = [by_id[i] for i in view["element_ids"] if i != boundary]
    relationships = [
        r for r in model["relationships"] if r["id"] in view["relationship_ids"]
    ]
    if view.get("group"):
        # One group's page: its members, and what they touch as grey neighbours.
        mine = {e["id"] for e in elements if e.get("group") == view["group"] and e.get("parent_id") == boundary}
        relationships = [r for r in relationships if {r["source_id"], r["destination_id"]} & mine]
        near = {end for r in relationships for end in (r["source_id"], r["destination_id"])}
        elements = [
            e if e["id"] in mine or e["type"] != "container" else {**e, "neighbour": True}
            for e in elements
            if e["id"] in mine | near
        ]
    relationships = whole_path(relationships, every=plan_steps(model))
    parents, frames = {}, {}
    if boundary:
        frames[boundary] = by_id[boundary]
        parents.update(
            {e["id"]: boundary for e in elements if e.get("parent_id") == boundary}
        )
    groups = {}
    # A numbered path leads the reader; frames around its stages would bend it. The groups
    # are then in the executive overview. Neighbours of the subject get no frames either.
    numbered = any(flow_steps(r) for r in relationships)
    for e in elements:
        if e.get("group") and not numbered and e.get("parent_id") == boundary:
            groups.setdefault((parents.get(e["id"]), e["group"]), []).append(e["id"])
    # Synthetic group IDs never reuse an element ID (an element may be called `group-1`).
    taken = set(by_id)
    for (parent, name), ids in groups.items():
        if len(ids) > 1:
            ident = base = f"group-{len(frames)}"
            suffix = 2
            while ident in taken:
                ident, suffix = f"{base}-{suffix}", suffix + 1
            taken.add(ident)
            frames[ident] = {"id": ident, "name": name, "type": "group"}
            if parent:
                parents[ident] = parent
            parents.update({i: ident for i in ids})
    return choose_scene(
        view["title"],
        elements,
        relationships,
        parents,
        frames,
        view.get("direction", "auto"),
        subtitle=by_id[boundary]["description"] if boundary in by_id else model["system"]["description"],
        look=replace(look, describe=True) if view["type"] == "context" else look,
    )


def layout_counts(scene: Scene) -> dict:
    """What choose_scene compares: blocking collisions and findings, non-blocking
    warnings, crossings, and the overall score."""
    from .readability import (  # readability imports this module
        READABLE_PX,
        TOO_SMALL,
        layout_warnings,
        readability_findings,
        score_scene,
    )

    score = score_scene(scene)
    return {
        "collisions": len(scene_collisions(scene)),
        "findings": len(readability_findings(scene)),
        # Counted as too_small: it rules out a trial, but starts none.
        "warnings": sum(w["code"] != TOO_SMALL for w in layout_warnings(scene)),
        "crossings": score["crossings"],
        "too_small": max(0, READABLE_PX - round(score["name_px_on_screen"])),
        "score": score["score"],
    }


COMPARED = ("collisions", "findings", "warnings", "crossings")


def preferred_scene(baseline, trials, measure=layout_counts):
    """The baseline, or the trial that improves on it without being worse anywhere: no
    more collisions, findings, warnings or crossings, and fewer of at least one, with names
    no further below the readable size. Among such trials, fewer warnings win, then fewer crossings, the score, and the earlier
    trial."""
    base = measure(baseline)
    eligible = []
    for order, trial in enumerate(trials):
        found = measure(trial)
        if (
            all(found[k] <= base[k] for k in (*COMPARED, "too_small"))
            and any(found[k] < base[k] for k in COMPARED)
        ):
            key = (found["collisions"] + found["findings"], found["warnings"], found["crossings"],
                   found["score"], order)
            eligible.append((key, trial))
    return min(eligible, key=lambda e: e[0])[1] if eligible else baseline


def choose_scene(
    title, elements, relationships, parents, frames, direction="auto", *,
    subtitle="", look=STANDARD,
):
    from .readability import LABEL_REACH_PX, _label_reach  # readability imports this module

    def built(d, feedback=False, label_ends=None, ordered=True):
        return build_scene(
            title, elements, relationships, parents=parents, frames=frames,
            direction=d, feedback=feedback, label_ends=label_ends, subtitle=subtitle, look=look,
            ordered=ordered,
        )

    directions = ("right", "down") if direction == "auto" else (direction,)
    plain = {(d, False): built(d) for d in directions}
    counts = {key: layout_counts(s) for key, s in plain.items()}
    fewest = min(c["collisions"] + c["findings"] for c in counts.values())
    # The baseline is the layout chosen before LY-TUNE: fewest blocking defects, then score.
    key = min(
        (k for k, c in counts.items() if c["collisions"] + c["findings"] == fewest),
        key=lambda k: counts[k]["score"],
    )
    baseline = plain[key]
    if all(counts[key][k] == 0 for k in COMPARED):
        return baseline
    # Trials: the other direction, cycle-closing edges routed around the boxes, elements in
    # plan order, and labels far from both of their boxes moved to the source or target end.
    candidates = dict(plain)
    candidates.update({(d, True): built(d, True) for d in directions})
    trials = [s for k, s in candidates.items() if k != key]
    trials += [built(d, ordered=False) for d in directions]
    for (d, feedback), scene in candidates.items():
        boxes = {b.id: b for b in scene.boxes}
        far = [e.id for e in scene.edges if _label_reach(e, boxes) > LABEL_REACH_PX]
        for end in ("TAIL", "HEAD") if far else ():
            trials.append(built(d, feedback, {ident: end for ident in far}))
    return preferred_scene(baseline, trials)
