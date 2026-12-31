"""Five overview styles derived from the canonical C4 model, never a fifth C4 level."""

from copy import deepcopy
from dataclasses import replace
import math
import re
from .lanes import STEP, flow_steps, merge_zones, plan_steps, whole_path
from .model import (
    CLAIM_STATUSES,
    ELEMENT_TYPE_DEPTH,
    OUTSIDE_TYPES,
    deployment_title,
    merge_flows,
    reached_through,
    slugify,
    weaker,
)
from .scene import (
    Box,
    Scene,
    build_view_scene_elk,
    choose_scene,
    header,
    place_frame_titles,
    place_legend,
)
from .style import FRAME, INK, STANDARD, SUBTITLE, WARN, Label, Look, TextLine, claim_cue, wrap_to_width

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


MOST_BOXES, MOST_CAPABILITIES = 12, 7


def _capabilities(model: dict) -> dict[str, list[dict]]:
    """Name -> containers, for each group of the plan and each container without one. Empty
    when that is more than a reader takes in at once."""
    found: dict[str, list[dict]] = {}
    for e in model["elements"]:
        if e["type"] == "container":
            found.setdefault(e.get("group") or e["name"], []).append(e)
    return found if len(found) <= MOST_CAPABILITIES else {}


def _weakest(items) -> dict:
    stated = [i["status"] for i in items if i.get("status")]
    return {"status": min(stated, key=CLAIM_STATUSES.index)} if stated else {}


def executive_data(model: dict):
    """What the system is for: who starts it, its capabilities, the outside systems and the
    numbered main path, in at most MOST_BOXES boxes. A plan without groups for a large
    system gives the system context; plan-review asks for the groups."""
    view = next((v for v in model["views"] if v["type"] == "container"), None)
    found = _capabilities(model) if view else {}
    outside = [e for e in model["elements"] if e["type"] in OUTSIDE_TYPES and e["id"] != (view or {}).get("boundary_id")]
    if not found:
        context = next(v for v in model["views"] if v["type"] == "context")
        shown = [e for e in model["elements"] if e["id"] in context["element_ids"]]
        return shown, [r for r in model["relationships"] if r["id"] in context["relationship_ids"]], {}, {}
    boundary = next(e for e in model["elements"] if e["id"] == view["boundary_id"])
    cards, home = [], {}  # `--` never occurs in a model id
    for number, (name, members) in enumerate(found.items(), 1):
        # The number keeps `Pre pay` and `Pre-pay` apart.
        ident = members[0]["id"] if len(members) == 1 else f"{slugify(name)}--group{number}"
        home.update({m["id"]: ident for m in members})
        cards.append(
            members[0]
            if len(members) == 1
            else {
                "id": ident, "name": name, "type": "container", "icon": "system",
                "description": ", ".join(m["name"] for m in members),
                **_weakest(members),
                **({"unstarted": True} if any(m.get("unstarted") for m in members) else {}),
            }
        )
    flows = [
        {**f, "source_id": r["source_id"], "destination_id": r["destination_id"]}
        for r in model["relationships"]
        if r["id"] in view["relationship_ids"]
        for f in r.get("flows") or [{**r, "id": (r.get("flow_ids") or [r["id"]])[0]}]
    ]
    busy = {end for f in flows if STEP.match(f["description"]) for end in (f["source_id"], f["destination_id"])}
    both = {f["source_id"] for f in flows} & {f["destination_id"] for f in flows}
    boxes = len(cards) + sum(1 + (e["id"] in both) for e in outside)
    for kind, word in (("person", "people"), ("software_system", "systems")):
        rest = [e for e in outside if e["type"] == kind and e["id"] not in busy]
        if boxes <= MOST_BOXES or len(rest) < 2:
            continue
        # Those outside the main path share one card, which names them all.
        more = {
            "id": f"{kind.replace('_', '-')}--more", "name": f"{len(rest)} other {word}", "type": kind,
            "description": ", ".join(e["name"] for e in rest), **_weakest(rest),
            **({"external": True} if kind == "software_system" else {}),
        }
        boxes -= len(rest) - 1
        home.update({e["id"]: more["id"] for e in rest})
        outside = [e for e in outside if e not in rest] + [more]
    pairs, inside = {}, {}
    for f in flows:
        a, b = (home.get(f[k], f[k]) for k in ("source_id", "destination_id"))
        if a != b:
            pairs.setdefault((a, b), []).append(f)
        elif STEP.match(f["description"]):
            inside.setdefault(a, []).append(f)
    relationships = []
    for n, ((a, b), entries) in enumerate(pairs.items(), 1):
        # The main path, or else one flow and how many more there are.
        steps = [f for f in entries if STEP.match(f["description"])]
        kept = steps or [
            {**entries[0], "description": entries[0]["description"]
             + (f" (+{len(entries) - 1} more)" if len(entries) > 1 else "")}
        ]
        relationships.append(merge_flows(f"overview--r{n}", a, b, kept))
    # Steps between two containers of one capability are listed on its card, so that the
    # path has no gap.
    numbers = {n for r in relationships for n in flow_steps(r)} | {
        int(STEP.match(f["description"])[1]) for fs in inside.values() for f in fs
    }
    if numbers == plan_steps(model) == set(range(1, len(numbers) + 1)):
        def step(f):
            return int(STEP.match(f["description"])[1])

        cards = [
            # A card is no stronger than the steps it lists.
            {**c, **_weakest([c, *inside[c["id"]]]),
             "notes": [f["description"] for f in sorted(inside[c["id"]], key=step)],
             "inner_steps": [step(f) for f in inside[c["id"]]]}
            if c["id"] in inside
            else c
            for c in cards
        ]
    else:
        relationships = whole_path(relationships, every=plan_steps(model))
    return outside + cards, relationships, {c["id"]: boundary["id"] for c in cards}, {boundary["id"]: boundary}


def overview_data(model: dict, style: str):
    normalize_overview_styles(style)
    if style == "executive":
        return executive_data(model)
    by_id = {e["id"]: e for e in model["elements"]}
    depth = 3 if style == "progressive" else 4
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
    relationships = whole_path(relationships, every=plan_steps(model))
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
        subtitle=model["system"]["description"],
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


def _external_calls(model: dict, instance: dict) -> list[str]:
    """The lines on an instance's card that name the external systems it calls, one line for
    each claim. A system that the deployment's own links already lead to is left out. One
    observed flow is enough to say that a system is called, so the strongest claim counts."""
    deployment = model["deployment"]
    placed = {i["id"]: i["element_id"] for i in deployment["instances"]}
    drawn = {placed.get(i, i) for i in reached_through(deployment, [instance["id"]])}
    external = {e["id"]: e["name"] for e in model["elements"] if e.get("external")}
    # The containers view has the calls of a container, the context view those of the system.
    shown = {i for v in model["views"] if v["type"] in {"context", "container"} for i in v["relationship_ids"]}
    flows: dict[str, list[dict]] = {}
    for r in model["relationships"]:
        target = r["destination_id"]
        if r["id"] in shown and r["source_id"] == instance["element_id"] and target in external and target not in drawn:
            flows.setdefault(target, []).extend(r.get("flows") or [r])
    names: dict[str, list[str]] = {}
    for target, calls in flows.items():
        strongest = max(calls, key=lambda f: CLAIM_STATUSES.index(f.get("status") or "observed"))
        names.setdefault(claim_cue(strongest), []).append(external[target])
    return [f"Calls {', '.join(names[cue])}" + (f" ({cue.lower()})" if cue else "") for cue in sorted(names)]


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
    # A part that a caller or another part reaches, also through a load balancer, has a caller.
    called = reached_through(
        deployment, {e["id"] for e in model["elements"] if e["type"] in OUTSIDE_TYPES}
        | {i["id"] for i in mine("instances")}
    )
    for instance in mine("instances"):
        # The card's id is the instance's; `element_id` names the element it runs.
        element = by_id[instance["element_id"]]
        card = {**element, "id": instance["id"], "element_id": instance["element_id"]}
        # The card shows the weaker of the two claims, and cites what shows the placement.
        card |= {"element_status": element.get("status"), "placement_status": instance.get("status")}
        if status := weaker(instance.get("status"), element.get("status")):
            card["status"] = status
        if "evidence_ids" in instance:
            card["evidence_ids"] = instance["evidence_ids"]
        if instance["id"] in called:
            card.pop("unstarted", None)
        if calls := _external_calls(model, instance):
            card["notes"] = calls
        cards.append(card)
        parents[instance["id"]] = instance["node_id"]
    linked = {end for r in mine("relationships") for end in (r["source_id"], r["destination_id"])}
    # People, triggers and external systems are on no node: they sit beside the cloud. One
    # that is only called has no arrow here; its callers' cards name it.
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
    relationships = whole_path(relationships, every=plan_steps(model))
    if not look.expand_zones:
        frames, parents, cards, relationships = merge_zones(frames, parents, cards, relationships)
    title = deployment_title(model, env["id"])
    return choose_scene(
        title, cards, relationships, parents, frames, direction,
        subtitle=model["system"]["description"], look=look,
    )
