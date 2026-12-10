"""import-infra drafts an Azure deployment (AZ-IMPORT): subscription > resource group >
region > VNet > subnet, with zones inside subnets."""

import json
from copy import deepcopy
from pathlib import Path

import yaml

from architecture_suite.aws import resolve_azure_service
from architecture_suite.cli import main
from architecture_suite.deployment_import import INFRASTRUCTURE, draft_deployment
from architecture_suite.infrastructure import import_infrastructure, topology_plan
from architecture_suite.model import validate_model
from architecture_suite.plan import compile_plan, lint_plan

ROOT = Path(__file__).resolve().parents[1]
INPUTS = ROOT / "examples/cli-features/infrastructure-inputs"
TERRAFORM = INPUTS / "azure-terraform-plan.json"
P = "input-0-"


def drafted(*paths):
    plan = topology_plan(import_infrastructure(list(paths)))
    assert lint_plan(plan) == []  # strict-clean: only the gaps list asks for review
    model = compile_plan(plan)[0]
    assert validate_model(model, "container") == []
    return plan, model


def tree(nodes, depth=0):
    """Each node as (depth, type, name), depth first."""
    rows = []
    for n in nodes:
        rows.append((depth, n["type"], n["name"]))
        rows.extend(tree(n.get("children", []), depth + 1))
    return rows


def all_nodes(plan):
    found, stack = [], list(plan["deployment"]["nodes"])
    while stack:
        n = stack.pop(0)
        found.append(n)
        stack[:0] = n.get("children", [])
    return found


def infrastructure_hosts(nodes, host=None):
    found = {}
    for n in nodes:
        for entry in n.get("infrastructure", []):
            found[entry["id"]] = (n["type"], entry["role"], entry.get("azure_service"))
        found.update(infrastructure_hosts(n.get("children", []), n))
    return found


def terraform_plan(edit=None):
    doc = json.loads(TERRAFORM.read_text(encoding="utf-8"))
    if edit:
        edit({r["address"]: r for r in doc["planned_values"]["root_module"]["resources"]})
    return doc


def variant(tmp_path, values=None, drop=(), add=(), expressions=None):
    """The fixture plan with resources dropped, added (address, values, expressions) and
    their values or configuration expressions edited."""
    doc = terraform_plan(values)
    planned = doc["planned_values"]["root_module"]["resources"]
    configured = doc["configuration"]["root_module"]["resources"]
    for address, value, expression in add:
        kind, name = address.split(".")
        head = {"address": address, "mode": "managed", "type": kind, "name": name}
        planned.append({**head, "values": value})
        configured.append({**head, "expressions": expression})
    for listing in (planned, configured):
        listing[:] = [r for r in listing if r["address"] not in drop]
    if expressions:
        expressions({r["address"]: r["expressions"] for r in configured})
    path = tmp_path / "plan.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    return path


def ref(address, attr="id"):
    return {"references": [f"{address}.{attr}", address]}


def test_every_azure_infrastructure_service_has_an_icon():
    services = {s for p, _, s in INFRASTRUCTURE.values() if p == "azure"}
    assert services and all(resolve_azure_service(s) for s in services), services


def test_terraform_draft_nests_subscription_group_region_vnet_subnet():
    plan, _ = drafted(TERRAFORM)
    deployment = plan["deployment"]
    assert deployment["provider"] == "azure"
    rows = tree(deployment["nodes"])
    assert rows[:4] == [
        (0, "subscription", "Azure subscription"),
        (1, "resource-group", "rg-paystream"),
        (2, "region", "westeurope"),  # `West Europe` on the VNet names the same region
        (3, "vnet", P + "azurerm-virtual-network-main"),
    ]
    assert [r for r in rows if r[1] == "subnet"] == [
        (4, "subnet", P + "azurerm-subnet-gateway"),
        (4, "subnet", P + "azurerm-subnet-app"),
        (4, "subnet", P + "azurerm-subnet-aks"),
    ]
    assert (5, "cluster", P + "azurerm-kubernetes-cluster-main") in rows
    assert [n["id"] for n in deployment["nodes"]] == ["azure-subscription"]
    assert "Azure subscription: the input does not name it; rename the `Azure subscription` node" in plan["gaps"]


def test_zonal_scale_set_runs_in_each_zone_of_its_subnet_without_a_divided_count():
    plan, _ = drafted(TERRAFORM)
    vmss = P + "azurerm-linux-virtual-machine-scale-set-api"
    placements = [p for p in plan["deployment"]["placements"] if p["element"] == vmss]
    assert [p["groups"] for p in placements] == [["Zone 1"], ["Zone 2"], ["Zone 3"]]
    rows = tree(plan["deployment"]["nodes"])
    zones = [r for r in rows if r[1] == "availability-zone"]
    assert zones == [(5, "availability-zone", f"Zone {n}") for n in (1, 2, 3)]
    environments = [n for n in all_nodes(plan) if n["type"] == "execution-environment"]
    assert [n["name"] for n in environments] == [vmss + " instances"] * 3
    assert all("instances" not in n for n in environments)
    assert f"{vmss}: 6 instances across 3 zones; the count per zone is not stated" in plan["gaps"]


def test_vm_reaches_its_subnet_through_its_network_interface():
    plan, _ = drafted(TERRAFORM)
    vm = P + "azurerm-linux-virtual-machine-worker"
    [placement] = [p for p in plan["deployment"]["placements"] if p["element"] == vm]
    assert placement["node"] == "zone-" + P + "azurerm-subnet-app-1"
    containers = {c["name"] for c in plan["containers"]}
    assert P + "azurerm-network-interface-worker" not in containers


def test_infrastructure_sits_on_its_vnet_region_or_group():
    plan, _ = drafted(TERRAFORM)
    assert infrastructure_hosts(plan["deployment"]["nodes"]) == {
        P + "azurerm-cdn-frontdoor-profile-main": (
            "resource-group", "cdn", "Front Door and CDN Profiles"),
        P + "azurerm-web-application-firewall-policy-main": (
            "region", "waf", "Web Application Firewall Policies(WAF)"),
        P + "azurerm-application-gateway-main": ("vnet", "load-balancer", "Application Gateways"),
    }


def test_links_route_through_gateways_and_front_door():
    plan, _ = drafted(TERRAFORM)
    assert plan["deployment"]["links"] == [
        {"from": P + "azurerm-web-application-firewall-policy-main",
         "to": P + "azurerm-application-gateway-main", "description": "Filters requests"},
        {"from": P + "azurerm-application-gateway-main",
         "to": P + "azurerm-linux-virtual-machine-scale-set-api", "description": "Routes requests"},
        {"from": P + "azurerm-cdn-frontdoor-profile-main",
         "to": P + "azurerm-linux-web-app-portal", "description": "Routes requests"},
    ]


def test_web_app_sits_on_its_region_and_data_services_stay_containers():
    plan, _ = drafted(TERRAFORM)
    [portal] = [p for p in plan["deployment"]["placements"]
                if p["element"] == P + "azurerm-linux-web-app-portal"]
    assert portal["node"] == "azure-region-westeurope-rg-rg-paystream"
    assert {c["name"] for c in plan["containers"]} == {
        P + "azurerm-linux-virtual-machine-scale-set-api",
        P + "azurerm-linux-virtual-machine-worker",
        P + "azurerm-linux-web-app-portal",
        P + "azurerm-cosmosdb-account-ledger",
        P + "azurerm-key-vault-main",
    }
    # Every resource names its resource group; that is not a gap.
    assert not [g for g in plan["gaps"] if "refers to" in g]


def test_generated_ids_never_start_with_input():
    plan, _ = drafted(TERRAFORM)
    resources = {r["id"] for r in import_infrastructure([TERRAFORM])["resources"]}
    generated = [n["id"] for n in all_nodes(plan) if n["id"] not in resources]
    assert generated and all(i.startswith(("azure-", "zone-", "ee-")) for i in generated)


def test_unstated_group_and_location_are_placeholders_and_gaps(tmp_path):
    def edit(resources):
        del resources["azurerm_virtual_network.main"]["values"]["location"]
        del resources["azurerm_virtual_network.main"]["values"]["resource_group_name"]

    path = tmp_path / "plan.json"
    path.write_text(json.dumps(terraform_plan(edit)), encoding="utf-8")
    plan, _ = drafted(path)
    rows = tree(plan["deployment"]["nodes"])
    assert (1, "resource-group", "Resource group") in rows
    assert (2, "region", "Azure region") in rows
    vnet = P + "azurerm-virtual-network-main"
    assert f"{vnet}: its resource group is not stated; it sits in `Resource group`" in plan["gaps"]
    assert f"{vnet}: its location is not stated; it sits in `Azure region`" in plan["gaps"]


def test_a_group_in_two_regions_holds_two_region_frames(tmp_path):
    def edit(resources):
        resources["azurerm_cdn_frontdoor_profile.main"]["values"]["location"] = "global"
        resources["azurerm_cosmosdb_account.ledger"]["values"]["location"] = "northeurope"
        resources["azurerm_linux_web_app.portal"]["values"]["location"] = "North Europe"

    path = tmp_path / "plan.json"
    path.write_text(json.dumps(terraform_plan(edit)), encoding="utf-8")
    plan, _ = drafted(path)
    regions = [r for r in tree(plan["deployment"]["nodes"]) if r[1] == "region"]
    assert regions == [(2, "region", "westeurope"), (2, "region", "northeurope")]


def test_inline_vnet_subnets_are_a_gap(tmp_path):
    def edit(resources):
        resources["azurerm_virtual_network.main"]["values"]["subnet"] = [{"name": "legacy"}]

    path = tmp_path / "plan.json"
    path.write_text(json.dumps(terraform_plan(edit)), encoding="utf-8")
    plan, _ = drafted(path)
    vnet = P + "azurerm-virtual-network-main"
    assert plan["gaps"].count(
        f"{vnet}: its inline subnets are not drawn; declare them as azurerm_subnet") == 1


def test_secrets_in_azure_plans_are_redacted():
    topology = import_infrastructure([TERRAFORM])
    text = json.dumps(topology)
    assert "not-a-real-password-1" not in text
    [vmss] = [r for r in topology["resources"] if r["type"] == "azurerm_linux_virtual_machine_scale_set"]
    assert vmss["properties"]["admin_password"] == "[REDACTED]"


def test_azure_resource_ids_match_case_insensitively(tmp_path):
    vnet_id = "/subscriptions/0000/resourceGroups/rg-paystream/providers/Microsoft.Network/virtualNetworks/paystream-vnet"

    def edit(resources):
        resources["azurerm_virtual_network.main"]["values"]["id"] = vnet_id
        resources["azurerm_subnet.app"]["values"]["virtual_network_id"] = vnet_id.lower()

    doc = terraform_plan(edit)
    for resource in doc["configuration"]["root_module"]["resources"]:
        if resource["address"] == "azurerm_subnet.app":
            resource["expressions"] = {}
    path = tmp_path / "plan.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    topology = import_infrastructure([path])
    edges = {(e["source_id"], e["destination_id"], e["kind"]) for e in topology["relationships"]}
    assert (P + "azurerm-subnet-app", P + "azurerm-virtual-network-main", "resolved-resource-id") in edges
    [subnet] = [r for r in topology["resources"] if r["id"] == P + "azurerm-subnet-app"]
    assert subnet["parent_id"] == P + "azurerm-virtual-network-main"


def test_aws_and_azure_drafts_side_by_side_name_each_roots_provider():
    topology = import_infrastructure([INPUTS / "aws-terraform-plan.json", TERRAFORM])
    deployment, _, _ = draft_deployment(deepcopy(topology))
    assert "provider" not in deployment
    assert {(n["type"], n["provider"]) for n in deployment["nodes"]} == {
        ("account", "aws"), ("subscription", "azure")}


def test_bindings_write_an_azure_deployment_plan(tmp_path, capsys):
    bindings = tmp_path / "bindings.json"
    bindings.write_text(json.dumps({P + "azurerm-linux-virtual-machine-scale-set-api": "api"}))
    output = tmp_path / "import"
    argv = ["import-infra", "--input", str(TERRAFORM), "--bindings", str(bindings),
            "--model", str(ROOT / "examples/cli-features/model.json"),
            "--output", str(output), "--confirm-write"]
    assert main(argv) == 0
    capsys.readouterr()
    text = (output / "deployment-plan.md").read_text(encoding="utf-8")
    section = yaml.safe_load(text.split("```yaml\n", 1)[1].split("```", 1)[0])
    placements = section["deployment"]["placements"]
    assert {p["element"] for p in placements} == {"api"}
    assert len(placements) == 3


# --- Codex review of stage 1 (5fd5f0a) ----------------------------------------------


def test_groups_and_regions_with_clashing_slugs_stay_distinct(tmp_path):
    def edit(resources):
        resources["azurerm_linux_web_app.portal"]["values"].update(
            resource_group_name="app", location="westus")
        resources["azurerm_linux_virtual_machine.worker"]["values"].update(
            resource_group_name="app-westus", location="westus")

    path = variant(tmp_path, edit, drop=("azurerm_network_interface.worker",))
    plan, _ = drafted(path)
    rows = tree(plan["deployment"]["nodes"])
    assert (1, "resource-group", "app") in rows and (1, "resource-group", "app-westus") in rows
    assert rows.count((2, "region", "westus")) == 2
    ids = [n["id"] for n in all_nodes(plan)]
    assert len(ids) == len(set(ids))


def test_numeric_resource_group_name_is_kept(tmp_path):
    def edit(resources):
        for resource in resources.values():
            if "resource_group_name" in resource["values"]:
                resource["values"]["resource_group_name"] = "123"

    plan, _ = drafted(variant(tmp_path, edit))
    assert (1, "resource-group", "123") in tree(plan["deployment"]["nodes"])
    assert not [g for g in plan["gaps"] if "resource group is not stated" in g]


def test_subnet_finds_its_vnet_by_name_without_a_reference(tmp_path):
    def expressions(configured):
        configured["azurerm_subnet.app"]["virtual_network_name"] = {"constant_value": "paystream-vnet"}

    def edit(resources):
        resources["azurerm_subnet.app"]["values"]["virtual_network_name"] = "paystream-vnet"

    plan, _ = drafted(variant(tmp_path, edit, expressions=expressions))
    assert (4, "subnet", P + "azurerm-subnet-app") in tree(plan["deployment"]["nodes"])
    assert not [g for g in plan["gaps"] if "network is not in the input" in g]


def test_load_balancer_reaches_vms_through_nic_backend_associations(tmp_path):
    add = [
        ("azurerm_lb.internal", {"name": "lb-internal", "resource_group_name": "rg-paystream",
                                 "location": "westeurope"},
         {"frontend_ip_configuration": [{"subnet_id": ref("azurerm_subnet.app")}]}),
        ("azurerm_lb_backend_address_pool.workers", {"name": "workers"},
         {"loadbalancer_id": ref("azurerm_lb.internal")}),
        ("azurerm_network_interface_backend_address_pool_association.worker", {},
         {"network_interface_id": ref("azurerm_network_interface.worker"),
          "backend_address_pool_id": ref("azurerm_lb_backend_address_pool.workers")}),
    ]
    plan, _ = drafted(variant(tmp_path, add=add))
    assert {"from": P + "azurerm-lb-internal", "to": P + "azurerm-linux-virtual-machine-worker",
            "description": "Routes requests"} in plan["deployment"]["links"]


def test_front_door_origin_group_without_a_route_draws_no_link(tmp_path):
    path = variant(tmp_path, drop=("azurerm_cdn_frontdoor_route.portal",))
    plan, _ = drafted(path)
    assert not [link for link in plan["deployment"]["links"]
                if link["from"] == P + "azurerm-cdn-frontdoor-profile-main"]


def test_vm_whose_subnet_is_missing_sits_on_its_region_with_a_gap(tmp_path):
    plan, _ = drafted(variant(tmp_path, drop=("azurerm_network_interface.worker",)))
    vm = P + "azurerm-linux-virtual-machine-worker"
    assert f"{vm}: no subnet found in the input; it sits on its region" in plan["gaps"]
    nodes = {n["id"]: n for n in all_nodes(plan)}
    [placement] = [p for p in plan["deployment"]["placements"] if p["element"] == vm]
    assert nodes[placement["node"]]["type"] == "availability-zone"  # zone 1 of its region


def test_web_app_without_a_location_sits_in_the_region_placeholder(tmp_path):
    def edit(resources):
        del resources["azurerm_linux_web_app.portal"]["values"]["location"]

    plan, _ = drafted(variant(tmp_path, edit))
    app = P + "azurerm-linux-web-app-portal"
    [placement] = [p for p in plan["deployment"]["placements"] if p["element"] == app]
    assert placement["node"] == "azure-region-unstated-rg-rg-paystream"
    assert f"{app}: its location is not stated; it sits in `Azure region`" in plan["gaps"]
