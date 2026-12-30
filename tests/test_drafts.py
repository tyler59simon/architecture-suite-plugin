"""What nobody stated is drawn as not stated: the cloud, the claim and the names."""

import pytest

from architecture_suite.infrastructure import display_names
from architecture_suite.model import validate_model
from architecture_suite.overview_layout import build_cloud_scene
from architecture_suite.plan import compile_plan, lint_plan
from architecture_suite.renderers import _scene, render_mermaid, render_plantuml
from architecture_suite.review import review_plan
from architecture_suite.scene import scene_collisions
from architecture_suite.style import DRAFT_BANNERS


def plan_with(*containers, flows=(), **sections):
    return {
        "system": {"name": "Shop", "description": "Sells things", "classification": "internal", "scope": "all"},
        "containers": [{"description": "Does its work", **c} for c in containers],
        "flows": list(flows),
        **sections,
    }


def containers_scene(plan):
    model, _ = compile_plan(plan)
    view = next(v for v in model["views"] if v["type"] == "container")
    return model, view, _scene(model, view)


def deployed(*nodes, **deployment):
    place = [{"element": "Web", "node": "host"}]
    return plan_with({"name": "Web", "evidence": "doc"},
                     deployment={"nodes": list(nodes), "placements": place, **deployment})


def test_a_deployment_without_a_provider_is_not_drawn_in_aws():
    plan = deployed({"name": "Europe", "type": "region", "children": [{"name": "host", "type": "subnet"}]})
    model, _ = compile_plan(plan)
    assert not validate_model(model, "container")
    scene = build_cloud_scene(model)
    (cloud,) = [b for b in scene.boxes if b.element["type"] == "cloud"]
    assert cloud.element["name"] == "Cloud (provider not stated)"
    assert cloud.label.icon == "Suite-cloud" and scene.title == "Shop · Deployment"
    assert "provider-not-stated" in {f.code for f in lint_plan(plan)}
    (question,) = [f["question"] for f in review_plan(plan)["findings"] if f["code"] == "provider-not-stated"]
    assert question.startswith("Which cloud runs this")


@pytest.mark.parametrize("kind, provider", [("account", "aws"), ("project", "gcp"), ("subscription", "azure")])
def test_a_boundary_of_one_cloud_states_the_cloud(kind, provider):
    model, _ = compile_plan(deployed({"name": "host", "type": kind}))
    (cloud,) = [n for n in model["deployment"]["nodes"] if n["type"] == "cloud"]
    assert cloud["provider"] == provider


def test_an_element_without_evidence_or_status_is_not_confirmed():
    plan = plan_with({"name": "Web", "evidence": "doc"}, {"name": "Jobs"},
                     flows=[{"from": "Web", "to": "Jobs", "description": "Queues work"}])
    _, _, scene = containers_scene(plan)
    text = {b.element["name"]: b.label.plain() for b in scene.boxes}
    assert "Not confirmed" in text["Jobs"] and "Not confirmed" not in text["Web"]
    assert scene.edges[0].status == "unknown" and not scene.banner


@pytest.mark.parametrize("status, cue", [("inferred", "Not confirmed"), ("proposed", "Planned")])
def test_one_banner_replaces_the_same_cue_on_every_card(status, cue):
    plan = plan_with({"name": "Web", "status": status}, {"name": "Jobs", "status": status})
    model, view, scene = containers_scene(plan)
    assert scene.banner == DRAFT_BANNERS[cue]
    assert not any(cue in b.label.plain() for b in scene.boxes)
    assert scene.banner in render_mermaid(model, view) and scene.banner in render_plantuml(model, view)
    assert not scene_collisions(scene)


def test_unconnected_containers_form_a_grid():
    _, _, scene = containers_scene(plan_with(*({"name": f"Part {n}", "evidence": "doc"} for n in range(12))))
    cards = [b for b in scene.boxes if b.role == "card"]
    assert len({round(b.x) for b in cards}) > 1 and len({round(b.y) for b in cards}) > 1
    assert not scene.edges and scene.width > scene.height / 2


def test_import_names_add_the_type_only_when_they_must():
    def resource(name, kind):
        return {"id": f"input-0-{kind}-{name}".replace("_", "-"), "name": name, "type": kind}

    names = display_names([
        resource("worker", "aws_ecs_service"), resource("web", "aws_lb"), resource("web", "aws_autoscaling_group"),
        resource("main", "aws_vpc"),
    ])
    assert list(names.values()) == ["worker", "web (load balancer)", "web (Amazon EC2 Auto Scaling)", "main (vpc)"]
