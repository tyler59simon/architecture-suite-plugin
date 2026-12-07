"""Schema 3.0 deployment views: one scene per environment, drawn from its own lists."""

from copy import deepcopy
import re
import xml.etree.ElementTree as ET

import pytest

from architecture_suite import renderers
from architecture_suite.emit import render_scene_drawio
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
    assert len(boxes) == len(scene.boxes)
    assert len({e.id for e in scene.edges}) == len(scene.edges)

    def items(key):
        return [x for x in deployment[key] if x["environment"] == "production"]

    # Every box sits where its list puts it: frames under their parent node, cards
    # under their node; nothing from DR.
    expected = {n["id"]: n.get("parent_id") for n in items("nodes")}
    expected |= {i["id"]: i["parent_id"] for i in items("infrastructure_nodes")}
    expected |= {i["id"]: i["node_id"] for i in items("instances")}
    assert {i: b.parent_id for i, b in boxes.items()} == expected
    assert {i for i, b in boxes.items() if b.role == "frame"} == {n["id"] for n in items("nodes")}
    assert "production-aws-cloud" in boxes
    assert {e.id for e in scene.edges} == {r["id"] for r in items("relationships")}
    # Two Payments API cards, each showing the element name, in different subnets.
    api = [b for b in scene.boxes if b.element.get("name") == "Payments API"]
    assert sorted(b.parent_id for b in api) == ["app-subnet-a", "app-subnet-b"]
    assert all(b.label.lines[0].text == "Payments API" for b in api)
    alb = boxes["production-public-alb"]
    assert "«load-balancer»" in alb.label.plain()
    service = next(i for i in items("infrastructure_nodes") if i["id"] == alb.id)["cloud"]["service"]
    assert alb.label.icon == service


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
    # The text formats draw it bare instead of inventing a label.
    ids = {b.id: f"n{i}" for i, b in enumerate(scene.boxes)}
    route53, cloudfront = ids["production-route-53"], ids["production-cloudfront"]
    mermaid = render_mermaid(model, {"type": "deployment"}, scene=scene)
    plantuml = render_plantuml(model, {"type": "deployment"}, scene=scene)
    assert f"  {route53} --> {cloudfront}\n" in mermaid
    assert f'Rel({route53}, {cloudfront}, "")' in plantuml
    assert "depends on" not in mermaid + plantuml


def test_a_link_between_nodes_is_drawn_between_their_frames():
    model = production(links=[{"from": "Shopper browser", "to": "eu-west-1"}])
    scene = build_cloud_scene(model, environment="production")
    edge = next(e for e in scene.edges if e.source_id == "shopper-browser")
    assert edge.destination_id == "primary-region" and edge.points
    boxes = {b.id: b for b in scene.boxes}

    def on(point, box):
        x, y = point
        return box.x - 1 <= x <= box.x + box.width + 1 and box.y - 1 <= y <= box.y + box.height + 1

    assert on(edge.points[0], boxes["shopper-browser"])
    assert on(edge.points[-1], boxes["primary-region"])
    # The editable Draw.io connector is glued to both frames.
    cells = {b.id: f"n{i}" for i, b in enumerate(scene.boxes)}
    drawio = ET.fromstring(render_scene_drawio(scene))
    assert any(
        c.get("edge") == "1"
        and c.get("source") == cells["shopper-browser"]
        and c.get("target") == cells["primary-region"]
        for c in drawio.iter("mxCell")
    )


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
