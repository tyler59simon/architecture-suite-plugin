"""Bundled Azure icons (AZ-ICONS): catalogue, name resolution, plan fields and rendering."""

import json
import re

import pytest

from architecture_suite import aws
from architecture_suite.emit import render_scene_drawio, render_scene_svg
from architecture_suite.model import validate_model
from architecture_suite.overview_layout import build_cloud_scene
from architecture_suite.plan import _infrastructure, compile_plan, errors, lint_plan, plan_provider
from architecture_suite.safety import SafetyError
from architecture_suite.style import element_label, element_visual
from test_azure import paystream


def azure_paystream() -> dict:
    plan = paystream()
    api, database = plan["containers"]
    api["azure_service"] = "Azure App Service"
    database["azure_service"] = "Azure Cosmos DB"
    vnet = plan["deployment"]["environments"][0]["nodes"][0]["children"][0]["children"][0]["children"][0]["children"][0]
    vnet["infrastructure"][0]["azure_service"] = "Application Gateway"
    return plan


def test_every_azure_icon_is_bundled_and_safe():
    entries = aws.catalog("azure")
    provenance = json.loads((aws.ASSETS / "provenance.json").read_text(encoding="utf-8"))["azure"]
    assert len(entries) == provenance["services"] == 645
    manifest = aws.verify_assets()
    assert {f"azure/{e['file']}" for e in entries.values()} == {k for k in manifest if k.startswith("azure/")}
    for key in entries:
        assert key.startswith("Azure-") and not key.startswith("Azure-Azure-")
        assert aws.icon_provider(key) == "azure" and aws.icon_available(key)
        assert aws.icon_bytes(key) == aws.icon_bytes(key, "azure")
        assert entries[key]["service_id"] == aws.azure_key(entries[key]["label"])
    assert aws.azure_key("Microsoft Azure Cosmos DB") == "cosmosdb"


@pytest.mark.parametrize(
    "name, key",
    [
        ("Azure Kubernetes Service", "Azure-Kubernetes-Services"),
        ("AKS", "Azure-Kubernetes-Services"),
        ("App Service", "Azure-App-Services"),
        ("Azure Functions", "Azure-Function-Apps"),
        ("Azure Cosmos DB", "Azure-Cosmos-DB"),
        ("azure-cosmos-db", "Azure-Cosmos-DB"),
        ("Key Vault", "Azure-Key-Vaults"),
        ("Azure Front Door", "Azure-Front-Door-and-CDN-Profiles"),
        ("Application Gateway", "Azure-Application-Gateways"),
        ("Azure DNS", "Azure-DNS-Zones"),
        ("Azure Cache for Redis", "Azure-Cache-Redis"),
        ("Service Bus", "Azure-Service-Bus"),
        ("Azure Database for PostgreSQL", "Azure-Database-PostgreSQL-Server"),
        ("Data Factory", "Azure-Data-Factories"),
        ("Azure Static Web Apps", "Azure-Static-Apps"),
        ("Azure Static Web App", "Azure-Static-Apps"),  # aliases apply to the singular too
        # Two icons share a service id; the official name picks its own drawing.
        ("Azure Load Testing", "Azure-Load-Testing-0695ec94"),
        ("Load Testing", "Azure-Load-Testing"),
        ("Multifactor Authentication", "Azure-Multifactor-Authentication"),
        ("Multi-Factor Authentication", "Azure-Multi-Factor-Authentication"),
        ("Microsoft Entra ID", None),  # V25 has no plain Entra ID icon
        ("Amazon ECS", None),
    ],
)
def test_azure_names_resolve_to_catalogue_keys(name, key):
    assert aws.resolve_service(name, "azure") == key


def test_cloud_profile_stays_aws_or_gcp_until_azure_signals():
    with pytest.raises(ValueError, match="none, aws or gcp"):
        aws.normalize_cloud_profile("azure")


def test_azure_services_compile_validate_and_label():
    plan = azure_paystream()
    assert not errors(lint_plan(plan))
    assert plan_provider(plan) == "azure"
    model, _ = compile_plan(plan)
    assert validate_model(model, "container") == []
    clouds = {e["name"]: e.get("cloud") for e in model["elements"]}
    assert clouds["Payments API"] == {"provider": "azure", "service": "Azure-App-Services"}
    assert clouds["Payments Database"] == {"provider": "azure", "service": "Azure-Cosmos-DB"}
    gateway = next(i for i in model["deployment"]["infrastructure_nodes"] if i["name"] == "Application Gateway")
    assert gateway["cloud"] == {"provider": "azure", "service": "Azure-Application-Gateways"}
    database = next(e for e in model["elements"] if e["name"] == "Payments Database")
    assert element_label(database).icon == "Azure-Cosmos-DB"


def test_unknown_and_misplaced_azure_services_are_reported():
    plan = azure_paystream()
    plan["containers"][0]["azure_service"] = "Not A Service"
    vnet_infra = plan["deployment"]["environments"][0]["nodes"][0]["children"][0]["children"][0]["children"][0]["children"][0]["infrastructure"][0]
    vnet_infra["azure_service"] = "Nope"
    findings = [f for f in lint_plan(plan) if f.code == "unknown-azure-service"]
    assert {f.message for f in findings} == {"No matching official Azure service"}
    assert len(findings) == 2
    plan = azure_paystream()
    del plan["containers"][0]["azure_service"]
    plan["containers"][0]["aws_service"] = "Amazon ECS"
    (finding,) = [f for f in lint_plan(plan) if f.code == "provider-service"]
    assert finding.message.startswith("Uses an AWS service but is placed in Azure")


def test_an_azure_service_on_infrastructure_alone_sets_the_provider():
    plan = azure_paystream()
    for container in plan["containers"]:
        del container["azure_service"]
    del plan["deployment"]["environments"][0]["nodes"][0]["provider"]
    assert plan_provider(plan) == "azure"
    model, _ = compile_plan(plan)
    assert validate_model(model, "container") == []
    roots = [n for n in model["deployment"]["nodes"] if n["type"] == "cloud"]
    assert [(n["name"], n["provider"]) for n in roots] == [("Microsoft Azure", "azure")]


def test_the_first_named_provider_wins_on_infrastructure():
    entry = {"name": "Gateway", "role": "load-balancer", "aws_service": "Elastic Load Balancing",
             "gcp_service": "Cloud Load Balancing", "azure_service": "Application Gateway"}
    assert _infrastructure(entry, "gw", "default", "vnet")["cloud"]["provider"] == "aws"
    del entry["aws_service"]
    assert _infrastructure(entry, "gw", "default", "vnet")["cloud"]["provider"] == "gcp"


@pytest.mark.parametrize("provider", ["aws", "gcp", "azure"])
@pytest.mark.parametrize("value", [False, None, 0, []])
def test_a_service_field_that_is_not_a_name_fails_lint(provider, value):
    plan = azure_paystream()
    del plan["containers"][0]["azure_service"]
    plan["containers"][0][f"{provider}_service"] = value
    assert f"unknown-{provider}-service" in {f.code for f in errors(lint_plan(plan))}


def test_storage_account_shape_comes_from_the_azure_service_only():
    def kind(name, cloud):
        visual = element_visual({"name": name, "type": "container", "cloud": cloud})
        return visual.kind if visual else None

    assert kind("Storage Account Inventory API", {"provider": "aws", "service": "Elastic-Container-Service"}) is None
    assert kind("Files", {"provider": "azure", "service": "Azure-Storage-Accounts"}) == "storage"


def test_model_rejects_a_service_outside_the_azure_catalogue():
    model, _ = compile_plan(azure_paystream())
    next(e for e in model["elements"] if e.get("cloud"))["cloud"]["service"] = "AWS-Lambda"
    findings = [f for f in validate_model(model) if f["code"] == "azure-service"]
    assert findings and findings[0]["message"] == "Invalid Azure service metadata"


def test_a_tampered_azure_icon_is_rejected(tmp_path, monkeypatch):
    monkeypatch.setattr(aws, "ASSETS", tmp_path)
    (tmp_path / "azure").mkdir()
    (tmp_path / "azure/icon.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg"/>')
    (tmp_path / "azure-catalog.json").write_text(json.dumps({"Azure-Icon": {"file": "icon.svg"}}))
    (tmp_path / "manifest.json").write_text(json.dumps({"azure/icon.svg": "wrong"}))
    with pytest.raises(SafetyError, match="Azure icon checksum"):
        aws.icon_bytes("Azure-Icon")


@pytest.mark.browser
@pytest.mark.slow
def test_azure_icons_are_drawn_in_svg_and_drawio():
    model, _ = compile_plan(azure_paystream())
    scene = build_cloud_scene(model, environment="production")
    icons = {b.label.icon for b in scene.boxes if b.label and b.label.icon}
    assert {"Azure-App-Services", "Azure-Cosmos-DB", "Azure-Application-Gateways"} <= icons
    svg = render_scene_svg(scene)
    assert svg.count("data:image/svg+xml;base64,") >= 3
    assert not re.search(r'href="(?!data:)', svg)
    assert "shape=image" in render_scene_drawio(scene)
