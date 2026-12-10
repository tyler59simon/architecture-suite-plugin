"""The checked-in PayStream payments example stays valid on all three clouds."""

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


@pytest.mark.parametrize("cloud", ["aws", "gcp", "azure"])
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
    # The full schema 3.0 shape: two environments, groups and infrastructure nodes. AWS has
    # a group per availability zone, Azure one per zone; Google Cloud runs everything
    # regionally, in one group.
    deployment = model["deployment"]
    assert [e["id"] for e in deployment["environments"]] == ["production", "dr"]
    production = next(e for e in deployment["environments"] if e["id"] == "production")
    assert len(production["deployment_groups"]) == (1 if cloud == "gcp" else 2)
    assert {i["role"] for i in deployment["infrastructure_nodes"]} == {
        "dns", "cdn", "waf", "load-balancer"
    }
    assert any(not r.get("linked_relationship_id") for r in deployment["relationships"])
    services = {e["cloud"]["provider"] for e in model["elements"] if e.get("cloud")}
    assert services == {cloud}


def test_all_clouds_share_one_logical_architecture():
    generator = load_generator()
    aws = generator.payments_plan("aws")
    strip = [
        {k: v for k, v in c.items() if not k.endswith("_service")} for c in aws["containers"]
    ]
    for cloud in ("gcp", "azure"):
        other = generator.payments_plan(cloud)
        for key in ("people", "external_systems", "flows"):
            assert aws[key] == other[key]
        assert strip == [
            {k: v for k, v in c.items() if not k.endswith("_service")} for c in other["containers"]
        ]
    rendered = ROOT / "examples/payments"
    for folder in ("01-system-context", "02-containers", "03-components", "04-code",
                   "05-overview", "06-deployment-production", "06-deployment-dr"):
        assert any((rendered / "aws" / folder).glob("*.png")), folder
    # The Google Cloud and Azure packages keep only what differs from AWS (see
    # tools/sample_dedupe.py).
    for cloud in ("gcp", "azure"):
        for folder in ("02-containers", "05-overview", "06-deployment-production",
                       "06-deployment-dr"):
            assert any((rendered / cloud / folder).glob("*.png")), (cloud, folder)
        for folder in ("01-system-context", "04-code"):
            assert not (rendered / cloud / folder).exists(), (cloud, folder)


@pytest.mark.browser
@pytest.mark.slow
def test_checked_in_payments_views_reproduce_byte_for_byte():
    """Golden check: rendering changes must not silently alter checked-in diagrams."""
    from architecture_suite.cli import _selected_model
    from architecture_suite.emit import render_scene_drawio, render_scene_svg
    from architecture_suite.renderers import (
        _scene,
        diagram_specs,
        evidence_references,
        render_mermaid,
        render_plantuml,
    )

    plan = parse_plan_document((PLANS / "aws-architecture-plan.md").read_text(encoding="utf-8"))
    styles = ("executive", "hierarchy")
    model = _selected_model(compile_plan(plan)[0], "all", styles)
    specs = dict(diagram_specs(model, styles, "all"))
    renderers = {
        "mmd": lambda view, scene: render_mermaid(model, view),
        "puml": lambda view, scene: render_plantuml(model, view),
        "drawio": lambda view, scene: render_scene_drawio(scene, evidence_references(model)),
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


@pytest.mark.parametrize("cloud", ["aws", "gcp", "azure"])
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
    generator = load_generator()
    zonal = {"aws": generator.ZONAL, "azure": generator.AZURE_ZONAL}.get(cloud, {})
    for (source, s_groups), (target, t_groups), implied in links:
        if implied and source in zonal and target in zonal:
            assert s_groups == t_groups, (source, target)  # never across zones
    balancer = generator.EDGE[cloud]["load-balancer"][0]
    cdn = generator.EDGE[cloud]["cdn"][0]
    # AWS runs the API, the vault and the orchestrator once per zone, Azure the vault and the
    # orchestrator (the API is on a zone-redundant Container Apps environment), Google Cloud
    # each once per region.
    zones = 1 if cloud == "gcp" else 2
    api = 2 if cloud == "aws" else 1
    assert len([1 for (s, _), (t, _), _ in links if s == balancer and t == "Payments API"]) == api
    assert len([1 for (s, _), (t, _), _ in links if s == balancer and t == "Card Vault"]) == zones
    # Every orchestrator reaches the regional fraud scorer.
    assert len([1 for (s, _), (t, _), _ in links if s == "Payment Orchestrator" and t == "Fraud Scoring"]) == zones
    if cloud in ("aws", "azure"):
        # One writer per store: the APIs use the primary in the first zone; the standby in the
        # second takes no implied link, and a node link carries the replication. On Azure only
        # PostgreSQL works this way (Managed Redis is one regional instance).
        primary, standby_node = {
            "aws": ("data-subnet-a", "data-subnet-b"),
            "azure": ("postgres-subnet-zone-1", "postgres-subnet-zone-2"),
        }[cloud]
        api_nodes = {"aws": ["app-subnet-a", "app-subnet-b"], "azure": ["apps-subnet"]}[cloud]
        stores = generator.STORES if cloud == "aws" else ("Payments Database",)
        def placed(ref):
            return names[instances[ref]["element_id"]], instances[ref]["node_id"]

        writes = sorted(
            (placed(r["source_id"]), placed(r["destination_id"]))
            for r in deployment["relationships"]
            if r["environment"] == "production" and r.get("linked_relationship_id")
            and r["destination_id"] in instances
            and names[instances[r["destination_id"]]["element_id"]] in stores
        )
        assert writes == sorted(
            (("Payments API", node), (store, primary))
            for node in api_nodes for store in stores
        )
        standby = {i["id"] for i in instances.values()
                   if names[i["element_id"]] in stores and i["node_id"] == standby_node}
        assert len(standby) == len(stores)
        assert not [r for r in deployment["relationships"]
                    if standby & {r["source_id"], r["destination_id"]}]
        node_links = [(r["source_id"], r["destination_id"]) for r in deployment["relationships"]
                      if r["source_id"] in (primary, standby_node)]
        assert node_links == [(primary, standby_node)]
    if cloud == "gcp":
        nodes = {n["id"]: n for n in deployment["nodes"] if n["environment"] == "production"}
        infra = {n["name"]: n for n in deployment["infrastructure_nodes"] if n["environment"] == "production"}

        def chain(node_id):
            path = []
            while node_id:
                path.append(nodes[node_id]["name"])
                node_id = nodes[node_id].get("parent_id")
            return path

        placed = {names[i["element_id"]]: chain(i["node_id"]) for i in instances.values()}
        # Cloud Run, Cloud SQL HA and Memorystore are one regional instance each, on the region.
        for element in ("Payments API", "Ledger Service", "Payments Database", "Idempotency Cache"):
            assert placed[element][:2] == ["europe-west1", "paystream-prod"], element
        # GKE workloads run in regional clusters, in regional subnets of the global VPC.
        assert placed["Payment Orchestrator"] == [
            "orchestrator-cluster", "app-subnet (europe-west1)", "payments-vpc", "paystream-prod", "Google Cloud"]
        assert placed["Card Vault"][:3] == ["vault-cluster", "cde-subnet (europe-west1, cardholder data)", "payments-vpc"]
        # No zones, and one write path per store.
        assert not [n for n in nodes.values() if n["type"] == "zone"]
        assert [t for (s, _), (t, _), _ in links if s == "Payments API"].count("Payments Database") == 1
        # The CDN, Cloud Armor and the global load balancer sit at project scope.
        for name in (cdn, generator.EDGE[cloud]["waf"][0], balancer):
            assert nodes[infra[name]["parent_id"]]["name"] == "paystream-prod", name
    if cloud == "azure":
        nodes = {n["id"]: n for n in deployment["nodes"] if n["environment"] == "production"}
        infra = {n["name"]: n for n in deployment["infrastructure_nodes"] if n["environment"] == "production"}
        # Subnets span zones on Azure: the AKS, cardholder-data and PostgreSQL subnets each hold
        # zones 1 and 2; the Container Apps subnet holds no zones.
        held = {}
        for node in nodes.values():
            if node["type"] == "availability-zone":
                held.setdefault(nodes[node["parent_id"]]["name"], []).append(node["name"])
        assert held == {"aks-subnet": ["zone 1", "zone 2"],
                        "cde-subnet (cardholder data)": ["zone 1", "zone 2"],
                        "postgres-subnet (delegated)": ["zone 1", "zone 2"]}
        placed = sorted((names[i["element_id"]], i["node_id"], tuple(i.get("deployment_groups", [])))
                        for i in instances.values())
        both = ("zone-1", "zone-2")
        regional = [(e, "primary-region", both) for e in generator.REGIONAL]
        assert placed == sorted([
            ("Checkout Web SDK", "browser-runtime", ()),
            ("Merchant Dashboard", "rg-paystream-prod", ()),
            ("Payments API", "apps-subnet", both), ("Ledger Service", "apps-subnet", both),
            ("Payment Orchestrator", "orchestrator-cluster-1", ("zone-1",)),
            ("Payment Orchestrator", "orchestrator-cluster-2", ("zone-2",)),
            ("Card Vault", "cde-subnet-zone-1", ("zone-1",)),
            ("Card Vault", "cde-subnet-zone-2", ("zone-2",)),
            ("Payments Database", "postgres-subnet-zone-1", both),
            ("Payments Database", "postgres-subnet-zone-2", ()),
            ("Idempotency Cache", "primary-region", both),
            *regional,
        ])
        # Front Door, its WAF policy and the DNS zone are global resources in the resource
        # group; the Application Gateway is in the VNet.
        for name in (cdn, generator.EDGE[cloud]["waf"][0], generator.EDGE[cloud]["dns"][0]):
            assert nodes[infra[name]["parent_id"]]["name"] == "rg-paystream-prod", name
        assert nodes[infra[balancer]["parent_id"]]["name"] == "payments-vnet"
        dr = {names[i["element_id"]]: i["node_id"] for i in deployment["instances"]
              if i["environment"] == "dr"}
        dr_nodes = {n["id"]: n for n in deployment["nodes"] if n["environment"] == "dr"}
        assert dr == {"Payments API": "dr-apps-subnet", "Payments Database": "dr-postgres-subnet"}
        assert [n["name"] for n in dr_nodes.values() if n["type"] == "region"] == ["westeurope"]
    # Every cloud draws the whole ingress path: DNS, CDN, WAF, load balancer, then the API.
    edge = [generator.EDGE[cloud][role][0] for role in ("dns", "cdn", "waf", "load-balancer")]
    hops = {(s, t) for (s, _), (t, _), _ in links}
    assert {(edge[0], edge[1]), (edge[1], edge[2]), (edge[2], edge[3]),
            (edge[3], "Payments API")} <= hops
    # The merchant dashboard reaches the API through the CDN, WAF and load balancer.
    assert any(s == "Merchant Dashboard" and t == cdn for (s, _), (t, _), _ in links)
