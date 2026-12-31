"""Every flow has a starter, or the diagram says that it is not confirmed."""

from copy import deepcopy

import pytest

from architecture_suite.emit import render_scene_drawio
from architecture_suite.model import project_model, validate_model
from architecture_suite.overview_layout import build_cloud_scene
from architecture_suite.plan import compile_plan, errors, lint_plan
from architecture_suite.renderers import _scene, render_mermaid, render_plantuml
from architecture_suite.review import review_plan
from drawio_cells import drawio_cells, label_text


def container(name):
    return {"name": name, "description": f"Runs the {name} work", "evidence": "doc"}


def flow(source, destination, text="Calls"):
    return {"from": source, "to": destination, "description": text, "evidence": "doc"}


def plan_with(flows, **sections):
    names = dict.fromkeys(x for f in flows for x in (f["from"], f["to"]))
    known = {i["name"] for items in sections.values() if isinstance(items, list) for i in items}
    return {
        "system": {"name": "Shop", "description": "Sells things", "classification": "internal", "scope": "all"},
        **sections,
        "containers": [container(n) for n in names if n not in known],
        "flows": flows,
    }


SHOPPER = {"name": "Shopper", "description": "Buys things", "evidence": "doc"}
NIGHTLY = {"name": "Nightly run", "kind": "schedule", "description": "Starts at 02:00", "evidence": "doc"}


def waiting(plan):
    return [e["name"] for e in compile_plan(plan)[0]["elements"] if e.get("unstarted")]


def test_only_the_first_container_of_an_unstarted_chain_is_marked():
    plan = plan_with([flow("Shopper", "Web"), flow("Batch", "Files"), flow("Files", "Mailer")],
                     people=[SHOPPER])
    assert waiting(plan) == ["Batch"]


def test_a_cycle_without_a_starter_gets_one_marker():
    plan = plan_with([flow("Shopper", "Web"), flow("A", "B"), flow("B", "A"), flow("B", "C")],
                     people=[SHOPPER])
    assert waiting(plan) == ["A"]


def test_a_person_a_trigger_or_an_outside_system_starts_a_flow():
    bank = {"name": "Bank", "description": "Sends files", "evidence": "doc"}
    plan = plan_with([flow("Shopper", "Web"), flow("Nightly run", "Batch"), flow("Bank", "Intake")],
                     people=[SHOPPER], triggers=[NIGHTLY], external_systems=[bank])
    assert waiting(plan) == []


def test_the_marker_is_in_every_format_and_in_the_gaps_but_not_in_the_plan():
    plan = plan_with([flow("Batch", "Files")])
    before = deepcopy(plan)
    model, _ = compile_plan(plan)
    assert plan == before
    assert waiting(plan) == ["Shop", "Batch"]  # the context view shows only the system
    assert not validate_model(model, "container")
    assert "Caller not confirmed: Batch" in model["gaps"]
    assert "Caller not confirmed: Batch" not in project_model(model, "context")["gaps"]
    view = next(v for v in model["views"] if v["type"] == "container")
    text = [b.label.plain() for b in _scene(model, view).boxes]
    assert sum("Caller not confirmed" in t for t in text) == 1
    assert "Caller not confirmed" in render_mermaid(model, view)
    assert "Caller not confirmed" in render_plantuml(model, view)
    questions = [f["question"] for f in review_plan(plan)["findings"] if f["code"] == "no-starter"]
    assert any("Who or what starts 'Batch'" in q for q in questions)


def test_a_trigger_is_drawn_outside_the_system_with_its_kind():
    model, _ = compile_plan(plan_with([flow("Nightly run", "Batch")], triggers=[NIGHTLY]))
    assert not validate_model(model, "container")
    for kind in ("context", "container"):
        scene = _scene(model, next(v for v in model["views"] if v["type"] == kind))
        box = next(b for b in scene.boxes if b.id == "nightly-run")
        assert box.parent_id is None and box.label.icon == "Suite-schedule"
        assert "Schedule" in box.label.plain()
        assert label_text(drawio_cells(render_scene_drawio(scene))["nightly-run"][0]).startswith("Nightly run Schedule")


@pytest.mark.parametrize("technology, said", [("Nightly run", "Schedule"), ("Cron", "Cron")])
def test_a_trigger_says_its_kind_unless_its_technology_says_more(technology, said):
    trigger = {**NIGHTLY, "technology": technology}
    model, _ = compile_plan(plan_with([flow("Nightly run", "Batch")], triggers=[trigger]))
    scene = _scene(model, next(v for v in model["views"] if v["type"] == "container"))
    box = next(b for b in scene.boxes if b.id == "nightly-run")
    assert [line.text for line in box.label.lines] == ["Nightly run", said]


def test_lint_checks_a_triggers_kind_and_direction():
    plan = plan_with([flow("Batch", "Nightly run")], triggers=[{**NIGHTLY, "kind": "cron"}])
    assert {"trigger-kind", "trigger-flow"} <= {f.code for f in errors(lint_plan(plan))}


def deployed(*links):
    plan = plan_with([flow("Shopper", "Web", "Buys")], people=[SHOPPER])
    plan["deployment"] = {
        "provider": "aws",
        "nodes": [{"name": "shop-prod", "type": "account", "children": [
            {"name": "eu-west-1", "type": "region",
             "infrastructure": [{"name": "Edge", "role": "cdn"}]}]}],
        "placements": [{"element": "Web", "node": "eu-west-1"}],
        "links": [{"from": "Edge", "to": "Web", "description": "Forwards"}, *links],
    }
    return plan


def arrows(plan):
    scene = build_cloud_scene(compile_plan(plan)[0])
    name = {b.id: (b.element or {}).get("name") for b in scene.boxes}
    return {(name[e.source_id], name[e.destination_id]) for e in scene.edges}


def test_a_deployment_shows_who_calls_it_and_asks_about_the_entry_point():
    plan = deployed()
    assert arrows(plan) == {("Shopper", "Web"), ("Edge", "Web")}
    (finding,) = [f for f in review_plan(plan)["findings"] if f["code"] == "caller-ingress"]
    assert finding["question"].startswith("Does 'Shopper' reach 'Web' through 'Edge'?")


def test_a_stated_route_replaces_the_direct_arrow():
    plan = deployed({"from": "Shopper", "to": "Edge", "description": "Buys"})
    assert arrows(plan) == {("Shopper", "Edge"), ("Edge", "Web")}
    assert not validate_model(compile_plan(plan)[0], "container")
    assert "caller-ingress" not in {f["code"] for f in review_plan(plan)["findings"]}


@pytest.mark.parametrize("version", ["3.0", "3.1"])
def test_models_of_both_versions_load(version):
    model, _ = compile_plan(plan_with([flow("Shopper", "Web")], people=[SHOPPER]))
    assert model["schema_version"] == "3.1"
    assert not validate_model({**model, "schema_version": version}, "container")
