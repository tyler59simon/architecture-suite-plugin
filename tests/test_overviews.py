"""The executive overview, the hierarchy and the pages of a large system."""

from architecture_suite.overview_layout import MOST_BOXES, build_overview_scene
from architecture_suite.plan import compile_plan
from architecture_suite.readability import TOO_SMALL, layout_warnings
from architecture_suite.renderers import _scene, diagram_specs, expected_artifact_paths
from architecture_suite.review import review_plan
from architecture_suite.scene import Scene, scene_collisions


def named(name, **extra):
    return {"name": name, "description": f"Is the {name}", "evidence": "doc", **extra}


def flow(source, destination, text="Calls", order=None):
    return {"from": source, "to": destination, "description": text, "evidence": "doc",
            **({"order": order} if order else {})}


def shop(containers, flows, people=("Shopper",), systems=("Bank",)):
    return {
        "system": {"name": "Shop", "description": "Sells things", "classification": "internal", "scope": "all"},
        "people": [named(n) for n in people],
        "external_systems": [named(n) for n in systems],
        "containers": containers,
        "flows": flows,
    }


GROUPED = [named("Web", group="Checkout"), named("Cart", group="Checkout"),
           named("Payments", group="Billing"), named("Ledger", group="Billing"), named("Mailer")]
PATH = [flow("Shopper", "Web", "Pays", 1), flow("Web", "Cart", "Reads the cart", 2),
        flow("Cart", "Payments", "Requests payment", 3), flow("Payments", "Bank", "Charges the card", 4),
        flow("Payments", "Ledger", "Books"), flow("Payments", "Mailer", "Sends receipts")]


def executive(plan):
    model, _ = compile_plan(plan)
    return model, build_overview_scene(model, "executive")


def names(scene):
    return {b.element["name"] for b in scene.boxes if b.role == "card"}


def test_the_executive_overview_shows_capabilities_and_the_whole_path():
    _, scene = executive(shop(GROUPED, PATH))
    assert names(scene) == {"Shopper", "Bank", "Checkout", "Billing", "Mailer"}
    assert sorted(n for e in scene.edges for n in e.steps) == [1, 3, 4]
    # Step 2 is inside Checkout, so its card lists it.
    (checkout,) = [b for b in scene.boxes if b.element["name"] == "Checkout"]
    text = checkout.label.plain()
    assert "2. Reads the cart" in text and "Web, Cart" in text
    assert not scene_collisions(scene)


def test_people_and_systems_off_the_path_share_a_card_when_there_are_many():
    people = ["Shopper", *(f"Clerk {n}" for n in range(6))]
    systems = ["Bank", *(f"Partner {n}" for n in range(8))]
    flows = PATH + [flow(f"Clerk {n}", "Web") for n in range(6)] + [flow("Ledger", f"Partner {n}") for n in range(8)]
    _, scene = executive(shop(GROUPED, flows, people, systems))
    assert sum(b.role == "card" for b in scene.boxes) <= MOST_BOXES
    assert {"Shopper", "Bank", "6 other people", "8 other systems"} <= names(scene)
    (more,) = [b for b in scene.boxes if b.element["name"] == "6 other people"]
    assert all(f"Clerk {n}" in more.label.unwrapped() for n in range(6))


def test_a_large_system_without_groups_falls_back_to_its_context_and_asks():
    plan = shop([named(f"Part {n}") for n in range(9)], [flow("Shopper", "Part 0"), flow("Part 0", "Bank")])
    _, scene = executive(plan)
    assert names(scene) == {"Shopper", "Shop", "Bank"}
    assert "no-capabilities" in {f["code"] for f in review_plan(plan)["findings"]}


def test_a_numbered_path_is_not_bent_around_group_frames():
    def frames(flows):
        model, _ = compile_plan(shop(GROUPED, flows))
        view = next(v for v in model["views"] if v["type"] == "container")
        return {b.element["name"] for b in _scene(model, view).boxes if b.role == "frame"}

    assert frames(PATH) == {"Shop"}
    assert frames([{k: v for k, v in f.items() if k != "order"} for f in PATH]) == {"Shop", "Checkout", "Billing"}


def test_the_hierarchy_puts_people_above_and_outside_systems_below():
    model, _ = compile_plan(shop([named(f"Part {n}") for n in range(12)], []))
    model["elements"].sort(key=lambda e: e["id"])
    scene = build_overview_scene(model, "hierarchy")
    y = {b.id: b.y for b in scene.boxes}
    assert y["shopper"] < y["shop"] < y["bank"]
    parts = [b for b in scene.boxes if b.id.startswith("part")]
    assert len({b.x for b in parts}) > 2 and len({b.y for b in parts}) > 1
    assert not scene_collisions(scene)


def test_a_containers_view_above_twenty_gets_a_page_for_each_group():
    containers = [named(f"Part {n}", group="Left" if n < 11 else "Right") for n in range(21)]
    flows = [flow("Shopper", "Part 0"), flow("Part 0", "Part 1"), flow("Part 1", "Part 20")]
    model, _ = compile_plan(shop(containers, flows))
    paths = expected_artifact_paths(model, {"svg"}, ["executive"])
    assert [p for p in paths if p.startswith("02-")] == [
        "02-containers/containers.svg", "02-containers/containers-left.svg", "02-containers/containers-right.svg"]
    right = dict(diagram_specs(model))["02-containers/containers-right"]
    scene = _scene(model, right)
    assert scene.title == "Shop · Right" and "Part 0" not in names(scene) and "Shopper" not in names(scene)
    assert {b.element["name"] for b in scene.boxes if (b.element or {}).get("neighbour")} == {"Part 1"}
    small, _ = compile_plan(shop(containers[:15], []))
    assert not any("containers-" in base for base, _ in diagram_specs(small))


def test_small_text_is_a_warning():
    def codes(width, height):
        return {w["code"] for w in layout_warnings(Scene("x", width, height))}

    assert TOO_SMALL not in codes(1900, 2100) and TOO_SMALL not in codes(3000, 1000)
    assert TOO_SMALL in codes(4000, 1000) and TOO_SMALL in codes(1000, 4000)


def test_review_asks_for_the_path_and_for_shorter_words():
    flows = [flow("Shopper", "Web", "Enters all of the card details at the checkout page"),
             flow("Web", "Cart"), flow("Cart", "Payments"), flow("Payments", "Bank")]
    plan = shop([*GROUPED, named("Customer Loyalty Points Calculation Service")], flows)
    found = {f["code"]: f["message"] for f in review_plan(plan)["findings"]}
    assert {"no-main-path", "long-arrow-labels", "long-names"} <= found.keys()
    assert "Enters all of" in found["long-arrow-labels"]
    gap = shop(GROUPED, [f for f in PATH if f.get("order") != 2])
    assert "main-path-gap" in {f["code"] for f in review_plan(gap)["findings"]}


def test_capabilities_with_similar_names_keep_their_own_cards():
    from architecture_suite.overview_layout import executive_data

    plan = shop([named("Cart", group="Pre pay"), named("Price", group="Pre pay"),
                 named("Card", group="Pre-pay"), named("Risk", group="Pre-pay")],
                [flow("Shopper", "Cart"), flow("Price", "Card")])
    cards, arrows, *_ = executive_data(compile_plan(plan)[0])
    ids = {c["name"]: c["id"] for c in cards}
    assert ids["Pre pay"] != ids["Pre-pay"]
    assert (ids["Pre pay"], ids["Pre-pay"]) in {(r["source_id"], r["destination_id"]) for r in arrows}


def test_a_capability_is_no_stronger_than_the_steps_on_its_card():
    from architecture_suite.overview_layout import executive_data

    steps = [flow("Shopper", "Cart", "Orders", 1), {**flow("Cart", "Price", "Asks", 2), "status": "proposed"}]
    plan = shop([named("Cart", group="Sales"), named("Price", group="Sales")], steps)
    card = next(c for c in executive_data(compile_plan(plan)[0])[0] if c["name"] == "Sales")
    assert (card["notes"], card["status"]) == (["2. Asks"], "proposed")
