"""Every card and boundary has an icon, and no icon comes from an element's name."""

from copy import deepcopy
import json
from pathlib import Path

import pytest

from architecture_suite.aws import GLYPH_NAMES, icon_available, resolve_service
from architecture_suite.cloud_signals import DECLARED_TYPES, declared_service
from architecture_suite.deployment_import import WORKLOADS
from architecture_suite.infrastructure import import_infrastructure, topology_plan
from architecture_suite.model import validate_model
from architecture_suite.overview_layout import build_cloud_scene
from architecture_suite.plan import compile_plan, lint_plan, parse_plan_document
from architecture_suite.renderers import _scene, diagram_specs
from architecture_suite.style import BOUNDARY_ICONS, element_role
from test_deployment_views import production

ROOT = Path(__file__).resolve().parents[1]
PLANS = sorted((ROOT / "examples").glob("*/plans/*architecture-plan.md"))


@pytest.mark.parametrize("path", PLANS, ids=lambda p: f"{p.parts[-3]}-{p.stem}")
def test_every_card_of_every_example_has_an_icon(path):
    model, _ = compile_plan(parse_plan_document(path.read_text(encoding="utf-8")))
    for name, view in diagram_specs(model, ["executive"]):
        if view["type"] in {"context", "container", "deployment"}:
            boxes = _scene(model, view).boxes
            bare = [b.id for b in boxes if not b.label.icon and (b.element or {}).get("type") != "group"]
            assert not bare, name


def test_the_service_decides_the_role_and_the_name_never_does():
    def role(name, service=None, technology=""):
        cloud = {"cloud": {"provider": "aws", "service": resolve_service(service)}} if service else {}
        return element_role({"name": name, "type": "container", "technology": technology, **cloud})

    assert role("Vault Key Store", "AWS KMS") == "security"
    assert role("Customer Archive Service", "AWS Lambda") == "service"
    assert role("Orders Database API", technology="Go") == "service"
    assert role("Orders", technology="PostgreSQL 16") == "database"
    assert role("Notifier", technology="Kafka consumer") == "service"


def test_boundaries_carry_their_clouds_official_icon():
    icons = {b.element["type"]: b.label.icon for b in build_cloud_scene(production()).boxes
             if b.role == "frame"}
    assert icons["account"] == "AWS-Account_32" and icons["vpc"] == "Virtual-private-cloud-VPC_32"
    # AWS draws public and private subnets; the plan does not say which one this is.
    assert icons["subnet"] == "Suite-network"
    for provider, names in BOUNDARY_ICONS.items():
        assert all(icon_available(name) for name in names.values()), provider


def test_a_plan_can_name_an_icon(plan):
    plan = deepcopy(plan)
    plan["containers"][0]["icon"] = "mobile"
    model, _ = compile_plan(plan)
    assert not validate_model(model)
    view = next(v for v in model["views"] if v["type"] == "container")
    box = next(b for b in _scene(model, view).boxes if b.element["name"] == plan["containers"][0]["name"])
    assert box.label.icon == "Suite-mobile"
    plan["containers"][0]["icon"] = "rocket"
    (finding,) = [f for f in lint_plan(plan) if f.code == "unknown-icon"]
    assert all(name in finding.message for name in GLYPH_NAMES)


def test_every_declared_type_names_a_service_with_an_icon():
    for kind, (provider, service) in DECLARED_TYPES.items():
        assert resolve_service(service, provider), kind
    # Kubernetes workloads belong to no cloud; every other workload has its service.
    assert [t for t in WORKLOADS if not declared_service(t)] == [
        t for t in WORKLOADS if t.startswith("kubernetes/")
    ]


def test_an_imported_workload_gets_its_service_icon(tmp_path):
    source = tmp_path / "plan.json"
    source.write_text(json.dumps({"planned_values": {"root_module": {"resources": [
        {"address": "aws_ecs_service.worker", "mode": "managed", "type": "aws_ecs_service",
         "name": "worker", "values": {}},
    ]}}}), encoding="utf-8")
    (container,) = topology_plan(import_infrastructure([source]))["containers"]
    assert container["aws_service"] == "Amazon Elastic Container Service"
    assert container["description"] == "aws_ecs_service" and "technology" not in container
