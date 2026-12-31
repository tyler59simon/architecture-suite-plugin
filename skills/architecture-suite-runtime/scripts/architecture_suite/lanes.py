"""Reading order: who starts a flow comes first, what it reaches follows, and the
numbered steps of a plan make the main path."""

from __future__ import annotations
import re

STEP = re.compile(r"(\d+)\. ")  # `order: 4` in a plan is the text "4. Starts authorization"
TWIN = "--called"  # id suffix of the second card of an outside system
ZONES = {"availability-zone", "zone"}  # Google Cloud says zone


def flow_steps(relationship: dict) -> list[int]:
    """The step numbers of an arrow, in order; empty when the plan numbers none of its flows."""
    texts = [f.get("description", "") for f in relationship.get("flows") or []]
    found = (STEP.match(t) for t in texts or [relationship.get("description", "")])
    return sorted({int(m[1]) for m in found if m})


def plan_steps(model: dict) -> set[int]:
    """Every step number of the plan, whichever view shows it."""
    return {n for r in model["relationships"] for n in flow_steps(r)}


def whole_path(relationships: list[dict], inner=frozenset(), every=None) -> list[dict]:
    """The arrows as given when their steps, with the `inner` ones that cards list, run
    1, 2, 3 without a gap and are `every` step of the plan; else without their numbers. A view
    that hides some steps would show a path with holes, or one that ends too early."""
    steps = {n for r in relationships for n in flow_steps(r)} | set(inner)
    if steps == set(range(1, len(steps) + 1)) and (every is None or steps == every):
        return relationships

    def plain(item):
        parts = item.get("description", "").split("; ")
        return {**item, "description": "; ".join(STEP.sub("", p, count=1) if STEP.match(p) else p for p in parts)}

    return [
        {**plain(r), **({"flows": [plain(f) for f in r["flows"]]} if r.get("flows") else {})}
        if flow_steps(r)
        else r
        for r in relationships
    ]


def _flows(relationships: list[dict]) -> tuple[dict, dict]:
    outgoing, incoming = {}, {}
    for r in relationships:
        if r["source_id"] != r["destination_id"]:
            outgoing.setdefault(r["source_id"], []).append(r)
            incoming.setdefault(r["destination_id"], []).append(r)
    return outgoing, incoming


def split_callers(elements, relationships, parents, frames) -> tuple[list[dict], list[dict]]:
    """Draw an outside system twice when it both calls the framed system and is called by
    it: once with the callers and once with the called systems. One card would need an
    arrow back around the whole page."""
    if not frames:
        return elements, relationships
    outgoing, incoming = _flows(relationships)
    twins = {
        e["id"]: {**e, "id": e["id"] + TWIN, "element_id": e["id"], "shown_twice": True}
        for e in elements
        if e["id"] not in parents and e["id"] in outgoing and e["id"] in incoming
    }
    if not twins:
        return elements, relationships
    return (
        [{**e, "shown_twice": True} if e["id"] in twins else e for e in elements]
        + list(twins.values()),
        [
            {**r, "destination_id": twins[r["destination_id"]]["id"]}
            if r["destination_id"] in twins and r["source_id"] != r["destination_id"]
            else r
            for r in relationships
        ],
    )


def reading_order(elements, relationships, parents) -> tuple[list[dict], list[dict]]:
    """Elements and arrows in the order a reader meets them: from each caller along its
    flows, the numbered steps first. ELK keeps this order where it can."""
    outgoing, incoming = _flows(relationships)
    last = len(relationships) + 1

    def first_step(r):
        return (flow_steps(r) or [10**6])[0]

    for flows in outgoing.values():
        flows.sort(key=first_step)  # stable: plan order among unnumbered flows
    by_id = {e["id"]: e for e in elements}
    starts = sorted(
        (e["id"] for e in elements if e["id"] in outgoing and e["id"] not in incoming),
        key=lambda i: (i in parents, first_step(outgoing[i][0])),
    )
    order: dict[str, int] = {}
    stack = [i for i in reversed([*starts, *by_id])]
    while stack:
        ident = stack.pop()
        if ident in order:
            continue
        order[ident] = len(order)
        stack += [r["destination_id"] for r in reversed(outgoing.get(ident, []))]
    return (
        sorted(elements, key=lambda e: order[e["id"]]),
        sorted(
            relationships,
            key=lambda r: (order.get(r["source_id"], last), order.get(r["destination_id"], last)),
        ),
    )


def lanes(elements, relationships, parents, frames) -> dict[str, str]:
    """ELK partitions of the top-level cards and frames: callers, the system, then what it
    calls. Empty when nothing outside a frame takes part."""
    outgoing, incoming = _flows(relationships)
    top = [e for e in elements if e["id"] not in parents]
    if not any(e["id"] in outgoing or e["id"] in incoming for e in top):
        return {}
    result = {ident: "1" for ident in frames if ident not in parents}
    for e in top:
        owned = e["type"] == "software_system" and not e.get("external")
        result[e["id"]] = "1" if owned else "0" if e["id"] in outgoing else "2"
    return result


def merge_zones(frames, parents, cards, relationships):
    """Draw sibling deployment nodes that hold the same things, with the same arrows, as one
    frame named after all of them. Arrows of the copies fold into one, and an arrow between two
    copies becomes a line of text in the frame. Returns the four arguments, reduced."""
    from .style import claim_cue  # style imports this module

    children: dict[str | None, list[str]] = {}
    for ident in [*frames, *(c["id"] for c in cards)]:
        children.setdefault(parents.get(ident), []).append(ident)
    card = {c["id"]: c for c in cards}

    def what(ident):
        """What a card or frame is, the same for each copy of it."""
        c = card.get(ident)
        if c is None:
            return frames[ident]["type"] if ident in frames else ident
        return str(c.get("element_id") or (c["name"], c.get("kind")))

    def cards_in(ident):
        return [ident] if ident in card else [c for i in children.get(ident, []) for c in cards_in(i)]

    ends: dict[str, set] = {}
    copies = []
    for r in relationships:
        a, b, text = r["source_id"], r["destination_id"], (r["description"], str(r.get("status")))
        if what(a) == what(b):  # an arrow between two copies becomes a note
            copies.append((a, b))
            continue
        ends.setdefault(a, set()).add(("to", what(b), *text))
        ends.setdefault(b, set()).add(("from", what(a), *text))
    # A standby that nothing calls, with a replication link from the copy in use, is the same
    # store: the note says so. A copy that makes other calls is not.
    for a, b in copies:
        for used in cards_in(a):
            for idle in cards_in(b):
                calls = ends.get(used, set())
                if what(used) == what(idle) and idle not in ends and all(c[0] == "from" for c in calls):
                    ends[idle] = calls

    def shape(ident):
        arrows = tuple(sorted(ends.get(ident, ())))
        if ident in card:
            return ("card", what(ident), str(card[ident].get("status")), arrows)
        node = frames[ident]
        inner = sorted((shape(i) for i in children.get(ident, [])), key=str)
        return ("node", node["type"], str(node.get("status")), str(node.get("instances")), arrows, *inner)

    same: dict[str, str] = {}  # every merged copy to the one that is drawn

    def fold(kept, copy):
        same[copy] = kept
        rest = sorted(children.get(copy, []), key=lambda i: str(shape(i)))
        for a, b in zip(sorted(children.get(kept, []), key=lambda i: str(shape(i))), rest):
            fold(a, b)

    def visit(parent):
        seen = {}
        for ident in children.get(parent, []):
            if ident in card:
                continue
            key = shape(ident)
            if frames[ident]["type"] in ZONES and children.get(ident) and key in seen:
                fold(seen[key], ident)
            else:
                seen[key] = ident
                visit(ident)

    visit(None)
    if not same:
        return frames, parents, cards, relationships
    names, notes, arrows = {}, {}, {}
    for copy, kept in same.items():
        if copy in frames:
            names.setdefault(kept, [frames[kept]["name"]]).append(frames[copy]["name"])
    for r in relationships:
        a, b = same.get(r["source_id"], r["source_id"]), same.get(r["destination_id"], r["destination_id"])
        if a == b:
            if r["source_id"] != r["destination_id"] and r["description"]:
                cue = claim_cue(r)
                notes.setdefault(a, {})[r["description"] + (f" ({cue.lower()})" if cue else "")] = None
            continue
        arrows.setdefault((a, b, r["description"], r.get("status")), {**r, "source_id": a, "destination_id": b})
    merged = {}
    for ident, node in frames.items():
        if ident not in same:
            merged[ident] = {
                **node,
                "name": ", ".join(dict.fromkeys(names.get(ident, [node["name"]]))),
                "notes": list(notes.get(ident, {})),
            }
    return (
        merged,
        {k: v for k, v in parents.items() if k not in same},
        [
            {**c, "notes": [*c.get("notes", []), *notes[c["id"]]]} if c["id"] in notes else c
            for c in cards
            if c["id"] not in same
        ],
        list(arrows.values()),
    )


def path_direction(relationships: list[dict]) -> dict[str, int]:
    """How strongly each arrow of the main path points forward. A step that reaches a card
    for the first time does, and an earlier step more than all later ones together, so that
    a cycle is drawn from its first step. A step back to an earlier card is not in the result."""
    steps = sorted((min(flow_steps(r)), r["id"], r) for r in relationships if flow_steps(r))
    seen, forward = set(), {}
    for step, ident, r in steps:
        if r["destination_id"] not in seen:
            forward[ident] = 2 ** max(0, 24 - step)
        seen |= {r["source_id"], r["destination_id"]}
    return forward
