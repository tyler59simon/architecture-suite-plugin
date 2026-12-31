"""Plans compile to the schema 3.0 deployment: environments, instances and links.

The main fixture is the worked example in the M-SCHEMA design: PayStream in a
Production environment across two availability zones, and a smaller DR environment.
"""

from copy import deepcopy
from pathlib import Path

import pytest

from architecture_suite.model import slugify, validate_model
from architecture_suite.plan import PlanError, compile_plan, errors, lint_plan, parse_plan_document

ROOT = Path(__file__).resolve().parents[1]


def subnet(ident):
    return {"id": ident, "name": ident, "type": "subnet"}


def zone(ident, name, suffix):
    return {
        "id": ident,
        "name": name,
        "type": "availability-zone",
        "children": [subnet(f"app-subnet-{suffix}"), subnet(f"data-subnet-{suffix}")],
    }


PRODUCTION = {
    "name": "Production",
    "evidence": "main.tf",
    "id": "production",
    "nodes": [
        {
            "id": "paystream-prod",
            "name": "PayStream production account",
            "type": "account",
            "provider": "aws",
            "infrastructure": [
                {"name": "Route 53", "role": "dns", "aws_service": "Amazon Route 53"},
                {"name": "CloudFront", "role": "cdn", "aws_service": "Amazon CloudFront"},
            ],
            "children": [
                {
                    "id": "primary-region",
                    "name": "eu-west-1",
                    "type": "region",
                    "infrastructure": [{"name": "Edge WAF", "role": "waf"}],
                    "children": [
                        {
                            "id": "payments-vpc",
                            "name": "payments-vpc",
                            "type": "vpc",
                            "infrastructure": [
                                {
                                    "name": "Public ALB",
                                    "role": "load-balancer",
                                    "aws_service": "Elastic Load Balancing",
                                }
                            ],
                            "children": [zone("az-a", "eu-west-1a", "a"), zone("az-b", "eu-west-1b", "b")],
                        }
                    ],
                }
            ],
        },
        {
            "id": "shopper-browser",
            "name": "Shopper browser",
            "type": "device",
            "children": [
                {"id": "browser-runtime", "name": "Web browser", "type": "execution-environment"}
            ],
        },
    ],
    "placements": [
        {"element": "Checkout Web SDK", "node": "browser-runtime"},
        {"element": "Payments API", "node": "app-subnet-a", "groups": ["az-a"]},
        {"element": "Payments API", "node": "app-subnet-b", "groups": ["az-b"]},
        {"element": "Payments Database", "node": "data-subnet-a", "groups": ["az-a"]},
        {"element": "Payments Database", "node": "data-subnet-b", "groups": ["az-b"]},
    ],
    "links": [
        {"from": "Route 53", "to": "CloudFront", "description": "Resolves pay.paystream.example", "technology": "DNS"},
        {"from": "CloudFront", "to": "Edge WAF", "technology": "HTTPS"},
        {"from": "Edge WAF", "to": "Public ALB", "technology": "HTTPS"},
        {"from": "Public ALB", "to": "Payments API", "description": "Forwards requests", "technology": "HTTPS"},
    ],
}
DR = {
    "evidence": "main.tf",
    "name": "DR",
    "id": "dr",
    "nodes": [
        {
            "id": "paystream-dr",
            "name": "PayStream DR account",
            "type": "account",
            "provider": "aws",
            "children": [
                {
                    "id": "dr-region",
                    "name": "eu-central-1",
                    "type": "region",
                    "children": [
                        {
                            "id": "dr-vpc",
                            "name": "dr-vpc",
                            "type": "vpc",
                            "children": [subnet("dr-app-subnet"), subnet("dr-data-subnet")],
                        }
                    ],
                }
            ],
        }
    ],
    "placements": [
        {"element": "Payments API", "node": "dr-app-subnet"},
        {"element": "Payments Database", "node": "dr-data-subnet"},
    ],
}


def container(name, description):
    return {"name": name, "description": description, "evidence": "brief.md"}


def paystream(deployment=None) -> dict:
    return {
        "system": {
            "name": "PayStream",
            "description": "Card payments",
            "classification": "internal",
            "scope": "Payments",
        },
        "containers": [
            container("Checkout Web SDK", "Collects card details"),
            container("Payments API", "Takes payments"),
            container("Payments Database", "Stores payments"),
        ],
        "flows": [
            {"from": "Checkout Web SDK", "to": "Payments API", "description": "Confirms payments", "evidence": "brief.md"},
            {"from": "Payments API", "to": "Payments Database", "description": "Reads and writes", "technology": "SQL/TLS", "evidence": "brief.md"},
        ],
        "deployment": deepcopy(deployment or {"environments": [PRODUCTION, DR]}),
    }


def compiled(plan, profile="container") -> dict:
    model, _ = compile_plan(plan)
    assert validate_model(model, profile) == []
    return model["deployment"]


def pairs(deployment, env, linked=None):
    return {
        (r["source_id"], r["destination_id"])
        for r in deployment["relationships"]
        if r["environment"] == env and (linked is None or bool(r.get("linked_relationship_id")) == linked)
    }


def lint_codes(plan) -> set[str]:
    return {f.code for f in errors(lint_plan(plan))}


def test_worked_example_environments_roots_and_instances():
    deployment = compiled(paystream())
    assert [(e["id"], e["deployment_groups"]) for e in deployment["environments"]] == [
        ("production", ["az-a", "az-b"]),
        ("dr", []),
    ]
    clouds = {n["id"]: n["provider"] for n in deployment["nodes"] if n["type"] == "cloud"}
    assert clouds == {"production-aws-cloud": "aws", "dr-aws-cloud": "aws"}
    assert {i["id"] for i in deployment["instances"]} == {
        "production-checkout-web-sdk-1",
        "production-payments-api-1",
        "production-payments-api-2",
        "production-payments-database-1",
        "production-payments-database-2",
        "dr-payments-api-1",
        "dr-payments-database-1",
    }
    alb = next(i for i in deployment["infrastructure_nodes"] if i["name"] == "Public ALB")
    assert alb["id"] == "production-public-alb"
    assert alb["parent_id"] == "payments-vpc"
    assert alb["cloud"] == {"provider": "aws", "service": "Elastic-Load-Balancing"}


def test_implied_links_follow_deployment_groups():
    deployment = compiled(paystream())
    # Same zone only, and no SDK-to-API link: the SDK is ungrouped, the API instances are not.
    assert pairs(deployment, "production", linked=True) == {
        ("production-payments-api-1", "production-payments-database-1"),
        ("production-payments-api-2", "production-payments-database-2"),
    }
    assert pairs(deployment, "dr", linked=True) == {("dr-payments-api-1", "dr-payments-database-1")}
    implied = next(r for r in deployment["relationships"] if r.get("linked_relationship_id"))
    assert implied["description"] == "Reads and writes"
    assert implied["technology"] == "SQL/TLS"


def test_declared_links_expand_an_element_to_its_instances():
    deployment = compiled(paystream())
    assert pairs(deployment, "production", linked=False) == {
        ("production-route-53", "production-cloudfront"),
        ("production-cloudfront", "production-edge-waf"),
        ("production-edge-waf", "production-public-alb"),
        ("production-public-alb", "production-payments-api-1"),
        ("production-public-alb", "production-payments-api-2"),
    }
    ids = [r["id"] for r in deployment["relationships"] if r["environment"] == "production"]
    assert sorted(ids) == sorted(f"production-d{n}" for n in range(1, 8))


def test_shorthand_compiles_to_the_default_environment_with_todays_ids():
    # The ride-dispatch example keeps the shorthand; PayStream uses environments.
    path = ROOT / "examples/ride-dispatch/plans/architecture-plan.md"
    plan = parse_plan_document(path.read_text(encoding="utf-8"))
    assert "environments" not in plan["deployment"]
    deployment = compiled(plan, "full")
    assert [e["id"] for e in deployment["environments"]] == ["default"]
    expected = {"gcp-cloud"}

    def walk(nodes):
        for n in nodes:
            expected.add(n.get("id") or slugify(n["name"]))
            walk(n.get("children", []))

    walk(plan["deployment"]["nodes"])
    assert {n["id"] for n in deployment["nodes"]} == expected
    assert all(i["id"].startswith("default-") for i in deployment["instances"])
    assert pairs(deployment, "default", linked=True)


def test_each_top_level_node_can_name_its_provider():
    deployment = compiled(
        paystream(
            {
                "nodes": [
                    {"name": "Payments account", "type": "account", "provider": "aws", "children": [
                        {"name": "us-east-1", "type": "region"}]},
                    {"name": "Ledger project", "type": "project", "provider": "gcp", "children": [
                        {"name": "europe-west1", "type": "region"}]},
                ],
                "placements": [
                    {"element": "Payments API", "node": "us-east-1"},
                    {"element": "Payments Database", "node": "europe-west1"},
                ],
            }
        )
    )
    roots = {n["id"]: n["provider"] for n in deployment["nodes"] if n["type"] == "cloud"}
    assert roots == {"aws-cloud": "aws", "gcp-cloud": "gcp"}
    parents = {n["id"]: n.get("parent_id") for n in deployment["nodes"]}
    assert parents["payments-account"] == "aws-cloud"
    assert parents["ledger-project"] == "gcp-cloud"


def test_an_element_can_be_placed_on_several_nodes():
    shorthand = deepcopy(PRODUCTION)
    for key in ("name", "id"):
        shorthand.pop(key)
    deployment = compiled(paystream(shorthand))
    api = [i for i in deployment["instances"] if i["element_id"] == "payments-api"]
    assert [(i["id"], i["node_id"]) for i in api] == [
        ("default-payments-api-1", "app-subnet-a"),
        ("default-payments-api-2", "app-subnet-b"),
    ]


def test_environments_cannot_mix_with_top_level_nodes():
    plan = paystream()
    plan["deployment"]["placements"] = []
    assert "deployment-shape" in lint_codes(plan)


@pytest.mark.parametrize(
    "change",
    [
        lambda d: d.update(region="eu"),
        lambda d: d["environments"][0].update(stage="prod"),
        lambda d: d["environments"][0]["nodes"][0].update(instance=3),
        lambda d: d["environments"][0]["nodes"][0]["infrastructure"][0].update(zone="a"),
        lambda d: d["environments"][0]["placements"][0].update(count=2),
        lambda d: d["environments"][0]["links"][0].update(label="x"),
    ],
    ids=["deployment", "environment", "node", "infrastructure", "placement", "link"],
)
def test_unknown_deployment_keys_are_errors(change):
    plan = paystream()
    change(plan["deployment"])
    assert "unknown-field" in lint_codes(plan)


def test_unknown_link_endpoint_suggests_a_name():
    plan = paystream()
    plan["deployment"]["environments"][0]["links"][0]["to"] = "Cloudfront"
    (finding,) = [f for f in lint_plan(plan) if f.code == "deployment-link"]
    assert "did you mean 'CloudFront'?" in finding.message


def test_link_to_an_element_with_no_instance_in_the_environment():
    plan = paystream()
    plan["deployment"]["environments"][1]["links"] = [{"from": "Payments API", "to": "Checkout Web SDK"}]
    (finding,) = [f for f in lint_plan(plan) if f.code == "deployment-link"]
    assert "has no instance in DR" in finding.message


def test_environment_provider_must_be_known():
    plan = paystream()
    plan["deployment"]["environments"][1]["provider"] = "oracle"
    assert "unknown-provider" in lint_codes(plan)


def test_model_shape_errors_in_the_deployment_reach_lint():
    plan = paystream()
    plan["deployment"]["environments"][1]["nodes"][0].pop("type")
    assert "model-schema" in lint_codes(plan)


def test_bad_instance_count_is_a_finding():
    plan = paystream()
    plan["deployment"]["environments"][1]["nodes"][0]["instances"] = "x"
    assert "deployment-instances" in lint_codes(plan)


def test_service_from_another_cloud_is_an_advisory():
    plan = paystream()
    plan["containers"][1]["gcp_service"] = "Cloud Run"
    advisories = [f for f in lint_plan(plan) if f.code == "provider-service"]
    assert [f.where for f in advisories] == ["payments-api"]
    assert "AWS" in advisories[0].message


def test_relationship_ids_follow_sorted_endpoints_and_keep_their_source():
    plan = paystream()
    plan["flows"][1]["status"] = "observed"
    model, _ = compile_plan(plan)
    deployment = model["deployment"]
    ids = {
        (r["source_id"], r["destination_id"]): r["id"]
        for r in deployment["relationships"]
        if r["environment"] == "production"
    }
    assert ids == {
        ("production-cloudfront", "production-edge-waf"): "production-d1",
        ("production-edge-waf", "production-public-alb"): "production-d2",
        ("production-payments-api-1", "production-payments-database-1"): "production-d3",
        ("production-payments-api-2", "production-payments-database-2"): "production-d4",
        ("production-public-alb", "production-payments-api-1"): "production-d5",
        ("production-public-alb", "production-payments-api-2"): "production-d6",
        ("production-route-53", "production-cloudfront"): "production-d7",
    }
    source = next(
        r["id"]
        for r in model["relationships"]
        if (r["source_id"], r["destination_id"]) == ("payments-api", "payments-database")
    )
    implied = next(r for r in deployment["relationships"] if r["id"] == "production-d3")
    assert implied["linked_relationship_id"] == source
    assert implied["status"] == "observed"


def test_environment_provider_overrides_the_deployment_default():
    plan = paystream(
        {
            "provider": "aws",
            "environments": [
                {
                    "name": "Analytics",
                    "provider": "gcp",
                    "nodes": [
                        {"name": "Ledger project", "type": "project"},
                        {"name": "Billing account", "type": "account", "provider": "aws"},
                    ],
                    "placements": [
                        {"element": "Payments API", "node": "Billing account"},
                        {"element": "Payments Database", "node": "Ledger project"},
                    ],
                }
            ],
        }
    )
    deployment = compiled(plan)
    parents = {n["id"]: n.get("parent_id") for n in deployment["nodes"]}
    assert parents["analytics-ledger-project"] == "analytics-gcp-cloud"
    assert parents["analytics-billing-account"] == "analytics-aws-cloud"


def test_a_container_can_be_placed_on_the_cloud_root_as_in_1x():
    deployment = compiled(
        paystream(
            {
                "provider": "aws",
                "nodes": [{"name": "Payments account", "type": "account"}],
                "placements": [
                    {"element": "Payments API", "node": "AWS Cloud"},
                    {"element": "Payments Database", "node": "aws-cloud"},
                ],
            }
        )
    )
    assert {i["node_id"] for i in deployment["instances"]} == {"aws-cloud"}


@pytest.mark.parametrize("value", ["az-a", ["az-a", 3], [""]])
def test_groups_must_be_a_list_of_names(value):
    plan = paystream()
    plan["deployment"]["environments"][0]["placements"][1]["groups"] = value
    assert "deployment-shape" in lint_codes(plan)


def test_infrastructure_service_must_be_a_name():
    plan = paystream()
    entry = plan["deployment"]["environments"][0]["nodes"][0]["infrastructure"][0]
    entry["aws_service"] = False
    assert "unknown-aws-service" in lint_codes(plan)


@pytest.mark.parametrize(
    "placement, valid",
    [
        ({}, False),
        ({"element": "API"}, False),
        ({"node": "subnet"}, False),
        ({"element": "API", "node": "subnet"}, True),
        ({"container": "API", "node_id": "subnet"}, True),
        ({"element_id": "api", "node": "subnet", "groups": ["az-a"]}, True),
    ],
)
def test_plan_schema_placements_need_an_element_and_a_node(placement, valid):
    import json

    from jsonschema import Draft202012Validator

    schema = json.loads(
        (ROOT / "skills/architecture-suite-runtime/scripts/architecture_suite/assets/architecture-plan.schema.json")
        .read_text(encoding="utf-8")
    )
    validator = Draft202012Validator(schema)
    plan = paystream()
    for deployment in (
        {"nodes": [], "placements": [placement]},
        {"environments": [{"name": "Prod", "placements": [placement]}]},
    ):
        plan["deployment"] = deployment
        assert validator.is_valid(plan) == valid


@pytest.mark.parametrize(
    "nodes, ok",
    [
        # A terminal in a store, and a data hall in a site: allowed.
        ([{"name": "Store", "type": "off-cloud", "children": [
            {"name": "POS terminal", "type": "device"},
            {"name": "Back room", "type": "off-cloud"}]}], True),
        # A device or site inside a cloud boundary, or a site inside a device: refused.
        ([{"name": "Account", "type": "account", "children": [
            {"name": "eu-west-1", "type": "region", "children": [
                {"name": "Kiosk", "type": "device"}]}]}], False),
        ([{"name": "Account", "type": "account", "children": [
            {"name": "Branch", "type": "off-cloud"}]}], False),
        ([{"name": "Phone", "type": "device", "children": [
            {"name": "Branch", "type": "off-cloud"}]}], False),
    ],
)
def test_devices_and_sites_are_roots_or_sit_in_an_off_cloud_node(nodes, ok):
    plan = paystream({"provider": "aws", "nodes": nodes, "placements": [
        {"element": "Payments API", "node": nodes[0]["name"]}]})
    assert ("deployment-hierarchy" not in lint_codes(plan)) is ok
    if ok:
        compiled(plan)
    else:
        with pytest.raises(PlanError, match="Devices and off-cloud nodes are roots"):
            compile_plan(plan)


@pytest.mark.parametrize("provider", ["aws", "gcp"])
@pytest.mark.parametrize("parent, ok", [("cluster", True), ("subnet", True), ("vpc", False)])
def test_execution_environments_sit_in_clusters_and_subnets(provider, parent, ok):
    root = {"aws": ("account", "region"), "gcp": ("project", "region")}[provider]
    chain = {"cluster": ["vpc", "subnet", "cluster"], "subnet": ["vpc", "subnet"],
             "vpc": ["vpc"]}[parent]
    leaf = {"name": "Pods", "type": "execution-environment", "instances": 3}
    for depth, kind in reversed(list(enumerate([*root, *chain]))):
        leaf = {"name": f"{kind}-{depth}", "type": kind, "children": [leaf]}
    plan = paystream({"provider": provider, "nodes": [leaf], "placements": [
        {"element": "Payments API", "node": "Pods"}]})
    assert ("deployment-hierarchy" not in lint_codes(plan)) is ok


def two_services(links=(), **deployment):
    """Orders calls Stock; both run in one region beside an internal load balancer."""
    return {
        "system": {"name": "Shop", "description": "Sells things to people",
                   "classification": "Internal", "scope": "Shop"},
        "containers": [container("Orders", "Takes orders"), container("Stock", "Counts stock")],
        "flows": [{"from": "Orders", "to": "Stock", "description": "Reserves", "evidence": "api.md"}],
        "deployment": {
            "provider": "aws",
            "nodes": [{"name": "Account", "type": "account", "children": [
                {"name": "eu-west-1", "type": "region",
                 "infrastructure": [{"name": "Internal ALB", "role": "load-balancer"}]}]}],
            "placements": [{"element": "Orders", "node": "eu-west-1"},
                           {"element": "Stock", "node": "eu-west-1"}],
            "links": list(links),
            **deployment,
        },
    }


THROUGH_ALB = ({"from": "Orders", "to": "Internal ALB"}, {"from": "Internal ALB", "to": "Stock"})


def test_an_internal_route_replaces_the_direct_arrow():
    ends = {(r["source_id"], r["destination_id"])
            for r in compiled(two_services(THROUGH_ALB))["relationships"]}
    assert ends == {("default-orders-1", "internal-alb"), ("internal-alb", "default-stock-1")}
    direct = compiled(two_services())["relationships"]
    assert [(r["source_id"], r["destination_id"]) for r in direct] == [
        ("default-orders-1", "default-stock-1")
    ]


def test_a_placement_without_a_source_is_unknown_and_named_by_lint():
    plan = two_services()
    deployment = compiled(plan)
    placed = [n for n in deployment["nodes"] if n["type"] != "cloud"]
    placed += deployment["infrastructure_nodes"] + deployment["instances"]
    assert {i["status"] for i in placed} == {"unknown"}
    # The cloud itself claims nothing about where something runs.
    assert "status" not in next(n for n in deployment["nodes"] if n["type"] == "cloud")
    (finding,) = [f for f in lint_plan(plan) if f.code == "unevidenced-placement"]
    assert finding.severity == "advisory" and "Orders on eu-west-1" in finding.message
    assert not errors(lint_plan(plan))


def test_evidence_covers_an_environment_but_not_the_children_of_a_node():
    model, _ = compile_plan(two_services(evidence="main.tf"))
    cited = {e["id"]: e["reference"] for e in model["evidence"]}
    for item in model["deployment"]["nodes"][1:] + model["deployment"]["instances"]:
        assert "status" not in item and [cited[e] for e in item["evidence_ids"]] == ["main.tf"]
    assert not validate_model(model, "container")
    plan = two_services()
    plan["deployment"]["nodes"][0]["evidence"] = "console listing"
    nodes = {n["name"]: n.get("status") for n in compiled(plan)["nodes"]}
    assert nodes == {"AWS Cloud": None, "Account": None, "eu-west-1": "unknown"}


@pytest.mark.parametrize(
    ("element", "placement", "drawn"),
    [
        (None, {"evidence": "main.tf"}, None),
        ("observed", {}, "unknown"),
        ("proposed", {"evidence": "main.tf"}, "proposed"),
        ("proposed", {"status": "observed", "evidence": "main.tf"}, "proposed"),
        ("inferred", {"status": "proposed"}, "proposed"),
        ("unknown", {"status": "inferred"}, "unknown"),
    ],
)
def test_an_instance_shows_the_weaker_claim(element, placement, drawn):
    from architecture_suite.overview_layout import build_cloud_scene

    plan = two_services()
    if element:
        plan["containers"][0]["status"] = element
    plan["deployment"]["placements"][0] |= placement
    scene = build_cloud_scene(compile_plan(plan)[0])
    card = next(b for b in scene.boxes if b.id == "default-orders-1")
    assert card.element.get("status") == drawn


@pytest.mark.parametrize("evidence", [[""], 3, [3]])
def test_deployment_evidence_must_be_references(evidence):
    plan = two_services()
    plan["deployment"]["placements"][0]["evidence"] = evidence
    assert "evidence-type" in {f.code for f in errors(lint_plan(plan))}


def links_of(plan):
    return {(r["source_id"], r["destination_id"]): r for r in compiled(plan)["relationships"]}


def test_a_route_through_a_person_does_not_replace_a_call():
    plan = two_services([{"from": "Orders", "to": "Internal ALB"}, {"from": "Internal ALB", "to": "Buyer"},
                         {"from": "Buyer", "to": "Edge"}, {"from": "Edge", "to": "Stock"}])
    plan["people"] = [{"name": "Buyer", "description": "Buys things", "evidence": "brief"}]
    region = plan["deployment"]["nodes"][0]["children"][0]
    region["infrastructure"].append({"name": "Edge", "role": "api-gateway"})
    assert ("default-orders-1", "default-stock-1") in links_of(plan)


@pytest.mark.parametrize("claim, status", [({}, "unknown"), ({"evidence": "main.tf"}, None),
                                           ({"status": "proposed"}, "proposed")])
def test_a_link_that_repeats_a_flow_keeps_the_flow_and_its_claim(claim, status):
    plan = two_services([{"from": "Buyer", "to": "Orders", "technology": "gRPC", **claim}], evidence="main.tf")
    plan["people"] = [{"name": "Buyer", "description": "Buys things", "evidence": "brief"}]
    plan["flows"].append({"from": "Buyer", "to": "Orders", "description": "Buys"})
    link = links_of(plan)["buyer", "default-orders-1"]
    assert link["linked_relationship_id"] and link["description"] == "Buys"
    assert (link["technology"], link.get("status")) == ("gRPC", status)


def test_a_link_takes_the_evidence_of_its_environment():
    links = links_of(two_services(THROUGH_ALB, evidence="main.tf"))
    assert all(link["evidence_ids"] for link in links.values())


def test_a_placement_does_not_cite_the_evidence_of_its_element():
    from architecture_suite.emit import render_scene_drawio
    from architecture_suite.overview_layout import build_cloud_scene

    plan = two_services()
    for item in plan["containers"]:
        item["evidence"] = "API-spec.pdf"
    model = compile_plan(plan)[0]
    assert [i["evidence_ids"] for i in model["deployment"]["instances"]] == [[], []]
    references = {e["id"]: e["reference"] for e in model["evidence"]}
    assert "API-spec.pdf" not in render_scene_drawio(build_cloud_scene(model), references)


def test_blank_evidence_is_an_error_and_an_unfilled_template_is_not():
    plan = two_services(evidence="   ")
    plan["containers"][0]["evidence"] = plan["flows"][0]["evidence"] = " "
    assert [f.code for f in errors(lint_plan(plan))].count("evidence-type") == 3
    plan = two_services(evidence="")
    plan["containers"][0]["evidence"] = plan["flows"][0]["evidence"] = ""
    assert not errors(lint_plan(plan))


def test_observed_placements_need_evidence():
    def codes(**claim):
        return {f.code for f in lint_plan(two_services(status="observed", **claim))}

    assert "unevidenced-observation" in codes()
    assert "unevidenced-observation" not in codes(evidence="main.tf")


def test_lint_messages_never_repeat_a_credential():
    secret = "password=Example" + "123456"
    plan = two_services()
    plan["deployment"]["nodes"][0]["name"] = secret
    findings = lint_plan(plan)
    assert {"credential", "unevidenced-placement"} <= {f.code for f in findings}
    assert not any(secret in f.message + f.where for f in findings)


def test_no_link_leads_to_a_trigger():
    plan = two_services([{"from": "Orders", "to": "Clock"}])
    plan["triggers"] = [{"name": "Clock", "description": "Every night", "kind": "schedule", "evidence": "b"}]
    assert "deployment-relationship" in lint_codes(plan)


def test_the_system_keeps_a_status_that_the_plan_states():
    plan = two_services()
    assert "status" not in compile_plan(plan)[0]["elements"][0]
    plan["system"]["status"] = "proposed"
    assert compile_plan(plan)[0]["elements"][0]["status"] == "proposed"
