"""Schema 3.0 deployment views: one scene per environment, drawn from its own lists."""

from copy import deepcopy
import re

import pytest

from architecture_suite import renderers
from architecture_suite.overview_layout import build_cloud_scene
from architecture_suite.plan import compile_plan
from architecture_suite.renderers import diagram_specs, render_mermaid, render_plantuml
from test_plan_deployment import DR, PRODUCTION, paystream


def model_of(plan) -> dict:
    return compile_plan(plan)[0]


def production(**links) -> dict:
    """The worked example, with Production's links replaced when `links` is given."""
    env = deepcopy(PRODUCTION)
    if links:
        env["links"] = links["links"]
    return model_of(paystream({"environments": [env, DR]}))


def deployment_specs(model) -> dict:
    return {
        base: view
        for base, view in diagram_specs(model, ["executive"])
        if view["type"] == "deployment"
    }


def test_each_environment_with_instances_gets_its_own_view():
    staging = {"name": "Staging", "nodes": [{"name": "Staging account", "type": "account"}]}
    model = model_of(paystream({"environments": [PRODUCTION, DR, staging]}))
    specs = deployment_specs(model)
    # Staging has nodes but no instances, so nothing is drawn for it.
    assert {base: view["environment"] for base, view in specs.items()} == {
        "06-deployment-production/deployment-production": "production",
        "06-deployment-dr/deployment-dr": "dr",
    }
    assert {view["id"] for view in specs.values()} == {"deployment-production", "deployment-dr"}


def test_the_shorthand_writes_one_unnamed_deployment_view():
    plan = paystream(
        {
            "provider": "aws",
            "nodes": [{"name": "Account", "type": "account"}],
            "placements": [{"element": "Payments API", "node": "Account"}],
        }
    )
    model = model_of(plan)
    assert list(deployment_specs(model)) == ["06-deployment/deployment"]
    assert build_cloud_scene(model).title == "PayStream — deployment"


def test_the_production_scene_draws_its_own_nodes_infrastructure_and_instances():
    model = production()
    deployment = model["deployment"]
    scene = build_cloud_scene(model, environment="production")
    assert scene.title == "PayStream — Production deployment"
    boxes = {b.id: b for b in scene.boxes}

    def ids(key):
        return {x["id"] for x in deployment[key] if x["environment"] == "production"}

    assert {i for i, b in boxes.items() if b.role == "frame"} == ids("nodes")
    assert "production-aws-cloud" in boxes
    assert {i for i, b in boxes.items() if b.role == "card"} == ids(
        "infrastructure_nodes"
    ) | ids("instances")
    assert {e.id for e in scene.edges} == ids("relationships")
    # Two Payments API cards, each labelled with the element name, in different subnets.
    api = [b for b in scene.boxes if b.element.get("name") == "Payments API"]
    assert sorted(b.parent_id for b in api) == ["app-subnet-a", "app-subnet-b"]
    alb = boxes["production-public-alb"]
    assert alb.parent_id == "payments-vpc"
    assert "«load-balancer»" in alb.label.plain()
    assert not any(i.startswith("dr-") for i in boxes)


def test_the_view_selects_its_environment():
    model = production()
    specs = deployment_specs(model)
    dr = renderers._scene(model, specs["06-deployment-dr/deployment-dr"])
    assert dr.title == "PayStream — DR deployment"
    assert {e.id for e in dr.edges} == {"dr-d1"}
    # Without an environment, the first one is drawn.
    assert build_cloud_scene(model).title == "PayStream — Production deployment"


def test_link_labels_use_only_the_parts_a_link_has():
    model = production(
        links=[
            {"from": "CloudFront", "to": "Edge WAF", "technology": "HTTPS"},
            {"from": "Route 53", "to": "CloudFront"},
        ]
    )
    scene = build_cloud_scene(model, environment="production")
    edges = {(e.source_id, e.destination_id): e for e in scene.edges}
    tech_only = edges[("production-cloudfront", "production-edge-waf")]
    assert tech_only.label.label.plain() == "[HTTPS]"
    assert edges[("production-route-53", "production-cloudfront")].label is None
    assert "depends on" in render_mermaid(model, {"type": "deployment"})


def test_a_link_between_nodes_is_drawn_between_their_frames():
    model = production(links=[{"from": "Shopper browser", "to": "eu-west-1"}])
    scene = build_cloud_scene(model, environment="production")
    edge = next(e for e in scene.edges if e.source_id == "shopper-browser")
    assert edge.destination_id == "primary-region" and edge.points


@pytest.mark.slow
def test_the_worked_example_lays_out_cleanly():
    model = production()
    report = renderers.layout_report(model, ["executive"], "deployment")
    assert report["ok"], report


def test_text_formats_name_schema_3_and_draw_infrastructure_as_nodes():
    model = production()
    view = deployment_specs(model)["06-deployment-production/deployment-production"]
    plantuml = render_plantuml(model, view)
    assert "' Architecture Suite schema 3.0;" in plantuml
    assert re.search(r'(?<!_)Node\(n\d+, "Public ALB", "load-balancer", ""\)', plantuml)
    assert len(re.findall(r"(?<!_)Node\(n\d+, ", plantuml)) == 4
    assert len(re.findall(r"Container(Db)?\(n\d+, ", plantuml)) == 5
    assert "%% Architecture Suite schema 3.0;" in render_mermaid(model, view)
