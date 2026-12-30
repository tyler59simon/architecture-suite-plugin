"""Azure as a deployment provider (AZ-PROVIDER): hierarchy, cloud root, titles and shapes.

These plans use no `azure_service`; test_azure_icons.py covers the icons (AZ-ICONS).
"""

from copy import deepcopy

import pytest

from architecture_suite.model import deployment_title, validate_model
from architecture_suite.plan import PlanError, compile_plan, errors, lint_plan
from architecture_suite.style import box_style, element_visual


def zone(name):
    return {"name": name, "type": "availability-zone"}


AZURE_NODES = [
    {
        "id": "contoso",
        "name": "Contoso tenant",
        "type": "tenant",
        "provider": "azure",
        "children": [
            {
                "name": "Payments subscription",
                "type": "subscription",
                "children": [
                    {
                        "name": "westeurope",
                        "type": "region",
                        "children": [
                            {
                                "name": "rg-payments",
                                "type": "resource-group",
                                "children": [
                                    {
                                        "name": "payments-vnet",
                                        "type": "vnet",
                                        "infrastructure": [
                                            {
                                                "name": "Application Gateway",
                                                "role": "load-balancer",
                                                "technology": "Azure Application Gateway",
                                            }
                                        ],
                                        "children": [
                                            {
                                                "name": "app-subnet",
                                                "type": "subnet",
                                                "children": [zone("Zone 1"), zone("Zone 2")],
                                            },
                                            {"name": "data-subnet", "type": "subnet"},
                                        ],
                                    }
                                ],
                            }
                        ],
                    }
                ],
            }
        ],
    }
]


def paystream(nodes=None, placements=None) -> dict:
    return {
        "system": {"name": "PayStream", "description": "Card payments", "classification": "internal", "scope": "Payments"},
        "containers": [
            {"name": "Payments API", "description": "Takes payments", "evidence": "brief.md"},
            {"name": "Payments Database", "description": "Stores payments", "evidence": "brief.md"},
        ],
        "flows": [
            {"from": "Payments API", "to": "Payments Database", "description": "Reads and writes", "evidence": "brief.md"}
        ],
        "deployment": {
            "environments": [
                {
                    "id": "production",
                    "name": "Production",
                    "nodes": deepcopy(nodes or AZURE_NODES),
                    "placements": placements
                    or [
                        {"element": "Payments API", "node": "Zone 1", "groups": ["zone-1"]},
                        {"element": "Payments API", "node": "Zone 2", "groups": ["zone-2"]},
                        {"element": "Payments Database", "node": "data-subnet", "groups": ["zone-1", "zone-2"]},
                    ],
                    "links": [{"from": "Application Gateway", "to": "Payments API", "technology": "HTTPS"}],
                }
            ]
        },
    }


def model_of(plan) -> dict:
    model, _ = compile_plan(plan)
    assert validate_model(model, "container") == []
    return model


def lint_codes(plan) -> set[str]:
    return {f.code for f in errors(lint_plan(plan))}


def test_an_azure_environment_compiles_under_a_microsoft_azure_root():
    model = model_of(paystream())
    nodes = {n["id"]: n for n in model["deployment"]["nodes"]}
    root = nodes["production-azure-cloud"]
    assert (root["type"], root["name"], root["provider"]) == ("cloud", "Microsoft Azure", "azure")
    assert nodes["contoso"]["parent_id"] == "production-azure-cloud"
    assert nodes["production-rg-payments"]["type"] == "resource-group"
    assert deployment_title(model, "production") == "PayStream · Production deployment (Azure)"
    # Each zone's API instance reaches the database, and the gateway reaches both.
    links = {(r["source_id"], r["destination_id"]) for r in model["deployment"]["relationships"]}
    assert ("production-payments-api-1", "production-payments-database-1") in links
    assert ("production-payments-api-2", "production-payments-database-1") in links
    assert ("production-application-gateway", "production-payments-api-2") in links


@pytest.mark.parametrize("where", ["deployment", "environment", "environment-over-aws-default"])
def test_azure_can_be_declared_for_the_deployment_or_an_environment(where):
    """Unqualified nodes take the environment's provider, then the deployment's."""
    nodes = deepcopy(AZURE_NODES)
    del nodes[0]["provider"]
    plan = paystream(nodes)
    env = plan["deployment"]["environments"][0]
    if where == "deployment":
        plan["deployment"]["provider"] = "azure"
    else:
        env["provider"] = "azure"
        if where == "environment-over-aws-default":
            plan["deployment"]["provider"] = "aws"
    model = model_of(plan)
    roots = [n for n in model["deployment"]["nodes"] if n["type"] == "cloud"]
    assert [(n["id"], n["provider"]) for n in roots] == [("production-azure-cloud", "azure")]


def test_azure_beside_aws_names_both_clouds():
    aws = {
        "name": "Legacy account",
        "type": "account",
        "provider": "aws",
        "children": [{"name": "eu-west-1", "type": "region"}],
    }
    plan = paystream(
        AZURE_NODES + [aws],
        [
            {"element": "Payments API", "node": "Zone 1"},
            {"element": "Payments Database", "node": "eu-west-1"},
        ],
    )
    plan["deployment"]["environments"][0]["links"] = []
    model = model_of(plan)
    roots = [n["id"] for n in model["deployment"]["nodes"] if n["type"] == "cloud"]
    assert roots == ["production-azure-cloud", "production-aws-cloud"]
    assert deployment_title(model, "production").endswith("(Azure, AWS)")


def chain(*types):
    """Nested nodes of these types under an Azure root; the last holds the API."""
    leaf = {"name": f"n{len(types) - 1}-{types[-1]}", "type": types[-1]}
    for depth in range(len(types) - 2, -1, -1):
        leaf = {"name": f"n{depth}-{types[depth]}", "type": types[depth], "children": [leaf]}
    return [{**leaf, "provider": "azure"}], f"n{len(types) - 1}-{types[-1]}"


@pytest.mark.parametrize(
    "types, ok",
    [
        (("tenant", "management-group", "management-group", "subscription"), True),
        (("subscription", "resource-group", "region", "vnet", "subnet"), True),
        (("subscription", "region", "vnet", "availability-zone", "subnet"), True),
        (("subscription", "region", "resource-group", "cluster", "execution-environment"), True),
        (("management-group", "subscription", "region", "vnet", "subnet", "availability-zone"), True),
        (("subscription", "region", "vnet", "subnet", "execution-environment"), True),
        # A region under a tenant, a VNet straight under a subscription, a subnet straight
        # in a region, a subscription in a resource group: refused.
        (("tenant", "region"), False),
        (("subscription", "vnet"), False),
        (("subscription", "region", "subnet"), False),
        (("subscription", "resource-group", "subscription"), False),
    ],
)
def test_azure_boundaries_follow_the_azure_hierarchy(types, ok):
    nodes, leaf = chain(*types)
    plan = paystream(nodes, [{"element": "Payments API", "node": leaf}])
    plan["deployment"]["environments"][0]["links"] = []
    assert ("deployment-hierarchy" not in lint_codes(plan)) is ok
    if ok:
        model_of(plan)
    else:
        with pytest.raises(PlanError, match="Invalid deployment boundary parent type"):
            compile_plan(plan)


@pytest.mark.parametrize(
    "provider, types, message",
    [
        ("azure", ("subscription", "region", "vpc"), "vpc nodes are not part of an Azure deployment"),
        ("azure", ("account",), "account nodes are not part of an Azure deployment"),
        ("aws", ("account", "region", "vnet"), "vnet nodes are not part of an AWS deployment"),
        ("gcp", ("subscription",), "subscription nodes are not part of a Google Cloud deployment"),
    ],
)
def test_boundaries_of_another_cloud_are_named(provider, types, message):
    nodes, leaf = chain(*types)
    nodes[0]["provider"] = provider
    plan = paystream(nodes, [{"element": "Payments API", "node": leaf}])
    plan["deployment"]["environments"][0]["links"] = []
    assert any(f.code == "deployment-node" and message == f.message for f in lint_plan(plan))


def test_unknown_provider_lists_all_three():
    plan = paystream()
    plan["deployment"]["environments"][0]["provider"] = "oracle"
    (finding,) = [f for f in lint_plan(plan) if f.code == "unknown-provider"]
    assert finding.message == "provider must be aws, gcp or azure"


@pytest.mark.parametrize(
    "service, kind",
    [
        ("Azure Cosmos DB", "database"),
        ("Azure Synapse Analytics", "database"),
        ("Azure Blob Storage", "storage"),
        ("Azure Data Lake Storage", "storage"),
        ("Azure Service Bus", "messaging"),
        ("Azure Event Hubs", "messaging"),
        ("Azure Event Grid", "messaging"),
        ("Azure OpenAI", "ml"),
        ("Azure Machine Learning", "ml"),
        ("Azure Key Vault", "security"),
        ("Microsoft Entra ID", "security"),
        ("Azure App Service", "service"),
        ("Central US gateway", "service"),  # `entra` only as a word
    ],
)
def test_azure_services_get_role_based_shapes(service, kind):
    element = {"name": "Service", "type": "container", "cloud": {"provider": "azure", "service": service}}
    visual = element_visual(element)
    assert (visual.kind if visual else None) == kind


@pytest.mark.parametrize(
    "node_type, stroke",
    [("subscription", "#a9c3f7"), ("vnet", "#8cc3a0"), ("resource-group", "#cbd5e1"), ("tenant", "#cbd5e1")],
)
def test_azure_boundaries_have_frame_styles(node_type, stroke):
    class Frame:
        role = "frame"
        element = {"type": node_type, "name": "x"}

    assert box_style(Frame())[1] == stroke
