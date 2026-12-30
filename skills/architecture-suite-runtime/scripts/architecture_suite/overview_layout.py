"""Five overview styles derived from the canonical C4 model, never a fifth C4 level."""

from copy import deepcopy
from dataclasses import replace
import math
import re
from .lanes import merge_zones
from .model import ELEMENT_TYPE_DEPTH, OUTSIDE_TYPES, deployment_title, merge_flows
from .scene import (
    Box,
    Scene,
    build_view_scene_elk,
    choose_scene,
    header,
    place_frame_titles,
    place_legend,
)
from .style import FRAME, INK, STANDARD, SUBTITLE, WARN, Label, Look, TextLine, wrap_to_width

# Below the 6000 px PNG cap, leaving room for the page margin.
SMALL_MULTIPLES_MAX_WIDTH = 5600

PANEL_PREFIX = re.compile(r"panel-(\d+)-")

OVERVIEW_STYLES = (
    "executive",
    "progressive",
    "hierarchy",
    "small-multiples",
    "complete",
)


def normalize_overview_styles(styles=None) -> tuple[str, ...]:
    if styles is None:
        return ("progressive",)
    if isinstance(styles, str):
        styles = [styles]
    requested = [s.strip() for v in styles for s in v.split(",") if s.strip()]
    if not requested or set(requested) - set(OVERVIEW_STYLES) - {"all"}:
        raise ValueError("Unknown or empty overview style")
    return tuple(s for s in OVERVIEW_STYLES if "all" in requested or s in requested)


def overview_data(model: dict, style: str):
    normalize_overview_styles(style)
    by_id = {e["id"]: e for e in model["elements"]}
    depth = 2 if style == "executive" else 3 if style == "progressive" else 4
    elements = [
        deepcopy(e) for e in model["elements"] if ELEMENT_TYPE_DEPTH[e["type"]] <= depth
    ]
    parents, frames = {}, {}
    visible = {e["id"] for e in elements}
    for e in elements:
        if e.get("parent_id") in visible:
            parents[e["id"]] = e["parent_id"]
    # Model order, not set order: frame order feeds ELK and must not depend on hash seeds.
    framed = set(parents.values())
    frames.update((e["id"], e) for e in elements if e["id"] in framed)
    # One representative per original flow, at the finest scope whose endpoints remain visible.
    selected = {}
    for r in model["relationships"]:
        if {r["source_id"], r["destination_id"]} <= visible:
            rank = sum(
                ELEMENT_TYPE_DEPTH[by_id[x]["type"]]
                for x in (r["source_id"], r["destination_id"])
            )
            for flow in r.get("flow_ids") or [r["id"]]:  # [] means none recorded
                if flow not in selected or rank > selected[flow][0]:
                    selected[flow] = (rank, r)
    # A merged arrow keeps only the flows assigned to it; the rest are drawn finer.
    assigned: dict[str, list] = {}
    for flow, (_, r) in selected.items():
        assigned.setdefault(r["id"], []).append(flow)
    relationships = []
    for r in {r["id"]: r for _, r in selected.values()}.values():
        details = {f["id"]: f for f in r.get("flows") or [] if isinstance(f, dict)}
        mine = [f for f in r.get("flow_ids") or [] if f in assigned[r["id"]]]
        # Rebuilt only when every kept flow has its details; otherwise drawn as stored.
        if mine and len(mine) < len(r["flow_ids"]) and all(f in details for f in mine):
            r = merge_flows(r["id"], r["source_id"], r["destination_id"], [details[f] for f in mine])
        relationships.append(r)
    if style == "hierarchy":
        relationships = []
    return (
        [e for e in elements if e["id"] not in frames],
        relationships,
        parents,
        frames,
    )


def build_overview_scene(
    model: dict,
    style: str = "progressive",
    view_scenes: dict | None = None,
    direction: str = "auto",
    look: Look = STANDARD,
) -> Scene:
    """`view_scenes` maps view IDs to scenes already built for this model; panels use
    copies of them, since building a panel moves and renames its boxes. `direction`
    lays out the other styles; panels keep their own views' directions."""
    title = (
        model["system"]["name"] + " · " + style.replace("-", " ").capitalize() + " overview"
    )
    if style != "small-multiples":
        elements, relationships, parents, frames = overview_data(model, style)
        return choose_scene(
            title, elements, relationships, parents, frames, direction,
            subtitle=model["system"]["description"],
            look=replace(look, describe=True) if style == "executive" else look,
        )
    view_scenes = view_scenes or {}
    scenes = [
        deepcopy(view_scenes[v["id"]])
        if v["id"] in view_scenes
        else build_view_scene_elk(model, v, look)
        for v in model["views"]
    ]
    # Every expanded scope gets a panel; retain all repeated L3/L4 scopes. Panels fill
    # rows in reading order at their own widths up to a landscape target, so one wide
    # view does not widen every panel (which overflowed PNG limits on moderate models).
    gap = 24
    area = sum(s.width * s.height for s in scenes)
    target = max(
        max((s.width for s in scenes), default=660),
        min(SMALL_MULTIPLES_MAX_WIDTH, math.ceil(math.sqrt(area * 1.5))),
    )
    rows: list[list[int]] = []
    for index, scene in enumerate(scenes):
        if rows and sum(scenes[i].width + gap for i in rows[-1]) + scene.width <= target:
            rows[-1].append(index)
        else:
            rows.append([index])
    width = max(
        (sum(scenes[i].width for i in row) + gap * (len(row) - 1) for row in rows),
        default=660,
    )
    heights = [max(scenes[i].height for i in row) for row in rows]
    # Text formats read like the panels when they all run the same way.
    panel_directions = {s.direction for s in scenes}
    titles, subtitles, top = header(title, model["system"]["description"], width - 96)
    result = Scene(
        title,
        width,
        0,
        title_lines=titles,
        subtitle_lines=subtitles,
        content_top=top,
        direction=panel_directions.pop() if len(panel_directions) == 1 else "",
    )
    y = top
    offsets = {}
    for row in rows:
        x = 0
        for i in row:
            offsets[i] = x
            x += scenes[i].width + gap
    row_end = {row[-1]: heights[n] for n, row in enumerate(rows)}
    for index, scene in enumerate(scenes):
        prefix = f"panel-{index}-"
        x_offset = offsets[index]
        column_width = scene.width
        for box in scene.boxes:
            box.id = prefix + box.id
            box.parent_id = prefix + box.parent_id if box.parent_id else None
            box.y += y
            box.x += x_offset
        for edge in scene.edges:
            edge.id = prefix + edge.id
            edge.source_id = prefix + edge.source_id
            edge.destination_id = prefix + edge.destination_id
            edge.points = [(x + x_offset, py + y) for x, py in edge.points]
            if edge.step_at:
                edge.step_at = (edge.step_at[0] + x_offset, edge.step_at[1] + y)
            if edge.label:
                edge.label.id = prefix + edge.label.id
                edge.label.y += y
                edge.label.x += x_offset
        # Panel titles are measured labels and live in the panel's reserved title area.
        # Their ID never reuses a box ID (an element may be called `title`).
        title_id, suffix = prefix + "title", 2
        taken = {box.id for box in scene.boxes}
        while title_id in taken:
            title_id, suffix = f"{prefix}title-{suffix}", suffix + 1
        result.boxes.append(
            Box(
                title_id,
                "panel-title",
                48 + x_offset,
                y + 4,
                column_width - 96,
                scene.content_top - 12,
                Label(
                    [
                        TextLine(t, FRAME + 4, True, INK)
                        for t in wrap_to_width(scene.title, column_width - 140, FRAME + 4, bold=True)
                    ]
                    + ([TextLine(scene.banner, SUBTITLE, True, WARN)] if scene.banner else [])
                ),
            )
        )
        result.boxes.extend(scene.boxes)
        result.edges.extend(scene.edges)
        if index in row_end:
            y += row_end[index]
    result.key_y = y
    place_frame_titles(result, roles=("panel-title",))
    place_legend(result)
    return result


def panel_groups(scene: Scene) -> list[tuple[Box, list[Box]]]:
    """Small-multiples panels in order: each title box with the panel's top-level boxes.

    Every box of a small-multiples scene has a `panel-<n>-` ID prefix; other scenes
    have no panel-title boxes and return an empty list.
    """
    groups: dict[str, tuple[Box, list[Box]]] = {
        PANEL_PREFIX.match(b.id).group(1): (b, [])
        for b in scene.boxes
        if b.role == "panel-title"
    }
    for b in scene.boxes if groups else ():
        if b.role != "panel-title" and b.parent_id is None:
            groups[PANEL_PREFIX.match(b.id).group(1)][1].append(b)
    return list(groups.values())


def build_cloud_scene(
    model: dict,
    direction: str = "auto",
    environment: str | None = None,
    look: Look = STANDARD,
) -> Scene:
    """One environment's deployment view: its nodes are frames; its infrastructure
    nodes and instances are cards, and its deployment relationships are the arrows.
    Without an `environment` id, the model's first environment is drawn. Availability zones
    that hold the same things share one frame unless `look.expand_zones`."""
    deployment = model["deployment"]
    env = next(
        e
        for e in deployment["environments"]
        if environment is None or e["id"] == environment
    )

    def mine(key):
        return [item for item in deployment[key] if item["environment"] == env["id"]]

    by_id = {e["id"]: e for e in model["elements"]}
    frames = {n["id"]: n for n in mine("nodes")}
    parents = {n["id"]: n["parent_id"] for n in frames.values() if n.get("parent_id")}
    # Only a cloud node states its provider; the boundaries inside it take it over.
    for ident, node in frames.items():
        root = node
        while root.get("parent_id") and not root.get("provider"):
            root = frames[root["parent_id"]]
        frames[ident] = {**node, "provider": root.get("provider")}
    cards = []
    for infra in mine("infrastructure_nodes"):
        # `kind` is the infrastructure role: load-balancer.
        cards.append(
            {
                "id": infra["id"],
                "name": infra["name"],
                "type": "infrastructure_node",
                "kind": infra["role"],
                "description": "",
                **{
                    k: infra[k]
                    for k in ("technology", "cloud", "status", "evidence_ids")
                    if k in infra
                },
            }
        )
        parents[infra["id"]] = infra["parent_id"]
    for instance in mine("instances"):
        # The card's id is the instance's; `element_id` names the element it runs.
        card = {**by_id[instance["element_id"]], "id": instance["id"], "element_id": instance["element_id"]}
        # The placement's own claim and evidence, when it states them, replace the element's.
        for key in ("status", "evidence_ids"):
            if key in instance:
                card[key] = instance[key]
        cards.append(card)
        parents[instance["id"]] = instance["node_id"]
    linked = {end for r in mine("relationships") for end in (r["source_id"], r["destination_id"])}
    # People, triggers and external systems are on no node: they sit beside the cloud.
    cards += [e for e in model["elements"] if e["id"] in linked and e["type"] in OUTSIDE_TYPES]
    # A link implied by a merged arrow keeps that arrow's flows, one label line for each.
    flows = {r["id"]: r.get("flows", []) for r in model["relationships"]}
    relationships = [
        {
            **r,
            "description": r.get("description", ""),
            "flows": flows.get(r.get("linked_relationship_id"), []),
        }
        for r in mine("relationships")
    ]
    if not look.expand_zones:
        frames, parents, cards, relationships = merge_zones(frames, parents, cards, relationships)
    title = deployment_title(model, env["id"])
    return choose_scene(
        title, cards, relationships, parents, frames, direction,
        subtitle=model["system"]["description"], look=look,
    )
