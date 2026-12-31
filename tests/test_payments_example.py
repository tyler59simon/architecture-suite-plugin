"""The checked-in Wrenfield Business Banking example stays valid on all three clouds."""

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
    # Two environments: both regions as one deployment group each, then the second region alone.
    deployment = model["deployment"]
    first, second = load_generator().REGIONS[cloud]
    assert {e["id"]: e["deployment_groups"] for e in deployment["environments"]} == {
        "production": [first, second], "region-failover": [second]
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
                   "05-overview", "06-deployment-production",
                   "06-deployment-region-failover"):
        assert any((rendered / "aws" / folder).glob("*.png")), folder
    # The Google Cloud and Azure packages keep only what differs from AWS (see
    # tools/sample_dedupe.py).
    for cloud in ("gcp", "azure"):
        for folder in ("02-containers", "05-overview", "06-deployment-production",
                       "06-deployment-region-failover"):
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
        "06-deployment-region-failover/deployment-region-failover",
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


def test_published_readme_pictures_exist():
    """The 2.1.0 README on GitHub and PyPI loads these four pictures from the main branch."""
    for picture in ("01-system-context/system-context", "02-containers/containers",
                    "05-overview/overview-executive",
                    "06-deployment-production/deployment-production"):
        assert (ROOT / "examples/payments/aws" / f"{picture}.png").is_file(), picture


def placed(cloud, environment):
    """(instances as (element, system, region or None, groups), links as (source, target)) of an
    environment, where each end is (element or node name, system, region or None)."""
    generator = load_generator()
    model = compile_plan(generator.payments_plan(cloud))[0]
    deployment = model["deployment"]
    nodes = {n["id"]: n for n in deployment["nodes"]}
    names = {e["id"]: e["name"] for e in model["elements"]}

    def where(node_id):
        """The system and the region (None above the regions) that hold a node."""
        region = system = None
        while node_id:
            node = nodes[node_id]
            if node["type"] == "region":
                region = node["name"].split(" ")[0]
            if node["type"] in ("project", "account", "subscription"):
                system = next(key for key in generator.SYSTEMS if key in node["name"])
            node_id = node.get("parent_id")
        return system, region

    ends = {i["id"]: (names[i["element_id"]], *where(i["node_id"])) for i in deployment["instances"]}
    ends |= {i["id"]: (i["name"], *where(i["parent_id"])) for i in deployment["infrastructure_nodes"]}
    ends |= {n: ("node", *where(n)) for n in nodes}
    instances = [(*ends[i["id"]], tuple(i.get("deployment_groups", [])))
                 for i in deployment["instances"] if i["environment"] == environment]
    links = [tuple(ends.get(r[key], (names.get(r[key]), None, None))
                   for key in ("source_id", "destination_id"))
             for r in deployment["relationships"] if r["environment"] == environment]
    return instances, links


@pytest.mark.parametrize("cloud", ["aws", "gcp", "azure"])
def test_production_runs_two_systems_in_two_regions(cloud):
    generator = load_generator()
    first, second = generator.REGIONS[cloud]
    instances, links = placed(cloud, "production")
    for key, system in generator.SYSTEMS.items():
        for service in system["services"]:
            assert sorted(i for i in instances if i[0] == service) == sorted(
                (service, key, region, (region,)) for region in (first, second)), service
        for element in system["messaging"]:  # global on Google Cloud, regional elsewhere
            expected = ([(element, key, None, (first, second))] if cloud == "gcp" else
                        [(element, key, region, (region,)) for region in (first, second)])
            assert sorted(i for i in instances if i[0] == element) == sorted(expected), element
    # One job sends the ACH files, and one database takes the writes of both regions. The
    # standby has no group and no flow; a link between the regions is its replication.
    assert [i[2] for i in instances if i[0] == "ACH Batch Job"] == [first]
    database = {i[2]: i[3] for i in instances if i[0] == "Disbursement Database"}
    assert database == {first: (first, second), second: ()}
    writes = {source for source, target in links if target[0] == "Disbursement Database"}
    assert {target[2] for _, target in links if target[0] == "Disbursement Database"} == {first}
    assert {source[2] for source in writes if source[0] == "Disbursement API"} == {first, second}
    replication = [(s[1:], t[1:]) for s, t in links if s[0] == t[0] == "node"]
    assert replication == [(("disbursements", first), ("disbursements", second))]


@pytest.mark.parametrize("cloud", ["aws", "gcp", "azure"])
def test_only_events_cross_the_systems_and_only_database_writes_cross_the_regions(cloud):
    _, links = placed(cloud, "production")
    inside = [(s, t) for s, t in links if s[1] and t[1]]
    assert {(s[0], t[0]) for s, t in inside if s[1] != t[1]} == {
        ("Disbursement Events", "Alert Intake")
    }
    assert {t[0] for s, t in inside if s[2] and t[2] and s[2] != t[2]} == {
        "Disbursement Database", "node"
    }


# Every link inside the two systems that one region needs, from the entry to the last store.
REGION_LINKS = {
    ("Payments entry", "Disbursement Portal"), ("Disbursement Portal", "Payments entry"),
    ("Payments entry", "Disbursement API"), ("Disbursement API", "Disbursement Database"),
    ("Disbursement API", "Disbursement Events"), ("Disbursement Events", "Release Queue"),
    ("Release Queue", "Payment Router"), ("Payment Router", "Disbursement Database"),
    ("Disbursement Events", "Alert Intake"), ("Alert Intake", "Alert Processor"),
    ("Alert Processor", "Alert Store"), ("Alert Processor", "Alert Queue"),
    ("Alert Queue", "Notification Sender"), ("Notification Sender", "Alert Store"),
    ("Alerts entry", "Alert Center"), ("Alert Center", "Alerts entry"),
    ("Alerts entry", "Alert API"), ("Alert API", "Alert Store"),
}
FIRST_REGION_LINKS = {("ACH Batch Job", "Disbursement Database"), ("ACH Batch Job", "ACH File Store")}
ARRIVALS = {
    ("Payment Preparer", "Payments entry"), ("Payment Approver", "Payments entry"),
    ("Payment Operations", "Payments entry"), ("Banking Customer", "Alerts entry"),
    ("ACH window closes", "ACH Batch Job"), ("Core Banking System", "Alert Intake"),
}


@pytest.mark.parametrize("cloud", ["aws", "gcp", "azure"])
@pytest.mark.parametrize("environment", ["production", "region-failover"])
def test_every_region_has_the_whole_path_and_nothing_else(cloud, environment):
    """The exact links into and inside the systems, each with the region of both ends."""
    generator = load_generator()
    regions = generator.REGIONS[cloud][0 if environment == "production" else 1:]
    instances, links = placed(cloud, environment)
    above = {i[0] for i in instances if i[2] is None}  # drawn once, above the regions
    edge = generator.EDGE[cloud][0]

    def end(name, region):
        if name.endswith(" entry"):
            return name.replace("entry", edge), None
        if name in above:
            return name, None
        return name, regions[0] if name == "Disbursement Database" else region

    expected = {(end(a, region), end(b, region)) for region in regions for a, b in REGION_LINKS}
    expected |= {(end(a, regions[0]), end(b, regions[0])) for a, b in FIRST_REGION_LINKS}
    expected |= {((a, None), end(b, region)) for a, b in ARRIVALS
                 for region in (regions[:1] if b == "ACH Batch Job" else regions)}
    actual = {((s[0], s[2]), (t[0], t[2])) for s, t in links if t[1] and t[0] != "node"}
    assert actual == expected


@pytest.mark.parametrize("cloud", ["aws", "gcp", "azure"])
def test_failover_keeps_every_container_without_the_first_region(cloud):
    generator = load_generator()
    first, second = generator.REGIONS[cloud]
    instances, _ = placed(cloud, "region-failover")
    assert sorted(i[0] for i in instances) == sorted(c[0] for c in generator.CONTAINERS)
    assert {i[2] for i in instances} == {None, second}
    assert [i[2:] for i in instances if i[0] == "Disbursement Database"] == [(second, (second,))]
