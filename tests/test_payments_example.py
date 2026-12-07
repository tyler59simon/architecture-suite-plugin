"""The checked-in PayStream payments example stays valid on both clouds."""

import importlib.util
from pathlib import Path

import pytest

from architecture_suite.model import validate_model
from architecture_suite.plan import compile_plan, lint_plan, parse_plan_document

ROOT = Path(__file__).resolve().parents[1]
PLANS = ROOT / "examples/payments/plans"


def load_generator():
    spec = importlib.util.spec_from_file_location(
        "generate_payments_samples", ROOT / "tools/generate_payments_samples.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("cloud", ["aws", "gcp"])
def test_checked_in_plan_is_strictly_clean_and_matches_the_generator(cloud):
    text = (PLANS / f"{cloud}-architecture-plan.md").read_text(encoding="utf-8")
    plan = parse_plan_document(text)
    assert plan == load_generator().payments_plan(cloud)  # regenerate if this fails
    assert not lint_plan(plan)  # no errors and no advisories
    model = compile_plan(plan)[0]
    assert not validate_model(model)
    levels = {v["type"] for v in model["views"]}
    assert {"context", "container", "component", "code"} <= levels
    roots = [n for n in model["deployment"]["nodes"] if n["type"] == "cloud"]
    assert {n["provider"] for n in roots} == {cloud}
    # The full schema 3.0 shape: two environments, zonal groups and infrastructure nodes.
    deployment = model["deployment"]
    assert [e["id"] for e in deployment["environments"]] == ["production", "dr"]
    production = next(e for e in deployment["environments"] if e["id"] == "production")
    assert len(production["deployment_groups"]) == 2
    assert {i["role"] for i in deployment["infrastructure_nodes"]} == {
        "dns", "cdn", "waf", "load-balancer"
    }
    assert any(not r.get("linked_relationship_id") for r in deployment["relationships"])
    services = {e["cloud"]["provider"] for e in model["elements"] if e.get("cloud")}
    assert services == {cloud}


def test_both_clouds_share_one_logical_architecture():
    generator = load_generator()
    aws, gcp = generator.payments_plan("aws"), generator.payments_plan("gcp")
    for key in ("people", "external_systems", "flows"):
        assert aws[key] == gcp[key]
    strip = [
        {k: v for k, v in c.items() if not k.endswith("_service")} for c in aws["containers"]
    ]
    assert strip == [
        {k: v for k, v in c.items() if not k.endswith("_service")} for c in gcp["containers"]
    ]
    rendered = ROOT / "examples/payments"
    for folder in ("01-system-context", "02-containers", "03-components", "04-code",
                   "05-overview", "06-deployment-production", "06-deployment-dr"):
        assert any((rendered / "aws" / folder).glob("*.png")), folder
    # The Google Cloud package keeps only what differs from AWS (see tools/sample_dedupe.py).
    for folder in ("02-containers", "05-overview", "06-deployment-production", "06-deployment-dr"):
        assert any((rendered / "gcp" / folder).glob("*.png")), folder
    for folder in ("01-system-context", "04-code"):
        assert not (rendered / "gcp" / folder).exists(), folder


@pytest.mark.browser
@pytest.mark.slow
def test_checked_in_payments_views_reproduce_byte_for_byte():
    """Golden check: rendering changes must not silently alter checked-in diagrams."""
    from architecture_suite.cli import _selected_model
    from architecture_suite.emit import render_scene_drawio, render_scene_svg
    from architecture_suite.renderers import _scene, diagram_specs, render_mermaid, render_plantuml

    plan = parse_plan_document((PLANS / "aws-architecture-plan.md").read_text(encoding="utf-8"))
    styles = ("executive", "hierarchy")
    model = _selected_model(compile_plan(plan)[0], "all", styles)
    specs = dict(diagram_specs(model, styles, "all"))
    renderers = {
        "mmd": lambda view, scene: render_mermaid(model, view),
        "puml": lambda view, scene: render_plantuml(model, view),
        "drawio": lambda view, scene: render_scene_drawio(scene),
        "svg": lambda view, scene: render_scene_svg(scene),
    }
    for base in (
        "02-containers/containers",
        "05-overview/overview-executive",
        "06-deployment-production/deployment-production",
        "06-deployment-dr/deployment-dr",
    ):
        view = specs[base]
        scene = _scene(model, view)
        for ext, render in renderers.items():
            expected = (ROOT / "examples/payments/aws" / f"{base}.{ext}").read_text(
                encoding="utf-8"
            )
            assert render(view, scene).replace("\r\n", "\n") == expected.replace(
                "\r\n", "\n"
            ), f"{base}.{ext} differs from the checked-in example"


@pytest.mark.parametrize("cloud", ["aws", "gcp"])
def test_production_links_stay_in_their_zone_and_reach_shared_services(cloud):
    model = compile_plan(load_generator().payments_plan(cloud))[0]
    deployment = model["deployment"]
    names = {e["id"]: e["name"] for e in model["elements"]}
    names |= {n["id"]: n["name"] for n in deployment["infrastructure_nodes"]}
    instances = {i["id"]: i for i in deployment["instances"] if i["environment"] == "production"}

    def end(ref):
        i = instances.get(ref)
        return (names[i["element_id"]], tuple(i.get("deployment_groups", []))) if i else (names.get(ref, ref), ())

    links = [
        (end(r["source_id"]), end(r["destination_id"]), bool(r.get("linked_relationship_id")))
        for r in deployment["relationships"]
        if r["environment"] == "production"
    ]
    zonal = load_generator().ZONAL[cloud]
    for (source, s_groups), (target, t_groups), implied in links:
        if implied and source in zonal and target in zonal:
            assert s_groups == t_groups, (source, target)  # never across zones
    balancer = load_generator().EDGE[cloud]["vpc"][0][0]
    cdn = load_generator().EDGE[cloud]["account"][1][0]
    # AWS runs the API, the vault and the orchestrator once per zone; Google Cloud once per region.
    copies = 2 if cloud == "aws" else 1
    assert len([1 for (s, _), (t, _), _ in links if s == balancer and t == "Payments API"]) == copies
    assert len([1 for (s, _), (t, _), _ in links if s == balancer and t == "Card Vault"]) == copies
    # Every orchestrator reaches the regional fraud scorer.
    assert len([1 for (s, _), (t, _), _ in links if s == "Payment Orchestrator" and t == "Fraud Scoring"]) == copies
    if cloud == "gcp":
        # The regional API reaches the Cloud SQL instance in each zone.
        api_to_db = [t_groups for (s, _), (t, t_groups), _ in links
                     if s == "Payments API" and t == "Payments Database"]
        assert sorted(api_to_db) == [("zone-b",), ("zone-c",)]
        # Only Cloud SQL and Memorystore sit in a zone; subnets and clusters are regional.
        nodes = {n["id"]: n for n in deployment["nodes"] if n["environment"] == "production"}
        zones = {i for i, n in nodes.items() if n["type"] == "zone"}
        assert {nodes[i]["type"] for i, n in nodes.items() if n.get("parent_id") in zones} == set()
        in_zone = {names[i["element_id"]] for i in instances.values() if i["node_id"] in zones}
        assert in_zone == {"Payments Database", "Idempotency Cache"}
    # The merchant dashboard reaches the API through the CDN, WAF and load balancer.
    assert any(s == "Merchant Dashboard" and t == cdn for (s, _), (t, _), _ in links)
