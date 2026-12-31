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
        (3, "vnet", "main (virtual network)"),
    ]
    assert [r for r in rows if r[1] == "subnet"] == [
        (4, "subnet", "gateway (subnet)"),
        (4, "subnet", "app"),
        (4, "subnet", "aks"),
    ]
    assert (5, "cluster", "main (Kubernetes Services)") in rows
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
    assert [n["name"] for n in environments] == ["api instances"] * 3
    assert all("instances" not in n for n in environments)
    assert f"{vmss}: 6 instances across 3 zones; the count per zone is not stated" in plan["gaps"]


def test_vm_reaches_its_subnet_through_its_network_interface():
    plan, _ = drafted(TERRAFORM)
    vm = P + "azurerm-linux-virtual-machine-worker"
    [placement] = [p for p in plan["deployment"]["placements"] if p["element"] == vm]
    assert placement["node"] == "zone-" + P + "azurerm-subnet-app-1"
    containers = {c["id"] for c in plan["containers"]}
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
    assert {c["id"] for c in plan["containers"]} == {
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
    assert (4, "subnet", "app") in tree(plan["deployment"]["nodes"])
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


# --- Stage 2: ARM templates ---------------------------------------------------------

ARM = INPUTS / "azure-arm.json"


def shape(plan):
    """The deployment without names: node types by depth, roles, placement and link counts."""
    nodes = plan["deployment"]["nodes"]
    return (
        [(depth, kind) for depth, kind, _ in tree(nodes)],
        sorted(role for _, role, _ in infrastructure_hosts(nodes).values()),
        len(plan["deployment"]["placements"]),
        sorted(link["description"] for link in plan["deployment"]["links"]),
    )


def arm_template(tmp_path, edit=None, resources=None):
    doc = json.loads(ARM.read_text(encoding="utf-8"))
    if resources is not None:
        doc["resources"] = resources
    if edit:
        edit(doc)
    path = tmp_path / "template.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    return path


def test_arm_template_drafts_the_same_deployment_as_terraform():
    arm_plan, _ = drafted(ARM)
    terraform_plan_, _ = drafted(TERRAFORM)
    assert shape(arm_plan) == shape(terraform_plan_)
    rows = tree(arm_plan["deployment"]["nodes"])
    assert rows[:3] == [
        (0, "subscription", "Azure subscription"),
        (1, "resource-group", "Resource group"),
        (2, "region", "westeurope"),  # the `location` parameter's default
    ]
    assert len([g for g in arm_plan["gaps"] if g.startswith("Resource group:")]) == 1


def test_arm_secure_parameters_never_leak_or_resolve():
    topology = import_infrastructure([ARM])
    assert not [f for f in topology["findings"] if "not parsed" in f["message"]]
    [vmss] = [r for r in topology["resources"]
              if r["type"] == "Microsoft.Compute/virtualMachineScaleSets"]
    profile = vmss["properties"]["virtualMachineProfile"]
    assert profile["osProfile"]["adminPassword"] == "[REDACTED]"
    assert vmss["properties"]["capacity"] == 6  # an int parameter's default


def test_arm_unresolved_names_still_match_when_written_the_same(tmp_path):
    def edit(doc):
        del doc["parameters"]["vnetName"]["defaultValue"]

    plan, _ = drafted(arm_template(tmp_path, edit))
    subnets = [n for n in all_nodes(plan) if n["type"] == "subnet"]
    assert len(subnets) == 3
    assert all("parameters-vnetname" in n["id"] for n in subnets)
    assert (3, "vnet", "vnetName") in tree(plan["deployment"]["nodes"])


def test_arm_location_from_the_resource_group_is_one_gap(tmp_path):
    def edit(doc):
        doc["parameters"]["location"]["defaultValue"] = "[resourceGroup().location]"

    plan, _ = drafted(arm_template(tmp_path, edit))
    assert (2, "region", "Azure region") in tree(plan["deployment"]["nodes"])
    assert len([g for g in plan["gaps"] if g.startswith("Azure region:")]) == 1


def test_arm_types_are_case_insensitive_and_children_nest(tmp_path):
    resources = [
        {"type": "microsoft.network/VIRTUALNETWORKS", "name": "vnet", "location": "westeurope",
         "resources": [{"type": "subnets", "name": "app"}]},
        {"type": "Microsoft.Network/virtualNetworks/subnets", "name": "vnet/data"},
        {"type": "Microsoft.Compute/virtualMachines", "name": "vm", "location": "westeurope",
         "properties": {"networkProfile": {"networkInterfaces": [
             {"id": "[resourceId('Microsoft.Network/networkInterfaces', 'nic')]"}]}}},
        {"type": "Microsoft.Network/networkInterfaces", "name": "nic", "location": "westeurope",
         "properties": {"ipConfigurations": [{"properties": {"subnet": {
             "id": "[resourceId('microsoft.network/virtualNetworks/subnets', 'VNET', 'app')]"}}}]}},
    ]
    plan, _ = drafted(arm_template(tmp_path, resources=resources))
    rows = tree(plan["deployment"]["nodes"])
    assert [r for r in rows if r[1] in {"vnet", "subnet"}] == [
        (3, "vnet", "vnet"),
        (4, "subnet", "app"),
        (4, "subnet", "data"),
    ]
    [placement] = plan["deployment"]["placements"]
    assert placement["node"] == P + "subnets-vnet-app"


def test_arm_languageversion_2_symbolic_resources(tmp_path):
    def edit(doc):
        doc["languageVersion"] = "2.0"

    resources = {
        "network": {"type": "Microsoft.Network/virtualNetworks", "name": "vnet",
                    "location": "westeurope",
                    "properties": {"subnets": [{"name": "app"}]}},
        "worker": {"type": "Microsoft.Compute/virtualMachines", "name": "vm",
                   "location": "westeurope", "dependsOn": ["network"]},
        "adminSecret": {"type": "Microsoft.KeyVault/vaults", "name": "kv", "location": "westeurope"},
    }
    topology = import_infrastructure([arm_template(tmp_path, edit, resources)])
    names = {r["id"] for r in topology["resources"]}
    # A resource whose symbolic name looks like a secret keeps its body's name.
    assert P + "vaults-kv" in names
    assert (P + "virtualmachines-vm", P + "virtualnetworks-vnet", "depends-on") in {
        (e["source_id"], e["destination_id"], e["kind"]) for e in topology["relationships"]}


def test_arm_unknown_references_copy_condition_and_nested_deployments_are_findings(tmp_path):
    resources = [
        {"type": "Microsoft.Compute/virtualMachines", "name": "vm", "location": "westeurope",
         "copy": {"name": "vms", "count": 3}, "condition": "[parameters('deployVm')]",
         "properties": {"diagnostics": {"id": "[resourceId('Microsoft.Insights/components', 'ai')]"}}},
        {"type": "Microsoft.Resources/deployments", "name": "nested"},
    ]
    topology = import_infrastructure([arm_template(tmp_path, resources=resources)])
    messages = {f["message"] for f in topology["findings"]}
    assert "Loop (ARM `copy`, Bicep `for`): drawn once; the number of copies is not stated" in messages
    assert "Condition: drawn as if deployed" in messages
    assert "Nested deployment or Bicep module: its template is not followed" in messages
    assert "Refers to Microsoft.Insights/components ai, not in the template; no edge" in messages


def test_unknown_document_names_every_format(tmp_path):
    path = tmp_path / "x.json"
    path.write_text('{"something": 1}', encoding="utf-8")
    try:
        import_infrastructure([path])
    except ValueError as exc:
        assert "ARM template" in str(exc)
    else:
        raise AssertionError("expected a ValueError")


def test_arm_expression_parser():
    from architecture_suite import arm

    tree_ = arm.parse("resourceId('Microsoft.Network/virtualNetworks/subnets', parameters('v'), 'it''s')")
    assert arm.canonical(tree_) == (
        "resourceid('Microsoft.Network/virtualNetworks/subnets', parameters('v'), 'it''s')")
    assert arm.parse("reference(resourceId('a.b/c', 'x')).properties.subnets[0].id")[0] == "prop"
    template = arm.Template({
        "parameters": {"v": {"type": "string", "defaultValue": "[variables('w')]"},
                       "s": {"type": "secureString", "defaultValue": "hidden"}},
        "variables": {"w": "vnet", "loop": "[variables('loop')]"},
    })
    assert template.value("[parameters('v')]") == "vnet"
    assert template.value("[parameters('s')]") is None
    assert template.value("[variables('loop')]") is None  # depth limit, not a recursion error
    assert template.value("[concat('a', 'b')]") is None  # never evaluated
    assert template.value("[[literal]") == "[literal]"
    assert not arm.is_expression("[REDACTED]")
    deep = "[" + "concat(" * 200 + "'x'" + ")" * 200 + "]"
    assert template.tree(deep) is None and template.findings


# --- Codex review of stage 2 (7757373) ----------------------------------------------

VNET = {"type": "Microsoft.Network/virtualNetworks", "name": "vnet", "location": "westeurope",
        "properties": {"subnets": [{"name": "app"}, {"name": "data"}]}}


def subnet_id(name, *scope):
    args = ", ".join([*scope, "'Microsoft.Network/virtualNetworks/subnets'", "'vnet'", f"'{name}'"])
    return f"[resourceId({args})]"


def nic(subnet, name="nic"):
    return {"type": "Microsoft.Network/networkInterfaces", "name": name, "location": "westeurope",
            "properties": {"ipConfigurations": [{"properties": {"subnet": {"id": subnet}}}]}}


VM = {"type": "Microsoft.Compute/virtualMachines", "name": "vm", "location": "westeurope",
      "properties": {"networkProfile": {"networkInterfaces": [
          {"id": "[resourceId('Microsoft.Network/networkInterfaces', 'nic')]"}]}}}


def vm_hosts(plan):
    return [p["node"] for p in plan["deployment"]["placements"] if p["element"] == P + "virtualmachines-vm"]


def findings_of(path):
    return {f["message"] for f in import_infrastructure([path])["findings"]}


def test_nested_deployment_parameters_are_not_kept(tmp_path):
    resources = [{"type": "Microsoft.Resources/deployments", "name": "nested", "properties": {
        "mode": "Incremental",
        "parameters": {"dbLogin": {"value": "hunter2-not-real"}},
        "template": {"parameters": {"dbLogin": {"type": "secureString"}}}}}]
    path = arm_template(tmp_path, resources=resources)
    text = json.dumps(import_infrastructure([path]))
    assert "hunter2-not-real" not in text


def test_a_scoped_resource_id_does_not_match_a_local_resource(tmp_path):
    hub = subnet_id("app", "parameters('hubSubscription')", "'rg-hub'")
    path = arm_template(tmp_path, resources=[VNET, nic(hub), VM])
    plan, _ = drafted(path)
    assert vm_hosts(plan) != [P + "subnets-vnet-app"]
    assert any("outside the template's resource group" in m for m in findings_of(path))
    local = subnet_id("app", "subscription().subscriptionId", "resourceGroup().name")
    plan, _ = drafted(arm_template(tmp_path, resources=[VNET, nic(local), VM]))
    assert vm_hosts(plan) == [P + "subnets-vnet-app"]


def test_subscription_scoped_ids_are_findings(tmp_path):
    resource = dict(VM, properties={"policy": "[subscriptionResourceId('Microsoft.Authorization/policyDefinitions', 'p')]"})
    path = arm_template(tmp_path, resources=[resource])
    assert any("outside the template's resource group" in m for m in findings_of(path))


def test_deployment_ordering_does_not_place_a_vm(tmp_path):
    vm = dict(VM, dependsOn=[subnet_id("data")])
    plan, _ = drafted(arm_template(tmp_path, resources=[VNET, nic(subnet_id("app")), vm]))
    assert vm_hosts(plan) == [P + "subnets-vnet-app"]


def test_a_variable_member_selects_only_that_member(tmp_path):
    def edit(doc):
        doc["variables"] = {"subnets": {"app": subnet_id("app"), "data": subnet_id("data")}}

    path = arm_template(tmp_path, edit, [VNET, nic("[variables('subnets').app]"), VM])
    plan, _ = drafted(path)
    assert vm_hosts(plan) == [P + "subnets-vnet-app"]


def test_existing_resources_are_drawn_with_a_finding(tmp_path):
    def edit(doc):
        doc["languageVersion"] = "2.0"

    resources = {"hub": dict(VNET, existing=True), "nic": nic(subnet_id("app")), "vm": VM}
    path = arm_template(tmp_path, edit, resources)
    assert "Existing resource: declared elsewhere; drawn so what it holds can be placed" in findings_of(path)


def test_an_undeclared_subnet_is_a_finding_not_its_vnet(tmp_path):
    path = arm_template(tmp_path, resources=[VNET, nic(subnet_id("missing")), VM])
    topology = import_infrastructure([path])
    edges = {(e["source_id"], e["destination_id"]) for e in topology["relationships"]}
    assert (P + "networkinterfaces-nic", P + "virtualnetworks-vnet") not in edges
    assert any("not in the template" in f["message"] for f in topology["findings"])


def test_reference_resolves_a_parameter_name(tmp_path):
    def edit(doc):
        doc["parameters"]["siteName"] = {"type": "string", "defaultValue": "site"}

    resources = [
        {"type": "Microsoft.Web/sites", "name": "site", "location": "westeurope"},
        {"type": "Microsoft.Network/publicIPAddresses", "name": "pip", "location": "westeurope",
         "properties": {"dnsSettings": {"fqdn": "[reference(parameters('siteName')).defaultHostName]"}}},
    ]
    topology = import_infrastructure([arm_template(tmp_path, edit, resources)])
    assert (P + "publicipaddresses-pip", P + "sites-site") in {
        (e["source_id"], e["destination_id"]) for e in topology["relationships"]}


def test_inline_subnet_references_belong_to_the_subnet(tmp_path):
    vnet = {**VNET, "properties": {"subnets": [{"name": "app", "properties": {"natGateway": {
        "id": "[resourceId('Microsoft.Network/natGateways', 'nat')]"}}}]}}
    nat = {"type": "Microsoft.Network/natGateways", "name": "nat", "location": "westeurope"}
    topology = import_infrastructure([arm_template(tmp_path, resources=[vnet, nat])])
    edges = {(e["source_id"], e["destination_id"]) for e in topology["relationships"]}
    assert (P + "subnets-vnet-app", P + "natgateways-nat") in edges
    assert (P + "virtualnetworks-vnet", P + "natgateways-nat") not in edges


def test_a_long_accessor_chain_is_a_finding_not_a_crash(tmp_path):
    name = "[parameters('x')" + ".a" * 5000 + "]"
    resources = [{"type": "Microsoft.Network/virtualNetworks", "name": name, "location": "westeurope"}]
    topology = import_infrastructure([arm_template(tmp_path, resources=resources)])
    assert any("not parsed" in f["message"] for f in topology["findings"])


# --- Stage 3: Bicep -----------------------------------------------------------------

BICEP = INPUTS / "azure.bicep"


def bicep_file(tmp_path, text, name="main.bicep"):
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def edge_set(topology):
    return {(e["source_id"], e["destination_id"], e["kind"]) for e in topology["relationships"]}


def test_bicep_drafts_the_same_deployment_as_the_arm_template():
    bicep_plan, _ = drafted(BICEP)
    arm_plan, _ = drafted(ARM)
    # Only the file that each item cites differs.
    assert "azure-bicep" not in json.dumps(arm_plan["deployment"])
    assert json.dumps(bicep_plan["deployment"]).replace(BICEP.name, ARM.name) == json.dumps(
        arm_plan["deployment"]
    )
    assert bicep_plan["gaps"] == arm_plan["gaps"]
    bicep_ids = sorted(r["id"] for r in import_infrastructure([BICEP])["resources"])
    assert bicep_ids == sorted(r["id"] for r in import_infrastructure([ARM])["resources"])


def test_bicep_secure_parameters_and_module_params_never_leak(tmp_path):
    path = bicep_file(tmp_path, """
@secure()
param dbLogin string = 'hunter2-not-real'
resource vm 'Microsoft.Compute/virtualMachines@2024-03-01' = {
  name: 'vm'
  location: 'westeurope'
  properties: { osProfile: { customData: dbLogin } }
}
module db './db.bicep' = {
  name: 'db'
  params: { login: 'also-not-real-1' }
}
""")
    topology = import_infrastructure([path])
    text = json.dumps(topology)
    assert "hunter2-not-real" not in text and "also-not-real-1" not in text
    assert "Nested deployment or Bicep module: its template is not followed" in {
        f["message"] for f in topology["findings"]}


def test_bicep_nested_and_parent_children_take_their_parents_names(tmp_path):
    path = bicep_file(tmp_path, """
param vnetName string = 'vnet'
resource vnet 'Microsoft.Network/virtualNetworks@2023-09-01' = {
  name: vnetName
  location: 'westeurope'
  resource app 'subnets' = { name: 'app' }
}
resource data 'Microsoft.Network/virtualNetworks/subnets@2023-09-01' = {
  parent: vnet
  name: 'data'
}
resource nic 'Microsoft.Network/networkInterfaces@2023-09-01' = {
  name: 'nic'
  location: 'westeurope'
  properties: { ipConfigurations: [{ properties: { subnet: { id: vnet::app.id } } }] }
}
""")
    topology = import_infrastructure([path])
    ids = {r["id"] for r in topology["resources"]}
    assert {P + "subnets-vnet-app", P + "subnets-vnet-data"} <= ids
    edges = edge_set(topology)
    assert (P + "subnets-vnet-data", P + "virtualnetworks-vnet", "explicit-reference") in edges
    assert (P + "networkinterfaces-nic", P + "subnets-vnet-app", "explicit-reference") in edges


def test_bicep_loops_conditions_existing_scope_and_target_scope_are_findings(tmp_path):
    path = bicep_file(tmp_path, """
targetScope = 'subscription'
param deploy bool = true
resource hub 'Microsoft.Network/virtualNetworks@2023-09-01' existing = {
  name: 'hub'
  scope: resourceGroup('rg-hub')
}
resource vms 'Microsoft.Compute/virtualMachines@2024-03-01' = [for i in range(0, 3): {
  name: 'vm${i}'
  location: 'westeurope'
}]
resource maybe 'Microsoft.Compute/virtualMachines@2024-03-01' = if (deploy) {
  name: 'vm-maybe'
  location: 'westeurope'
}
""")
    messages = {f["message"] for f in import_infrastructure([path])["findings"]}
    assert "Loop (ARM `copy`, Bicep `for`): drawn once; the number of copies is not stated" in messages
    assert "Condition: drawn as if deployed" in messages
    assert "Existing resource: declared elsewhere; drawn so what it holds can be placed" in messages
    assert "Bicep line 4: `hub` sets a scope; drawn in the template's resource group" in messages
    assert "targetScope subscription: drawn as one resource group" in messages


def test_bicep_parse_error_skips_only_that_declaration(tmp_path):
    path = bicep_file(tmp_path, """
resource broken 'Microsoft.Web/sites@2023-12-01' = {
  name: 'one' 'two'
}
resource fine 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: 'kv'
  location: 'westeurope'
}
""")
    topology = import_infrastructure([path])
    assert [r["id"] for r in topology["resources"]] == [P + "vaults-kv"]
    assert "Bicep line 2: not parsed; skipped" in {f["message"] for f in topology["findings"]}


def test_bicep_expressions_translate_without_evaluation(tmp_path):
    path = bicep_file(tmp_path, r"""
param env string = 'prod'
var prefix = 'pay-${env}'
var subnetIds = {
  app: resourceId('Microsoft.Network/virtualNetworks/subnets', 'vnet', 'app')
  data: resourceId('Microsoft.Network/virtualNetworks/subnets', 'vnet', 'data')
}
resource vnet 'Microsoft.Network/virtualNetworks@2023-09-01' = {
  name: 'vnet'
  location: 'westeurope'
  properties: { subnets: [{ name: 'app' }, { name: 'data' }] }
}
resource kv 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: '${prefix}-kv'
  location: 'westeurope'
  properties: { note: 'it\'s', label: '[not an expression]' }
}
resource site 'Microsoft.Web/sites@2023-12-01' = {
  name: 'site'
  location: 'westeurope'
  properties: { keyVaultReferenceIdentity: length(env) > 2 ? kv.id : vnet.id }
}
resource nic 'Microsoft.Network/networkInterfaces@2023-09-01' = {
  name: 'nic'
  location: 'westeurope'
  properties: { ipConfigurations: [{ properties: { subnet: { id: subnetIds.app } } }] }
}
""")
    topology = import_infrastructure([path])
    [vault] = [r for r in topology["resources"] if r["type"] == "Microsoft.KeyVault/vaults"]
    assert vault["id"] == P + "vaults-pay-prod-kv"  # `${...}` joined from literal values
    assert vault["properties"]["note"] == "it's"
    # A literal starting with `[` is escaped as ARM does, so it never reads as an expression.
    assert vault["properties"]["label"] == "[[not an expression]"
    assert not [f for f in topology["findings"] if "not parsed" in f["message"]]
    edges = edge_set(topology)
    # An expression with no ARM spelling keeps the resources it names.
    assert (P + "sites-site", P + "vaults-pay-prod-kv", "explicit-reference") in edges
    assert (P + "sites-site", P + "virtualnetworks-vnet", "explicit-reference") in edges
    nic_targets = {d for s, d, _ in edges if s == P + "networkinterfaces-nic"}
    assert nic_targets == {P + "subnets-vnet-app"}


def test_bicep_size_cap(tmp_path):
    path = bicep_file(tmp_path, "// " + "x" * 2_000_001)
    try:
        import_infrastructure([path])
    except ValueError as exc:
        assert "2 MB" in str(exc.__cause__ or exc)
    else:
        raise AssertionError("expected a ValueError")


def test_bicep_variable_may_name_a_later_variable(tmp_path):
    path = bicep_file(tmp_path, """
var subnetId = ids.app
var ids = { app: resourceId('Microsoft.Network/virtualNetworks/subnets', 'vnet', 'app') }
resource vnet 'Microsoft.Network/virtualNetworks@2023-09-01' = {
  name: 'vnet'
  location: 'westeurope'
  properties: { subnets: [{ name: 'app' }] }
}
resource nic 'Microsoft.Network/networkInterfaces@2023-09-01' = {
  name: 'nic'
  location: 'westeurope'
  properties: { ipConfigurations: [{ properties: { subnet: { id: subnetId } } }] }
}
""")
    edges = edge_set(import_infrastructure([path]))
    assert (P + "networkinterfaces-nic", P + "subnets-vnet-app", "explicit-reference") in edges


# --- Codex review of stage 3 (006aa7a) ----------------------------------------------

NIC_TYPE = "Microsoft.Network/networkInterfaces@2023-09-01"


def test_bicep_unsupported_expressions_never_copy_their_text(tmp_path):
    path = bicep_file(tmp_path, """
param useImage bool = true
resource vm 'Microsoft.Compute/virtualMachines@2024-03-01' = {
  name: 'vm'
  location: 'westeurope'
  properties: {
    osProfile: useImage ? { adminUsername: 'ops', adminPassword: 'Plain-not-real-9' } : {}
  }
}
""")
    assert "Plain-not-real-9" not in json.dumps(import_infrastructure([path]))


def test_bicep_sys_secure_parameters_supply_no_default(tmp_path):
    path = bicep_file(tmp_path, """
@sys.secure()
param login string = 'sys-secure-not-real'
resource kv 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: 'kv'
  location: 'westeurope'
  properties: { note: 'user-${login}' }
}
""")
    assert "sys-secure-not-real" not in json.dumps(import_infrastructure([path]))


def test_bicep_sensitive_names_never_fold_into_other_properties(tmp_path):
    path = bicep_file(tmp_path, """
param appPassword string = 'p4ss-not-real'
var clientSecret = 'cl1ent-not-real'
resource kv 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: 'kv'
  location: 'westeurope'
  properties: { note: 'a-${appPassword}', other: 'b-${clientSecret}' }
}
""")
    text = json.dumps(import_infrastructure([path]))
    assert "p4ss-not-real" not in text and "cl1ent-not-real" not in text


VNET_BICEP = """
resource vnet 'Microsoft.Network/virtualNetworks@2023-09-01' = {
  name: 'vnet'
  location: 'westeurope'
  properties: { subnets: [{ name: 'app' }] }
}
"""


def test_bicep_comments_anywhere_do_not_change_what_is_read(tmp_path):
    path = bicep_file(tmp_path, VNET_BICEP + """
resource /* the NIC */ nic 'Microsoft.Network/networkInterfaces@2023-09-01' = {
  name: 'nic'
  location: 'westeurope'
  properties: { ipConfigurations: [{ properties: { subnet: { id: vnet.properties.subnets[/* first */ 0].id } } }] }
}
""")
    topology = import_infrastructure([path])
    assert P + "networkinterfaces-nic" in {r["id"] for r in topology["resources"]}
    assert (P + "networkinterfaces-nic", P + "subnets-vnet-app", "explicit-reference") in edge_set(topology)


def test_bicep_interpolated_names_match_in_references(tmp_path):
    path = bicep_file(tmp_path, """
param prefix string = 'pay'
resource vnet 'Microsoft.Network/virtualNetworks@2023-09-01' = {
  name: '${prefix}-vnet'
  location: 'westeurope'
  properties: { subnets: [{ name: 'app' }] }
}
resource nic 'Microsoft.Network/networkInterfaces@2023-09-01' = {
  name: 'nic'
  location: 'westeurope'
  properties: { ipConfigurations: [{ properties: { subnet: { id: vnet.properties.subnets[0].id } } }] }
}
""")
    edges = edge_set(import_infrastructure([path]))
    assert (P + "networkinterfaces-nic", P + "subnets-pay-vnet-app", "explicit-reference") in edges


def test_bicep_inline_subnet_index_keeps_array_positions(tmp_path):
    path = bicep_file(tmp_path, """
var data = { name: 'data' }
resource vnet 'Microsoft.Network/virtualNetworks@2023-09-01' = {
  name: 'vnet'
  location: 'westeurope'
  properties: { subnets: [data, { name: 'app' }] }
}
resource nic 'Microsoft.Network/networkInterfaces@2023-09-01' = {
  name: 'nic'
  location: 'westeurope'
  properties: { ipConfigurations: [{ properties: { subnet: { id: vnet.properties.subnets[0].id } } }] }
}
""")
    targets = {d for s, d, _ in edge_set(import_infrastructure([path])) if s == P + "networkinterfaces-nic"}
    assert P + "subnets-vnet-app" not in targets


def test_bicep_unsupported_expressions_keep_variable_references(tmp_path):
    path = bicep_file(tmp_path, VNET_BICEP + """
var appId = resourceId('Microsoft.Network/virtualNetworks/subnets', 'vnet', 'app')
resource nic 'Microsoft.Network/networkInterfaces@2023-09-01' = {
  name: 'nic'
  location: 'westeurope'
  properties: { ipConfigurations: [{ properties: { subnet: { id: appId ?? '' } } }] }
}
""")
    edges = edge_set(import_infrastructure([path]))
    assert (P + "networkinterfaces-nic", P + "subnets-vnet-app", "explicit-reference") in edges


def test_bicep_parent_from_a_loop_keeps_its_parent(tmp_path):
    path = bicep_file(tmp_path, """
resource vnets 'Microsoft.Network/virtualNetworks@2023-09-01' = [for i in range(0, 2): {
  name: 'vnet${i}'
  location: 'westeurope'
}]
resource app 'Microsoft.Network/virtualNetworks/subnets@2023-09-01' = {
  parent: vnets[0]
  name: 'app'
}
""")
    topology = import_infrastructure([path])
    [subnet] = [r for r in topology["resources"] if r["type"].endswith("/subnets")]
    [vnet] = [r for r in topology["resources"] if r["type"].endswith("/virtualNetworks")]
    assert (subnet["id"], vnet["id"], "explicit-reference") in edge_set(topology)


def test_bicep_bare_nested_symbol_names_its_sibling(tmp_path):
    path = bicep_file(tmp_path, """
resource app 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: 'top-level-app'
  location: 'westeurope'
}
resource vnet 'Microsoft.Network/virtualNetworks@2023-09-01' = {
  name: 'vnet'
  location: 'westeurope'
  resource app 'subnets' = { name: 'app' }
  resource data 'subnets' = {
    name: 'data'
    properties: { note: app.id }
  }
}
""")
    targets = {d for s, d, _ in edge_set(import_infrastructure([path])) if s == P + "subnets-vnet-data"}
    assert P + "subnets-vnet-app" in targets
    assert P + "vaults-top-level-app" not in targets


def test_bicep_variables_fold_through_later_literals(tmp_path):
    path = bicep_file(tmp_path, """
var vaultName = '${prefix}-kv'
var prefix = 'pay'
resource kv 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: vaultName
  location: 'westeurope'
}
""")
    assert [r["id"] for r in import_infrastructure([path])["resources"]] == [P + "vaults-pay-kv"]


def test_bicep_size_cap_counts_bytes(tmp_path):
    path = bicep_file(tmp_path, "// " + "é" * 1_100_000)  # 2.2 MB in UTF-8, 1.1M characters
    try:
        import_infrastructure([path])
    except ValueError as exc:
        assert "2 MB" in str(exc.__cause__ or exc)
    else:
        raise AssertionError("expected a ValueError")


def test_bicep_unicode_escapes_are_decoded(tmp_path):
    path = bicep_file(tmp_path, r"""
resource kv 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: 'kv\u{2D}pay'
  location: 'westeurope'
}
""")
    assert [r["id"] for r in import_infrastructure([path])["resources"]] == [P + "vaults-kv-pay"]
