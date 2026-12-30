"""Transparent layout diagnostics; density never removes content."""

import math

from .scene import Scene, frame_title_crossings
from .style import NAME

# Non-blocking warning thresholds, calibrated on 2026-12-02 against the 85 views of the
# six example plans: the payments webhook arrow (containers-r6) detours 2,378 px and its
# label sits 913 px from either box; no other route detours more than 1,146 px, and the
# longest straight arrow's label sits 644 px from its boxes.
DETOUR_EXCESS_PX = 1500
LABEL_REACH_PX = 800
# How a diagram is read without zoom: as wide as a full-HD screen, with one scroll down.
# And the smallest readable card name there.
SCREEN = (1920, 2 * 1080)
READABLE_PX = 10
TOO_SMALL = "readability-text-too-small"


def name_size_on_screen(scene: Scene) -> float:
    """The size of card names, in px, when the page is fitted to SCREEN."""
    return NAME * min(1, SCREEN[0] / scene.width, SCREEN[1] / scene.height)


def _route_length(points) -> float:
    return sum(abs(b[0] - a[0]) + abs(b[1] - a[1]) for a, b in zip(points, points[1:]))


def _detour_excess(edge) -> float:
    """How much longer the route is than the Manhattan distance between its ends."""
    if len(edge.points) < 2 or edge.source_id == edge.destination_id:
        return 0
    (ax, ay), (bx, by) = edge.points[0], edge.points[-1]
    return _route_length(edge.points) - (abs(bx - ax) + abs(by - ay))


def _label_reach(edge, boxes) -> float:
    """Distance from the label centre to the nearer of the two boxes the arrow joins."""
    ends = [boxes.get(edge.source_id), boxes.get(edge.destination_id)]
    if not edge.label or None in ends or edge.source_id == edge.destination_id:
        return 0
    cx = edge.label.x + edge.label.width / 2
    cy = edge.label.y + edge.label.height / 2

    def gap(box):
        dx = max(box.x - cx, 0, cx - box.x - box.width)
        dy = max(box.y - cy, 0, cy - box.y - box.height)
        return math.hypot(dx, dy)

    return min(gap(box) for box in ends)


def layout_warnings(scene: Scene) -> list[dict]:
    """Layout defects worth reporting that do not block publishing (yet)."""
    boxes = {b.id: b for b in scene.boxes}
    warnings = []
    for edge in scene.edges:
        excess = _detour_excess(edge)
        if excess > DETOUR_EXCESS_PX:
            warnings.append(
                {"code": "readability-long-detour", "elements": [edge.id], "value": round(excess)}
            )
        reach = _label_reach(edge, boxes)
        if reach > LABEL_REACH_PX:
            warnings.append(
                {"code": "readability-label-reach", "elements": [edge.id], "value": round(reach)}
            )
    size = name_size_on_screen(scene)
    if size < READABLE_PX:
        warnings.append({"code": TOO_SMALL, "elements": [], "value": round(size, 1)})
    for box in scene.boxes:
        # place_frame_titles found no clear place for this title.
        crossed = frame_title_crossings(scene, box) if box.role == "frame" else []
        if crossed:
            warnings.append({"code": "readability-title-crossed", "elements": [box.id, *crossed]})
    return warnings


def readability_findings(scene: Scene) -> list[dict]:
    metrics = score_scene(scene)
    findings = []
    if metrics["crossings"] > max(1, len(scene.edges)) * 1.5:
        findings.append({"code": "readability-crossings", "elements": []})
    if metrics["bends"] > max(1, len(scene.edges)) * 6:
        findings.append({"code": "readability-bends", "elements": []})
    if metrics["aspect_ratio"] > 12 and len(scene.boxes) > 1:
        findings.append({"code": "readability-aspect", "elements": []})
    def distance(a, b):
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

    for edge in scene.edges:
        if len(edge.points) > 1:
            route = sum(distance(a, b) for a, b in zip(edge.points, edge.points[1:]))
            direct = distance(edge.points[0], edge.points[-1])
            if route > max(600, direct * 6):
                findings.append({"code": "readability-detour", "elements": [edge.id]})
    return findings


def score_scene(scene: Scene) -> dict:
    crossings = 0
    segments = [
        (edge.id, a, b)
        for edge in scene.edges
        for a, b in zip(edge.points, edge.points[1:])
    ]
    for i, (ident, a, b) in enumerate(segments):
        for other, c, d in segments[i + 1 :]:
            if ident == other:
                continue
            if (
                a[0] == b[0]
                and c[1] == d[1]
                and min(c[0], d[0]) < a[0] < max(c[0], d[0])
                and min(a[1], b[1]) < c[1] < max(a[1], b[1])
            ):
                crossings += 1
            elif (
                a[1] == b[1]
                and c[0] == d[0]
                and min(a[0], b[0]) < c[0] < max(a[0], b[0])
                and min(c[1], d[1]) < a[1] < max(c[1], d[1])
            ):
                crossings += 1
    bends = sum(max(0, len(e.points) - 2) for e in scene.edges)
    aspect = max(scene.width / scene.height, scene.height / scene.width)
    fit = name_size_on_screen(scene)
    advisories = []
    if len(scene.boxes) > 35 or len(scene.edges) > 50:
        advisories.append("Dense view; split by scope or use small-multiples")
    if aspect > 5:
        advisories.append("Long page; consider a different direction")
    boxes = {b.id: b for b in scene.boxes}
    return {
        "crossings": crossings,
        "bends": bends,
        "detour_excess_max": round(max((_detour_excess(e) for e in scene.edges), default=0)),
        "label_reach_max": round(
            max((_label_reach(e, boxes) for e in scene.edges), default=0)
        ),
        "aspect_ratio": round(aspect, 3),
        "name_px_on_screen": round(fit, 1),
        # One px below the readable size weighs as much as one and a half crossings.
        "score": crossings * 100 + bends * 3 + aspect + 150 * max(0, READABLE_PX - fit),
        "advisories": advisories,
    }
