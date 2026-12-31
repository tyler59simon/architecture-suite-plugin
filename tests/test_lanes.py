"""Callers first, the system next, what it calls last; a numbered path; equal zones drawn once."""

import re

import pytest

from architecture_suite.emit import render_scene_drawio, render_scene_svg, render_scene_vsdx
from architecture_suite.lanes import TWIN, merge_zones, split_callers, whole_path
from architecture_suite.overview_layout import build_cloud_scene, build_overview_scene
from architecture_suite.plan import compile_plan
from architecture_suite.renderers import render_mermaid, render_plantuml
from architecture_suite.report import render_architecture_report
from architecture_suite.scene import build_scene, build_view_scene_elk, scene_collisions
from architecture_suite.style import PATH, Look
from test_deployment_views import production


def element(ident, kind="container", **extra):
    return {"id": ident, "name": ident.title(), "type": kind, **extra}


def flow(source, destination, text="Calls"):
    return {"id": f"{source}-{destination}", "source_id": source, "destination_id": destination,
            "description": text}


PARENTS = {"web": "shop", "orders": "shop"}
FRAMES = {"shop": element("shop", "software_system")}


def shop(*relationships):
    elements = [element("bank", "software_system", external=True), element("orders"),
                element("web"), element("shopper", "person")]
    return build_scene("Shop", elements, list(relationships), parents=dict(PARENTS),
                       frames=dict(FRAMES), direction="down")


def test_flows_run_from_the_caller_to_the_called_system():
    scene = shop(flow("shopper", "web"), flow("web", "orders"), flow("orders", "bank"))
    y = {b.id: b.y for b in scene.boxes}
    assert y["shopper"] < y["shop"] < y["web"] < y["orders"] < y["bank"]
    assert not scene_collisions(scene)


def test_a_system_that_calls_and_is_called_gets_a_card_on_each_side():
    cards, arrows = split_callers(
        [element("bank", "software_system", external=True), element("web")],
        [flow("bank", "web"), flow("web", "bank")], PARENTS, FRAMES,
    )
    twin = next(e for e in cards if e["id"] == "bank" + TWIN)
    assert twin["element_id"] == "bank" and all(
        e["shown_twice"] for e in cards if e["name"] == "Bank"
    )
    assert [(r["source_id"], r["destination_id"]) for r in arrows] == [
        ("bank", "web"), ("web", "bank" + TWIN)
    ]


def test_step_numbers_need_the_whole_path():
    path = [flow("a", "b", "1. Pays"), flow("b", "c", "2. Books"), flow("c", "d", "Logs")]
    assert [r["description"] for r in whole_path(path)] == ["1. Pays", "2. Books", "Logs"]
    # A view that hides a step shows no numbers: "1, 3" would look like an error.
    gap = [flow("a", "b", "1. Pays"), flow("b", "c", "3. Books")]
    assert [r["description"] for r in whole_path(gap)] == ["Pays", "Books"]


def test_every_format_draws_the_numbered_path():
    scene = shop(flow("shopper", "web", "1. Pays"), flow("web", "orders", "2. Books"),
                 flow("orders", "bank", "Reports"))
    svg = render_scene_svg(scene)
    assert len(re.findall(rf'<path id="edge-[^>]*stroke="{PATH}"', svg)) == 2
    assert "Main path, in order" in svg
    assert "Main path, in order" in render_scene_drawio(scene)
    assert render_scene_vsdx(scene)
    model, view = {"elements": [], "relationships": [], "views": []}, {"type": "container"}
    assert re.search(rf"linkStyle \d,\d stroke:{PATH}", render_mermaid(model, view, scene=scene))
    assert render_plantuml(model, view, scene=scene).count('$tags="path"') == 2


def test_equal_zones_are_drawn_once_and_expand_on_request():
    def zones(**look):
        scene = build_cloud_scene(production(), environment="production", look=Look(**look))
        frames = [b.element for b in scene.boxes if b.role == "frame"]
        return [f["name"] for f in frames if f["type"] == "availability-zone"]

    assert zones() == ["eu-west-1a, eu-west-1b"]
    assert sorted(zones(expand_zones=True)) == ["eu-west-1a", "eu-west-1b"]


@pytest.mark.parametrize("kind", ["availability-zone", "zone"])  # Google Cloud says zone
def test_zones_with_different_contents_stay_apart(kind):
    frames = {z: element(z, kind) for z in ("a", "b")}
    cards = [element("api-1", element_id="api"), element("api-2", element_id="api"), element("db")]
    parents = {"api-1": "a", "api-2": "b"}
    assert list(merge_zones(frames, parents, cards[:2], [])[0]) == ["a"]
    assert list(merge_zones(frames, {**parents, "db": "b"}, cards, [])[0]) == ["a", "b"]


def test_the_report_lists_in_full_what_the_diagrams_leave_out(model):
    api = next(e for e in model["elements"] if e["id"] == "api")
    api["description"] = "Accepts orders | validates them"
    text = render_architecture_report(model)
    row = next(line for line in text.splitlines() if line.startswith("| API |"))
    assert "Accepts orders \\| validates them" in row and api["technology"] in row
    flows = text.split("## Flows", 1)[1]
    # A flow is drawn in several views and listed once, between its finest ends.
    assert flows.count("Queues accepted work") == 1


def test_step_numbers_sit_on_their_arrows_in_every_panel(plan):
    for f in plan["flows"]:
        f.pop("order", None)
    plan["flows"][0]["order"] = 1  # the customer's call, which several views show
    scene = build_overview_scene(compile_plan(plan)[0], "small-multiples")
    numbered = [e for e in scene.edges if e.step_at]
    assert len({e.id.split("-")[1] for e in numbered}) > 1  # in more than one panel
    for edge in numbered:
        x, y = edge.step_at
        assert any(
            min(ax, bx) - 1 <= x <= max(ax, bx) + 1 and min(ay, by) - 1 <= y <= max(ay, by) + 1
            for (ax, ay), (bx, by) in zip(edge.points, edge.points[1:])
        )


def test_only_the_first_visit_of_a_step_points_forward():
    from architecture_suite.lanes import path_direction

    def arrow(ident, a, b, text):
        return {"id": ident, "source_id": a, "destination_id": b, "description": text}

    found = path_direction([
        arrow("r1", "rider", "trips", "1. Requests"), arrow("r2", "trips", "match", "2. Publishes"),
        arrow("r3", "match", "trips", "3. Records"), arrow("r4", "match", "notify", "4. Tells"),
        arrow("r5", "notify", "match", "Reads"),
    ])
    assert found.keys() == {"r1", "r2", "r4"}  # r3 returns to an earlier card; r5 has no step
    assert found["r1"] > found["r2"] + found["r4"]


def test_a_view_numbers_its_steps_only_when_it_shows_the_whole_path(plan):
    def numbers(view_type):
        model = compile_plan(plan)[0]
        view = next(v for v in model["views"] if v["type"] == view_type)
        return [e.steps for e in build_view_scene_elk(model, view).edges if e.steps]

    assert len({n for steps in numbers("container") for n in steps}) > 1
    assert numbers("context") == []  # it hides the later steps, so "1." alone would mislead


def test_zones_with_different_arrows_stay_apart():
    frames = {z: element(z, "availability-zone") for z in ("a", "b")}
    cards = [element("api-1", element_id="api"), element("api-2", element_id="api"),
             element("stock", element_id="stock")]
    parents = {"api-1": "a", "api-2": "b"}
    one, both = [flow("api-1", "stock")], [flow("api-1", "stock"), flow("api-2", "stock")]
    assert list(merge_zones(frames, parents, cards, one)[0]) == ["a", "b"]
    assert list(merge_zones(frames, parents, cards, both)[0]) == ["a"]


def test_an_idle_standby_store_shares_the_frame_of_the_copy_in_use():
    frames = {z: element(z, "availability-zone") for z in ("a", "b")}
    cards = [element("db-1", element_id="db"), element("db-2", element_id="db"), element("api")]
    parents = {"db-1": "a", "db-2": "b"}
    called, copied = flow("api", "db-1"), flow("db-1", "db-2", "Replicates")
    assert list(merge_zones(frames, parents, cards, [called])[0]) == ["a", "b"]  # nothing says why
    assert list(merge_zones(frames, parents, cards, [called, copied])[0]) == ["a"]
    assert list(merge_zones(frames, parents, cards, [flow("db-1", "api"), copied])[0]) == ["a", "b"]


def test_an_arrow_that_becomes_a_note_keeps_its_claim():
    frames = {z: element(z, "availability-zone") for z in ("a", "b")}
    cards = [element("api-1", element_id="api"), element("api-2", element_id="api")]
    copies = [{**flow("api-1", "api-2", "Replicates"), "status": "proposed"}]
    merged = merge_zones(frames, {"api-1": "a", "api-2": "b"}, cards, copies)
    assert merged[2][0]["notes"] == ["Replicates (planned)"]
    cards[0]["notes"] = ["Calls Bank"]
    merged = merge_zones(frames, {"api-1": "a", "api-2": "b"}, cards, copies)
    assert merged[2][0]["notes"] == ["Calls Bank", "Replicates (planned)"]


def test_arrows_with_different_claims_say_which():
    planned = {**flow("web", "orders"), "status": "proposed"}
    unknown = {**flow("shopper", "web"), "status": "unknown"}
    svg = render_scene_svg(shop(planned, unknown, flow("orders", "bank")))
    drawing = svg.split('id="legend"')[0]
    assert "Planned" in drawing and "Not confirmed" in drawing
    model, view = {"elements": [], "relationships": [], "views": []}, {"type": "container"}
    mermaid = render_mermaid(model, view, scene=shop(planned, unknown))
    assert re.search(r"-->\|.*Planned", mermaid) and re.search(r"-->\|.*Not confirmed", mermaid)
    assert "Planned" not in render_mermaid(model, view, scene=shop(planned, flow("shopper", "web")))
