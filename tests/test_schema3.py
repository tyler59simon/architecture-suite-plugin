"""Schema 3.0 deployment model: validation, normalization and projection.

The fixture is built by hand, not compiled from a plan, so these tests cover model.py
on its own: the Production part of the PayStream example in the M-SCHEMA design.
"""

from copy import deepcopy

import pytest

from architecture_suite import model as models

ENV = "production"


def node(ident, typ, parent=None, **extra):
    item = {"id": ident, "environment": ENV, "type": typ, "name": ident, **extra}
    if parent:
        item["parent_id"] = parent
    return item


def instance(element, number, node_id, group):
    return {
        "id": f"{ENV}-{element}-{number}",
        "environment": ENV,
        "element_id": element,
        "node_id": node_id,
        "instance_id": number,
        "deployment_groups": [group],
    }


def link(ident, source, destination, **extra):
    return {
        "id": ident,
        "environment": ENV,
        "source_id": source,
        "destination_id": destination,
        **extra,
    }


def paystream() -> dict:
    return {
        "schema_version": "3.0",
        "system": {
            "name": "PayStream",
            "description": "Card payments",
            "classification": "internal",
            "scope": "Payments",
        },
        "elements": [
            {
                "id": "paystream",
                "type": "software_system",
                "name": "PayStream",
                "description": "Card payments",
            },
            {
                "id": "payments-api",
                "type": "container",
                "name": "Payments API",
                "description": "Takes payments",
                "parent_id": "paystream",
            },
            {
                "id": "payments-database",
                "type": "container",
                "name": "Payments Database",
                "description": "Stores payments",
                "parent_id": "paystream",
            },
        ],
        "relationships": [
            {
                "id": "containers-r1",
                "source_id": "payments-api",
                "destination_id": "payments-database",
                "description": "Reads and writes",
            }
        ],
        "views": [
            {
                "id": "system-context",
                "type": "context",
                "title": "Context",
                "element_ids": ["paystream"],
                "relationship_ids": [],
            },
            {
                "id": "containers",
                "type": "container",
                "title": "Containers",
                "boundary_id": "paystream",
                "element_ids": ["payments-api", "payments-database"],
                "relationship_ids": ["containers-r1"],
            },
        ],
        "evidence": [],
        "deployment": {
            "environments": [
                {"id": ENV, "name": "Production", "deployment_groups": ["az-a", "az-b"]}
            ],
            "nodes": [
                node("aws-cloud", "cloud", provider="aws"),
                node("paystream-prod", "account", "aws-cloud"),
                node("primary-region", "region", "paystream-prod"),
                node("payments-vpc", "vpc", "primary-region"),
                node("zone-a", "availability-zone", "payments-vpc"),
                node("zone-b", "availability-zone", "payments-vpc"),
                node("app-subnet-a", "subnet", "zone-a"),
                node("app-subnet-b", "subnet", "zone-b"),
                node("data-subnet-a", "subnet", "zone-a"),
                node("data-subnet-b", "subnet", "zone-b", instances="2"),
            ],
            "infrastructure_nodes": [
                {
                    "id": "public-alb",
                    "environment": ENV,
                    "parent_id": "payments-vpc",
                    "name": "Public ALB",
                    "role": "load-balancer",
                    "cloud": {"provider": "aws", "service": "Elastic-Load-Balancing"},
                }
            ],
            "instances": [
                instance("payments-api", 1, "app-subnet-a", "az-a"),
                instance("payments-api", 2, "app-subnet-b", "az-b"),
                instance("payments-database", 1, "data-subnet-a", "az-a"),
                instance("payments-database", 2, "data-subnet-b", "az-b"),
            ],
            "relationships": [
                link(
                    "production-d1",
                    "production-payments-api-1",
                    "production-payments-database-1",
                    linked_relationship_id="containers-r1",
                ),
                link(
                    "production-d2",
                    "production-payments-api-2",
                    "production-payments-database-2",
                    linked_relationship_id="containers-r1",
                ),
                link("production-d3", "public-alb", "production-payments-api-1"),
                link("production-d4", "public-alb", "production-payments-api-2"),
            ],
        },
    }


def findings(model) -> list[dict]:
    return models.validate_model(model, "container")


def codes(model) -> set[str]:
    return {f["code"] for f in findings(model)}


def items(model, key) -> list[dict]:
    return model["deployment"][key]


def by_id(model, key, ident) -> dict:
    return next(i for i in items(model, key) if i["id"] == ident)


def test_fixture_is_valid():
    assert findings(paystream()) == []


def test_projection_keeps_deployment_at_container_depth_and_drops_it_for_context():
    projected = models.project_model(paystream(), "container")
    assert findings(projected) == []
    assert len(items(projected, "instances")) == 4
    assert "deployment" not in models.project_model(paystream(), "context")


def test_projection_drops_instances_and_links_of_hidden_elements():
    model = paystream()
    model["elements"].append(
        {
            "id": "ledger",
            "type": "component",
            "name": "Ledger",
            "description": "Posts entries",
            "parent_id": "payments-api",
        }
    )
    items(model, "instances").append(instance("ledger", 1, "app-subnet-a", "az-a"))
    items(model, "relationships").append(
        link("production-d5", "public-alb", "production-ledger-1")
    )
    projected = models.project_model(model, "container")
    assert "production-ledger-1" not in {i["id"] for i in items(projected, "instances")}
    assert "production-d5" not in {r["id"] for r in items(projected, "relationships")}


def test_schema_2_model_gets_the_regenerate_message():
    model = paystream()
    model["schema_version"] = "2.0"
    assert findings(model) == [
        {
            "code": "schema-version",
            "message": "This model uses schema 2.0 from Architecture Suite 1.x; "
            "regenerate it from its plan with `plan-render --emit-model`",
            "path": "schema_version",
        }
    ]


def test_unknown_schema_version_names_3_0():
    model = paystream()
    model["schema_version"] = "9.9"
    (finding,) = findings(model)
    assert finding["message"] == "schema_version must be '3.0' or '3.1'"


def test_element_and_node_ids_share_one_namespace():
    model = paystream()
    by_id(model, "nodes", "zone-a")["id"] = "payments-api"
    by_id(model, "nodes", "app-subnet-a")["parent_id"] = "payments-api"
    by_id(model, "nodes", "data-subnet-a")["parent_id"] = "payments-api"
    found = [f for f in findings(model) if f["code"] == "deployment-id"]
    assert found and "payments-api" in found[0]["message"]


def test_items_need_a_known_environment():
    model = paystream()
    by_id(model, "nodes", "zone-a")["environment"] = "staging"
    assert "deployment-environment" in codes(model)


def test_deployment_needs_an_environment():
    model = paystream()
    model["deployment"] = {
        key: [] for key in ("environments", "nodes", "infrastructure_nodes", "instances", "relationships")
    }
    assert "deployment-environment" in codes(model)


def test_node_parent_must_be_in_the_same_environment():
    model = paystream()
    model["deployment"]["environments"].append({"id": "dr", "name": "DR"})
    region = by_id(model, "nodes", "primary-region")
    region["environment"] = "dr"
    assert any(
        f["code"] == "deployment-parent" and f["path"] == "payments-vpc" for f in findings(model)
    )


@pytest.mark.parametrize(
    "change",
    [
        lambda m: by_id(m, "nodes", "aws-cloud").update(parent_id="paystream-prod"),
        lambda m: by_id(m, "nodes", "paystream-prod").update(provider="aws"),
        lambda m: by_id(m, "nodes", "zone-a").update(type="deployment-group"),
    ],
    ids=["cloud-with-parent", "provider-on-account", "deployment-group-type"],
)
def test_node_rules(change):
    model = paystream()
    change(model)
    assert "deployment-node" in codes(model)


@pytest.mark.parametrize("value", ["3", "1..5", "0..N", "2..*", "4..4"])
def test_instances_accepts_counts_and_ranges(value):
    model = paystream()
    by_id(model, "nodes", "app-subnet-a")["instances"] = value
    assert findings(model) == []


@pytest.mark.parametrize("value", ["0", "5..2", "x", "1..", "-1"])
def test_instances_rejects_other_values(value):
    model = paystream()
    by_id(model, "nodes", "app-subnet-a")["instances"] = value
    assert "deployment-instances" in codes(model)


def test_parent_rules_follow_each_cloud_root():
    model = paystream()
    items(model, "nodes").extend(
        [
            node("gcp-cloud", "cloud", provider="gcp"),
            node("ledger-project", "project", "gcp-cloud"),
            node("ledger-region", "region", "ledger-project"),
        ]
    )
    assert findings(model) == []
    # An AWS account is foreign under the GCP root.
    items(model, "nodes").append(node("stray-account", "account", "gcp-cloud"))
    assert [f["path"] for f in findings(model)] == ["stray-account"]


def test_device_roots_hold_only_execution_environments():
    model = paystream()
    items(model, "nodes").extend(
        [
            node("shopper-browser", "device"),
            node("browser-runtime", "execution-environment", "shopper-browser"),
        ]
    )
    assert findings(model) == []
    items(model, "nodes").append(node("stray-subnet", "subnet", "shopper-browser"))
    assert {(f["code"], f["path"]) for f in findings(model)} == {
        ("deployment-hierarchy", "stray-subnet")
    }


@pytest.mark.parametrize(
    "change",
    [
        lambda alb: alb.update(role="router"),
        lambda alb: alb.update(parent_id="nowhere"),
    ],
    ids=["role", "parent"],
)
def test_infrastructure_node_rules(change):
    model = paystream()
    change(by_id(model, "infrastructure_nodes", "public-alb"))
    assert "deployment-infrastructure" in codes(model)


def test_infrastructure_cloud_service_is_checked():
    model = paystream()
    by_id(model, "infrastructure_nodes", "public-alb")["cloud"]["service"] = "No-Such"
    assert "aws-service" in codes(model)


def test_instances_need_a_container_or_software_system():
    model = paystream()
    model["elements"].append(
        {
            "id": "ledger",
            "type": "component",
            "name": "Ledger",
            "description": "Posts entries",
            "parent_id": "payments-api",
        }
    )
    items(model, "instances").append(instance("ledger", 1, "app-subnet-a", "az-a"))
    found = models.validate_model(model, "component")
    assert any(
        f["code"] == "deployment-instance" and f["path"] == "production-ledger-1" for f in found
    )


def test_one_instance_per_element_and_node():
    model = paystream()
    by_id(model, "instances", "production-payments-api-2")["node_id"] = "app-subnet-a"
    assert "deployment-instance" in codes(model)


def test_instance_ids_run_from_one_without_gaps():
    model = paystream()
    by_id(model, "instances", "production-payments-api-2")["instance_id"] = 3
    assert any(
        f["code"] == "deployment-instance" and f["path"] == "production/payments-api"
        for f in findings(model)
    )


def test_instance_groups_must_be_declared():
    model = paystream()
    by_id(model, "instances", "production-payments-api-2")["deployment_groups"] = ["az-c"]
    assert "deployment-instance" in codes(model)


def test_node_cannot_link_to_an_instance():
    model = paystream()
    items(model, "relationships").append(
        link("production-d5", "payments-vpc", "production-payments-api-1")
    )
    assert "deployment-relationship" in codes(model)


def test_instance_to_instance_needs_a_linked_relationship():
    model = paystream()
    by_id(model, "relationships", "production-d1").pop("linked_relationship_id")
    (finding,) = findings(model)
    assert finding["code"] == "deployment-relationship"
    assert "linked_relationship_id" in finding["message"]


def test_linked_relationship_must_exist():
    model = paystream()
    by_id(model, "relationships", "production-d1")["linked_relationship_id"] = "containers-r9"
    assert "deployment-relationship" in codes(model)


def test_relationship_endpoints_must_be_in_its_environment():
    model = paystream()
    by_id(model, "relationships", "production-d3")["destination_id"] = "nowhere"
    assert "deployment-relationship" in codes(model)


def test_deployment_evidence_must_exist():
    model = paystream()
    by_id(model, "nodes", "zone-a")["evidence_ids"] = ["evidence-9"]
    assert "evidence-reference" in codes(model)


def test_old_shape_is_a_schema_error():
    model = paystream()
    model["deployment"] = {"provider": "aws", "nodes": [], "placements": []}
    assert "model-schema" in codes(model)


def test_normalized_model_sorts_instances_by_number():
    model = paystream()
    for number in range(3, 11):
        items(model, "instances").append(
            instance("payments-api", number, f"app-subnet-{number}", "az-a")
        )
    shuffled = deepcopy(model)
    items(shuffled, "instances").reverse()
    numbers = [
        i["instance_id"]
        for i in items(models.normalized_model(shuffled), "instances")
        if i["element_id"] == "payments-api"
    ]
    assert numbers == list(range(1, 11))


def with_dr(model) -> dict:
    """Add a valid DR environment whose items could be confused with Production's."""
    dr = {"environment": "dr"}
    model["deployment"]["environments"].append({"id": "dr", "name": "DR"})
    items(model, "nodes").extend(
        [
            node("dr-cloud", "cloud", provider="aws", **dr),
            node("dr-account", "account", "dr-cloud", **dr),
            node("dr-region", "region", "dr-account", **dr),
            node("dr-vpc", "vpc", "dr-region", **dr),
            node("dr-subnet", "subnet", "dr-vpc", **dr),
        ]
    )
    items(model, "instances").append(
        {
            "id": "dr-payments-api-1",
            "environment": "dr",
            "element_id": "payments-api",
            "node_id": "dr-subnet",
            "instance_id": 1,
        }
    )
    return model


def test_instance_numbering_restarts_per_environment():
    assert findings(with_dr(paystream())) == []


@pytest.mark.parametrize(
    "change, code",
    [
        (
            lambda m: by_id(m, "relationships", "production-d3").update(
                destination_id="dr-payments-api-1"
            ),
            "deployment-relationship",
        ),
        (
            lambda m: by_id(m, "infrastructure_nodes", "public-alb").update(parent_id="dr-vpc"),
            "deployment-infrastructure",
        ),
        (
            lambda m: by_id(m, "instances", "production-payments-api-2").update(
                node_id="dr-subnet"
            ),
            "deployment-instance",
        ),
    ],
    ids=["relationship", "infrastructure-parent", "instance-node"],
)
def test_references_to_another_environment_are_rejected(change, code):
    model = with_dr(paystream())
    change(model)
    assert code in codes(model)


ENDPOINTS = {
    "node": ("payments-vpc", "zone-a"),
    "infrastructure": ("public-alb", "edge-waf"),
    "instance": ("production-payments-api-1", "production-payments-database-1"),
}
ALLOWED_LINKS = {
    ("node", "node"),
    ("infrastructure", "node"),
    ("infrastructure", "infrastructure"),
    ("infrastructure", "instance"),
    ("instance", "infrastructure"),
}


@pytest.mark.parametrize("source", ENDPOINTS)
@pytest.mark.parametrize("destination", ENDPOINTS)
def test_declared_link_endpoint_pairs(source, destination):
    model = paystream()
    items(model, "infrastructure_nodes").append(
        {
            "id": "edge-waf",
            "environment": ENV,
            "parent_id": "primary-region",
            "name": "Edge WAF",
            "role": "waf",
        }
    )
    items(model, "relationships").append(
        link("production-d9", ENDPOINTS[source][0], ENDPOINTS[destination][1])
    )
    rejected = "deployment-relationship" in codes(model)
    assert rejected == ((source, destination) not in ALLOWED_LINKS)


@pytest.mark.parametrize(
    "key, item",
    [
        ("nodes", node("payments-api", "subnet", "zone-a")),
        (
            "infrastructure_nodes",
            {
                "id": "payments-api",
                "environment": ENV,
                "parent_id": "payments-vpc",
                "name": "Internal NLB",
                "role": "load-balancer",
            },
        ),
        (
            "instances",
            {**instance("payments-database", 3, "app-subnet-a", "az-a"), "id": "payments-api"},
        ),
        ("relationships", link("payments-api", "public-alb", "production-payments-api-1")),
    ],
    ids=["node", "infrastructure", "instance", "relationship"],
)
def test_deployment_ids_cannot_reuse_an_element_id(key, item):
    model = paystream()
    items(model, key).append(item)
    assert any(
        f["code"] == "deployment-id" and "payments-api" in f["message"] for f in findings(model)
    )


def test_normalized_model_orders_every_deployment_list():
    model = with_dr(paystream())
    shuffled = deepcopy(model)
    for key in ("environments", "nodes", "infrastructure_nodes", "instances", "relationships"):
        items(shuffled, key).reverse()
    before = deepcopy(shuffled)
    assert models.normalized_model(shuffled) == models.normalized_model(model)
    assert shuffled == before
