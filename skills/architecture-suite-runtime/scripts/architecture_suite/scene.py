"""Shared absolute geometry for SVG, PNG, Draw.io, and verification."""

from __future__ import annotations
from dataclasses import asdict, dataclass, field
import math
from .style import Label, TextLine, claim_cue, element_label, instances_text, wrap_to_width
from .layout_host import layout_graph

PAGE_MARGIN = 48
FRAME_TITLE_TOP = 8
FRAME_TEXT_TOP = 10  # a frame's top edge to its title text
FRAME_TITLE_INSET = 16  # side gap of a title moved to a frame's left or right
LABEL_MAX_WIDTH = 300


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


@dataclass
class Scene:
    title: str
    width: float
    height: float
    boxes: list[Box] = field(default_factory=list)
    edges: list[Edge] = field(default_factory=list)
    title_lines: list[str] = field(default_factory=list)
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
) -> Scene:
    args = (title, elements, relationships, parents or {}, frames or {}, (direction, feedback))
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


def _laid_out(
    title, elements, relationships, parents, frames, layout, widen, label_ends=None
) -> Scene:
    direction, feedback = layout
    elements_by_id = {e["id"]: e for e in elements}
    labels = {e["id"]: element_label(e) for e in elements}
    labels.update(
        {
            ident: Label(
                [TextLine(t, 15) for t in wrap_to_width(value["name"], 260, 15)]
                + [
                    TextLine(c, 12)
                    for c in (instances_text(value), claim_cue(value.get("status")))
                    if c
                ]
            )
            for ident, value in frames.items()
        }
    )
    nodes = {}
    for ident, label in labels.items():
        if ident in frames:
            nodes[ident] = {
                "id": ident,
                "width": max(320, label.width + 56),
                "height": label.height + 80,
                "children": [],
                "layoutOptions": {
                    "elk.nodeSize.constraints": "MINIMUM_SIZE",
                    "elk.nodeSize.minimum": f"({max(320, label.width + 56)},{label.height + 80})",
                    "elk.padding": f"[top={label.height + 30},left={28 + widen.get(ident, 0)},"
                    f"bottom=28,right={28 + widen.get(ident, 0)}]",
                },
            }
        else:
            nodes[ident] = {
                "id": ident,
                "width": max(160, label.width + 32),
                "height": label.height + 32,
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
            "elk.spacing.nodeNode": "60",
            "elk.layered.spacing.nodeNodeBetweenLayers": "100",
            "elk.spacing.edgeNode": "25",
            "elk.spacing.edgeEdge": "20",
            "elk.layered.spacing.edgeEdgeBetweenLayers": "25",
            "elk.layered.considerModelOrder.strategy": "NODES_AND_EDGES",
            "elk.randomSeed": "1",
            "elk.padding": "[top=24,left=24,bottom=24,right=24]",
            # Cycle-closing edges routed around the nodes: a candidate in choose_scene.
            **({"elk.layered.feedbackEdges": "true"} if feedback else {}),
        },
    }
    for ident, node in nodes.items():
        parent = parents.get(ident)
        (nodes[parent] if parent in frames else root)["children"].append(node)
    edge_labels = {}
    by_relationship = {r["id"]: r for r in relationships}
    for r in relationships:
        if r["source_id"] not in nodes or r["destination_id"] not in nodes:
            continue
        # A deployment link may have no description; with nothing to say it has no label.
        text = " ".join(
            part
            for part in (
                r["description"],
                f"[{r['technology']}]" if r.get("technology") else "",
                claim_cue(r.get("status")),
            )
            if part
        )
        elk_labels = []
        if text:
            label = Label(
                [TextLine(t, 11) for t in wrap_to_width(text, LABEL_MAX_WIDTH, 11)]
            )
            edge_labels[r["id"]] = label
            elk_labels.append(
                {
                    "text": text,
                    "width": label.width + 16,
                    "height": label.height + 10,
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
            }
        )
    graph = layout_graph(root)
    title_lines = wrap_to_width(title, max(400, graph["width"]), 22)
    top = PAGE_MARGIN + len(title_lines) * 33 + 25
    scene = Scene(
        title,
        max(660, graph["width"] + 2 * PAGE_MARGIN),
        graph["height"] + top + 170,
        title_lines=title_lines,
        content_top=top,
        key_y=graph["height"] + top + 40,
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
                )
            )

    visit(graph, PAGE_MARGIN, top)
    place_frame_titles(scene)
    return scene


def text_top(box: Box) -> int:
    """Distance from a box's top edge to its first text line, as every emitter draws it."""
    top = (FRAME_TEXT_TOP if box.role == "frame" else 16) + box.label.top_pad
    return top + (box.label.icon_size + 8 if box.label.icon else 0)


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
    """Keep each frame title centred unless an edge crosses it; then move it to the
    frame's left, then its right, taking the first clear place (fewest crossings if none).
    `roles` names the boxes whose text is placed this way."""
    for box in scene.boxes:
        if box.role not in roles:
            continue
        free = (box.width - box.label.width) / 2 - FRAME_TITLE_INSET
        if free <= 0:
            continue
        places = (0, -free, free)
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
            box.label.width + 20 > box.width or box.label.height + 20 > box.height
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


def build_view_scene_elk(model: dict, view: dict):
    by_id = {e["id"]: e for e in model["elements"]}
    boundary = view.get("boundary_id")
    elements = [by_id[i] for i in view["element_ids"] if i != boundary]
    relationships = [
        r for r in model["relationships"] if r["id"] in view["relationship_ids"]
    ]
    parents, frames = {}, {}
    if boundary:
        frames[boundary] = by_id[boundary]
        parents.update(
            {e["id"]: boundary for e in elements if e.get("parent_id") == boundary}
        )
    groups = {}
    for e in elements:
        if e.get("group"):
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
    )


def layout_counts(scene: Scene) -> dict:
    """What choose_scene compares: blocking collisions and findings, non-blocking
    warnings, crossings, and the overall score."""
    from .readability import layout_warnings, readability_findings, score_scene  # readability imports this module

    score = score_scene(scene)
    return {
        "collisions": len(scene_collisions(scene)),
        "findings": len(readability_findings(scene)),
        "warnings": len(layout_warnings(scene)),
        "crossings": score["crossings"],
        "score": score["score"],
    }


COMPARED = ("collisions", "findings", "warnings", "crossings")


def preferred_scene(baseline, trials, measure=layout_counts):
    """The baseline, or the trial that improves on it without being worse anywhere: no
    more collisions, findings, warnings or crossings, and fewer of at least one. Among
    such trials, fewer warnings win, then fewer crossings, the score, and the earlier
    trial."""
    base = measure(baseline)
    eligible = []
    for order, trial in enumerate(trials):
        found = measure(trial)
        if all(found[k] <= base[k] for k in COMPARED) and any(found[k] < base[k] for k in COMPARED):
            key = (found["collisions"] + found["findings"], found["warnings"], found["crossings"],
                   found["score"], order)
            eligible.append((key, trial))
    return min(eligible, key=lambda e: e[0])[1] if eligible else baseline


def choose_scene(title, elements, relationships, parents, frames, direction="auto"):
    from .readability import LABEL_REACH_PX, _label_reach  # readability imports this module

    def built(d, feedback=False, label_ends=None):
        return build_scene(
            title, elements, relationships, parents=parents, frames=frames,
            direction=d, feedback=feedback, label_ends=label_ends,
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
    # Trials: the other direction, cycle-closing edges routed around the boxes, and
    # labels far from both of their boxes moved to the source or the target end.
    candidates = dict(plain)
    candidates.update({(d, True): built(d, True) for d in directions})
    trials = [s for k, s in candidates.items() if k != key]
    for (d, feedback), scene in candidates.items():
        boxes = {b.id: b for b in scene.boxes}
        far = [e.id for e in scene.edges if _label_reach(e, boxes) > LABEL_REACH_PX]
        for end in ("TAIL", "HEAD") if far else ():
            trials.append(built(d, feedback, {ident: end for ident in far}))
    return preferred_scene(baseline, trials)
