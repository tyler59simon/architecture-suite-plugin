"""Schema 3.0 deployment views: one scene per environment, drawn from its own lists."""

from copy import deepcopy
from pathlib import Path
import re
import xml.etree.ElementTree as ET

import pytest

from architecture_suite import renderers
from drawio_cells import drawio_cells, label_text
from architecture_suite.emit import render_scene_drawio
from architecture_suite.overview_layout import build_cloud_scene
from architecture_suite.plan import compile_plan
from architecture_suite.renderers import diagram_specs, render_mermaid, render_plantuml
from architecture_suite.style import Look
from test_plan_deployment import DR, PRODUCTION, paystream

ROOT = Path(__file__).resolve().parents[1]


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
    assert build_cloud_scene(model).title == "PayStream · Deployment (AWS)"


def test_the_production_scene_draws_its_own_nodes_infrastructure_and_instances():
    model = production()
    deployment = model["deployment"]
    # Every zone on its own; the standard view draws equal zones once (test_lanes.py).
    scene = build_cloud_scene(model, environment="production", look=Look(expand_zones=True))
    assert scene.title == "PayStream · Production deployment (AWS)"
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
    assert "«" not in alb.label.plain()
    service = next(i for i in items("infrastructure_nodes") if i["id"] == alb.id)["cloud"]["service"]
    assert alb.label.icon == service


def test_the_view_selects_its_environment():
    model = production()
    specs = deployment_specs(model)
    dr = renderers._scene(model, specs["06-deployment-dr/deployment-dr"])
    assert dr.title == "PayStream · DR deployment (AWS)"
    assert {e.id for e in dr.edges} == {"dr-d1"}
    # Without an environment, the first one is drawn.
    assert build_cloud_scene(model).title == "PayStream · Production deployment (AWS)"


def test_link_labels_use_only_the_parts_a_link_has():
    model = production(
        links=[
            {"from": "CloudFront", "to": "Edge WAF", "technology": "HTTPS"},
            {"from": "Route 53", "to": "CloudFront"},
        ]
    )
    scene = build_cloud_scene(model, environment="production", look=Look("full"))
    edges = {(e.source_id, e.destination_id): e for e in scene.edges}
    tech_only = edges[("production-cloudfront", "production-edge-waf")]
    assert tech_only.label.label.plain() == "[HTTPS]"
    assert edges[("production-route-53", "production-cloudfront")].label is None
    # Without --detail full the protocol stays off the arrow.
    plain = build_cloud_scene(model, environment="production")
    assert all(e.label is None for e in plain.edges if e.id == tech_only.id)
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
    drawio = ET.fromstring(render_scene_drawio(scene))
    assert any(
        c.get("edge") == "1"
        and c.get("source") == "shopper-browser"
        and c.get("target") == "primary-region"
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
    assert "' Architecture Suite schema 3.1;" in plantuml
    assert re.search(r'(?<!_)Node\(n\d+, "Public ALB", "load-balancer", "Elastic Load Balancing"\)', plantuml)
    assert len(re.findall(r"(?<!_)Node\(n\d+, ", plantuml)) == 4
    assert len(re.findall(r"Container(Db)?\(n\d+, ", plantuml)) == 3  # equal zones share a frame
    assert "%% Architecture Suite schema 3.1;" in render_mermaid(model, view)


def test_environments_take_the_organizations_own_names():
    # One organization's QA is another's UAT: any name works, and an explicit id names the folder.
    uat = {"name": "UAT", "nodes": [{"name": "UAT account", "type": "account"}],
           "placements": [{"element": "Payments API", "node": "UAT account"}]}
    qa = {"name": "Quality assurance", "id": "qa",
          "nodes": [{"name": "QA account", "type": "account"}],
          "placements": [{"element": "Payments API", "node": "QA account"}]}
    model = model_of(paystream({"environments": [uat, qa]}))
    specs = deployment_specs(model)
    assert list(specs) == ["06-deployment-uat/deployment-uat", "06-deployment-qa/deployment-qa"]
    titles = [renderers._scene(model, view).title for view in specs.values()]
    assert titles == ["PayStream · UAT deployment (AWS)", "PayStream · Quality assurance deployment (AWS)"]


def test_the_title_names_every_cloud_an_environment_runs_on():
    hybrid = {
        "name": "Production",
        "nodes": [
            {"name": "Shopper browser", "type": "device"},
            {"name": "Payments account", "type": "account", "provider": "aws"},
            {"name": "Ledger project", "type": "project", "provider": "gcp"},
        ],
        "placements": [
            {"element": "Checkout Web SDK", "node": "Shopper browser"},
            {"element": "Payments API", "node": "Payments account"},
            {"element": "Payments Database", "node": "Ledger project"},
        ],
    }
    devices = {"name": "Field", "nodes": [{"name": "Shopper browser", "type": "device"}],
               "placements": [{"element": "Checkout Web SDK", "node": "Shopper browser"}]}
    model = model_of(paystream({"environments": [hybrid, devices]}))
    assert build_cloud_scene(model, environment="production").title == (
        "PayStream · Production deployment (AWS, Google Cloud)"
    )
    # Only a device: no cloud to name.
    assert build_cloud_scene(model, environment="field").title == "PayStream · Field deployment"


def test_text_formats_carry_the_view_title():
    model = production()
    view = deployment_specs(model)["06-deployment-production/deployment-production"]
    title = "PayStream · Production deployment (AWS)"
    assert render_mermaid(model, view).startswith(f'---\ntitle: "{title}"\n---\n')
    assert render_plantuml(model, view).splitlines()[2] == f"title {title}"


def test_the_report_lists_each_deployment_view_with_its_clouds():
    from architecture_suite.report import render_architecture_report

    model = production()
    report = render_architecture_report(model)
    section = report.split("## Deployment views\n\n", 1)[1].split("\n\n", 1)[0]
    assert section.splitlines() == [
        "- `06-deployment-production/`: Production (AWS)",
        "- `06-deployment-dr/`: DR (AWS)",
    ]
    # With a layout report, only the views this publication drew are listed.
    verification = {"diagrams": {"06-deployment-dr/deployment-dr": {}}}
    report = render_architecture_report(model, verification=verification)
    assert "- `06-deployment-dr/`: DR (AWS)" in report
    assert "06-deployment-production/" not in report.split("## Layout verification")[0]


def test_a_node_instance_count_is_drawn_on_its_frame():
    env = {
        "name": "Production",
        "nodes": [{"name": "Payments account", "type": "account", "children": [
            # An explicit 1 is the default and adds nothing.
            {"name": "eu-west-1", "type": "region", "instances": 1, "children": [
                {"name": "API hosts", "type": "cluster", "instances": 3},
                {"name": "Workers", "type": "cluster", "instances": "0..N"},
            ]},
        ]}],
        "placements": [{"element": "Payments API", "node": "API hosts"},
                       {"element": "Payments Database", "node": "Workers"}],
    }
    model = model_of(paystream({"environments": [env]}))
    view = deployment_specs(model)["06-deployment-production/deployment-production"]
    scene = renderers._scene(model, view)
    frames = {b.element["name"]: b.label.plain() for b in scene.boxes if b.role == "frame"}
    assert frames["API hosts"] == "API hosts\n3 instances"
    assert frames["Workers"] == "Workers\n0..N instances"
    assert frames["eu-west-1"] == "eu-west-1"
    # Mermaid draws subgraph titles without wrapping, so the count needs a real line break.
    assert re.search(r'subgraph n\d+\["API hosts<br/>3 instances"\]', render_mermaid(model, view))
    assert re.search(
        r'Deployment_Node\(n\d+, "API hosts", "cluster", "3 instances"\)', render_plantuml(model, view)
    )
    assert re.search(r'Deployment_Node\(n\d+, "eu-west-1", "region"\)', render_plantuml(model, view))
    # SVG draws the count as its own text line below the name.
    texts = {t.text: float(t.get("y")) for t in ET.fromstring(renderers.render_svg(model, view)).iter()
             if t.tag.endswith("text") and t.text in ("API hosts", "3 instances")}
    assert texts["3 instances"] > texts["API hosts"]


@pytest.mark.browser
def test_mermaid_draws_a_frame_count_on_its_own_line():
    env = {
        "name": "Production",
        "nodes": [{"name": "API hosts", "type": "account", "instances": 3}],
        "placements": [{"element": "Payments API", "node": "API hosts"}],
    }
    model = model_of(paystream({"environments": [env]}))
    view = deployment_specs(model)["06-deployment-production/deployment-production"]
    source = render_mermaid(model, view)
    with renderers.browser_page() as page:
        page.set_content("<html><body></body></html>")
        page.add_script_tag(path=str(ROOT / "node_modules/mermaid/dist/mermaid.min.js"))
        page.evaluate(
            "mermaid.initialize({startOnLoad:false,securityLevel:'strict',fontFamily:'Arial'})"
        )
        page.evaluate("async (s)=>{document.body.innerHTML=(await mermaid.render('m',s)).svg}", source)
        title = page.evaluate(
            """()=>[...document.querySelectorAll('.cluster-label foreignObject')]
                 .find(e=>e.textContent.includes('API hosts'))"""
            """ ?.querySelector('p').innerHTML"""
        )
    assert re.fullmatch(r"API hosts<br\s*/?>3 instances", title)


def test_an_on_premises_site_is_named_in_the_title():
    hybrid = {
        "name": "Production",
        "nodes": [
            {"name": "Payments account", "type": "account", "provider": "aws"},
            {"name": "Branch", "type": "off-cloud", "children": [
                {"name": "Teller PC", "type": "device"}]},
        ],
        "placements": [
            {"element": "Payments API", "node": "Payments account"},
            {"element": "Checkout Web SDK", "node": "Teller PC"},
        ],
    }
    site = {"name": "Branch only", "nodes": [{"name": "Branch", "type": "off-cloud"}],
            "placements": [{"element": "Payments API", "node": "Branch"}]}
    model = model_of(paystream({"environments": [hybrid, site]}))
    assert build_cloud_scene(model, environment="production").title == (
        "PayStream · Production deployment (AWS, on-premises)"
    )
    assert build_cloud_scene(model, environment="branch-only").title == (
        "PayStream · Branch only deployment (on-premises)"
    )


def test_every_format_names_the_service_under_its_icon():
    model = production()
    view = deployment_specs(model)["06-deployment-production/deployment-production"]
    scene = build_cloud_scene(model, environment="production")
    cards = {b.element["name"]: b for b in scene.boxes if b.role != "frame" and b.element}
    assert [ln.text for ln in cards["Public ALB"].label.lines[:2]] == [
        "Public ALB", "Elastic Load Balancing"
    ]
    cells = drawio_cells(render_scene_drawio(scene))
    data, _ = cells[cards["Public ALB"].id]
    assert data["c4Service"] == "Elastic Load Balancing"
    assert label_text(data) == " ".join(ln.text for ln in cards["Public ALB"].label.lines)
    assert "Public ALB#10;Elastic Load Balancing" in render_mermaid(model, view)
    # A box without a provider service gets no caption attribute.
    plain = next(b for b in cards.values() if not b.element.get("cloud"))
    assert "c4Service" not in cells[plain.id][0]


def banner_and_marks(change=lambda deployment: None):
    from architecture_suite.style import claim_cue

    from test_plan_deployment import two_services

    plan = two_services()
    change(plan["deployment"])
    scene = build_cloud_scene(model_of(plan))
    return scene.banner, {b.element["name"] for b in scene.boxes if b.element and claim_cue(b.element)}


def test_one_line_says_that_no_placement_is_confirmed():
    assert banner_and_marks() == ("Draft: no source confirms where these parts run", set())
    banner, marks = banner_and_marks(lambda d: d.update(status="proposed"))
    assert banner == "Planned: where these parts run is a proposal" and not marks


def test_the_line_also_covers_parts_placed_straight_on_the_cloud():
    def only_the_cloud(deployment):
        deployment["nodes"] = [{"name": "AWS Cloud", "type": "cloud", "provider": "aws"}]
        for placement in deployment["placements"]:
            placement["node"] = "AWS Cloud"

    assert banner_and_marks(only_the_cloud) == (
        "Draft: no source confirms where these parts run", set()
    )


def test_only_the_unconfirmed_part_of_a_deployment_is_marked():
    def cite_the_account(deployment):
        deployment["nodes"][0]["evidence"] = "console listing"

    banner, marks = banner_and_marks(cite_the_account)
    assert banner == "" and marks == {"eu-west-1", "Internal ALB", "Orders", "Stock"}
    assert banner_and_marks(lambda d: d.update(evidence="main.tf")) == ("", set())


def test_the_report_lists_where_each_part_runs_with_its_source():
    from architecture_suite.report import render_architecture_report

    report = render_architecture_report(production())
    assert "| DR | Payments API | AWS Cloud > PayStream DR account > eu-central-1 > dr-vpc > dr-app-subnet |  | main.tf |" in report


def test_an_unconfirmed_part_in_a_confirmed_place_is_not_a_placement_draft():
    from test_plan_deployment import two_services

    plan = two_services(evidence="main.tf", nodes=[{"name": "AWS Cloud", "type": "cloud", "provider": "aws"}])
    for container, placement in zip(plan["containers"], plan["deployment"]["placements"]):
        container["status"], placement["node"] = "unknown", "AWS Cloud"
    scene = build_cloud_scene(model_of(plan))
    assert scene.banner == ""
    assert {b.element.get("status") for b in scene.boxes if b.element and "element_id" in b.element} == {"unknown"}


def test_a_part_that_a_deployment_link_reaches_has_a_caller():
    from test_plan_deployment import two_services

    def waiting(links):
        plan = two_services(links)
        plan["people"] = [{"name": "Buyer", "description": "Buys things", "evidence": "brief"}]
        scene = build_cloud_scene(model_of(plan))
        return {b.element["name"] for b in scene.boxes if b.element and b.element.get("unstarted")}

    assert waiting([]) == {"Orders"}
    assert waiting([{"from": "Internal ALB", "to": "Orders"}]) == {"Orders"}  # nobody calls the ALB
    assert waiting([{"from": "Buyer", "to": "Internal ALB"}, {"from": "Internal ALB", "to": "Orders"}]) == set()


def test_the_report_does_not_deny_a_cloud_that_is_not_stated():
    from architecture_suite.report import render_architecture_report

    from test_plan_deployment import two_services

    plan = two_services(nodes=[{"name": "Main", "type": "vpc"}])
    del plan["deployment"]["provider"]
    for placement in plan["deployment"]["placements"]:
        placement["node"] = "Main"
    text = render_architecture_report(model_of(plan))
    assert "(cloud not stated)" in text and "no cloud" not in text


def with_vendors(links=(), **flow):
    """Orders calls two outside systems; the second call takes the fields of `flow`."""
    from test_plan_deployment import two_services

    plan = two_services(links, evidence="main.tf")
    plan["external_systems"] = [
        {"name": n, "description": "Outside", "evidence": "brief"} for n in ("Card Network", "Mail Service")
    ]
    call = {"from": "Orders", "description": "Uses", "evidence": "brief"}
    plan["flows"] += [{**call, "to": "Card Network"}, {**call, "to": "Mail Service", **flow}]
    return model_of(plan)


def calls_on_cards(model) -> dict:
    boxes = build_cloud_scene(model).boxes
    return {b.id: b.element["notes"] for b in boxes if b.role == "card" and b.element.get("notes")}


def test_a_card_names_the_external_systems_that_its_part_calls():
    model = with_vendors()
    assert calls_on_cards(model) == {"default-orders-1": ["Calls Card Network, Mail Service"]}
    scene = build_cloud_scene(model)
    assert not any(b.element and b.element.get("external") for b in scene.boxes)  # no card, no arrow
    view = next(iter(deployment_specs(model).values()))
    said = "Calls Card Network, Mail Service"
    data, _ = drawio_cells(render_scene_drawio(scene))["default-orders-1"]
    assert said in label_text(data)
    assert said in render_mermaid(model, view) and said in render_plantuml(model, view)


def test_the_calls_line_says_which_calls_are_not_observed():
    assert calls_on_cards(with_vendors(status="proposed")) == {
        "default-orders-1": ["Calls Card Network", "Calls Mail Service (planned)"]
    }


@pytest.mark.parametrize("links", [
    [{"from": "Orders", "to": "Card Network"}],
    [{"from": "Orders", "to": "Internal ALB"}, {"from": "Internal ALB", "to": "Card Network"}],
])
def test_a_call_that_the_links_draw_is_not_also_on_the_card(links):
    model = with_vendors(links)
    assert calls_on_cards(model) == {"default-orders-1": ["Calls Mail Service"]}
    assert "Card Network" in {b.element["name"] for b in build_cloud_scene(model).boxes if b.element}


def test_an_external_system_that_is_placed_is_drawn_and_not_named_on_the_card():
    from test_plan_deployment import two_services

    plan = two_services(evidence="main.tf")
    plan["external_systems"] = [{"name": "Mail Service", "description": "Outside", "evidence": "brief"}]
    plan["flows"].append({"from": "Orders", "to": "Mail Service", "description": "Uses", "evidence": "brief"})
    placements = plan["deployment"]["placements"]
    placements.append({"element": "Mail Service", "node": "eu-west-1", "groups": ["near"]})
    placements[0]["groups"] = ["near"]
    placements.append({"element": "Orders", "node": "Account", "groups": ["far"]})
    model = model_of(plan)
    ends = {(e.source_id, e.destination_id) for e in build_cloud_scene(model).edges}
    assert ("default-orders-1", "default-mail-service-1") in ends
    # The copy in the other deployment group has no arrow, so its card says it.
    assert calls_on_cards(model) == {"default-orders-2": ["Calls Mail Service"]}


def test_a_system_with_an_observed_and_a_planned_call_is_named_once_as_called():
    model = with_vendors()
    link = next(r for r in model["relationships"] if r["destination_id"] == "card-network" and r["source_id"] == "orders")
    link |= {"status": "proposed", "flows": [
        {"id": "f1", "description": "Charges", "status": "observed"},
        {"id": "f2", "description": "Refunds", "status": "proposed"},
    ]}
    assert calls_on_cards(model) == {"default-orders-1": ["Calls Card Network, Mail Service"]}


def test_a_placed_system_names_the_external_systems_that_it_calls():
    from test_plan_deployment import two_services

    plan = two_services(evidence="main.tf", placements=[{"element": "Shop", "node": "eu-west-1"}])
    plan["external_systems"] = [{"name": "Mail Service", "description": "Outside", "evidence": "brief"}]
    plan |= {"containers": [], "flows": [
        {"from": "Shop", "to": "Mail Service", "description": "Sends mail", "evidence": "brief"}]}
    assert calls_on_cards(model_of(plan)) == {"default-shop-1": ["Calls Mail Service"]}
