"""The checked-in Fernway Markets example: AWS and an on-premises store in one environment."""

import importlib.util
from pathlib import Path

from architecture_suite.model import validate_model
from architecture_suite.overview_layout import build_cloud_scene
from architecture_suite.plan import compile_plan, lint_plan, parse_plan_document

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "examples/hybrid-retail/plans/architecture-plan.md"


def load_generator():
    spec = importlib.util.spec_from_file_location(
        "generate_hybrid_samples", ROOT / "tools/generate_hybrid_samples.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_checked_in_plan_is_strictly_clean_and_matches_the_generator():
    plan = parse_plan_document(PLAN.read_text(encoding="utf-8"))
    assert plan == load_generator().hybrid_plan()  # regenerate if this fails
    assert not lint_plan(plan)  # no errors and no advisories
    assert not validate_model(compile_plan(plan)[0], "container")  # no components: L1-L2


def test_one_environment_holds_aws_and_an_on_premises_store():
    model = compile_plan(load_generator().hybrid_plan())[0]
    deployment = model["deployment"]
    assert [e["id"] for e in deployment["environments"]] == ["default"]
    roots = {n["name"]: n for n in deployment["nodes"] if not n.get("parent_id")}
    assert {name: n["type"] for name, n in roots.items()} == {
        "AWS Cloud": "cloud", "Fernway store": "off-cloud"
    }
    nodes = {n["id"]: n for n in deployment["nodes"]}
    terminal = next(n for n in nodes.values() if n["name"] == "POS terminal")
    assert (terminal["type"], nodes[terminal["parent_id"]]["name"]) == ("device", "Fernway store")
    scene = build_cloud_scene(model)
    assert scene.title == "Fernway Markets · Deployment (AWS, on-premises)"
    frames = {b.element["name"]: b.label.plain() for b in scene.boxes if b.role == "frame"}
    assert frames["Fernway store"] == "Fernway store\n1..400 instances"
    assert frames["POS terminal"] == "POS terminal\n4 instances"


def test_the_store_reaches_aws_only_through_the_vpn():
    model = compile_plan(load_generator().hybrid_plan())[0]
    deployment = model["deployment"]
    names = {e["id"]: e["name"] for e in model["elements"]}
    names |= {n["id"]: n["name"] for n in deployment["infrastructure_nodes"]}
    instances = {i["id"]: i for i in deployment["instances"]}
    site = {i["id"]: i["deployment_groups"][0] for i in instances.values()}

    def name(ref):
        return names[instances[ref]["element_id"]] if ref in instances else names[ref]

    implied = [r for r in deployment["relationships"] if r.get("linked_relationship_id")]
    callers = {name(r["source_id"]) for r in implied if r["source_id"] not in instances}
    implied = [r for r in implied if r["source_id"] in instances]
    assert callers == {"Cashier", "Merchandiser"}
    assert all(site[r["source_id"]] == site[r["destination_id"]] for r in implied)
    assert sorted((name(r["source_id"]), name(r["destination_id"])) for r in implied) == [
        ("Back Office Web", "Catalog Service"), ("POS App", "Store Hub"),
        ("Sales API", "Catalog Service"), ("Sales API", "Sales Database"),
        ("Store Hub", "Store Database"),
    ]
    declared = [(name(r["source_id"]), name(r["destination_id"]))
                for r in deployment["relationships"] if not r.get("linked_relationship_id")]
    assert declared == [("AWS VPN gateway", "Sales API"), ("Store Hub", "Store router"),
                        ("Store router", "AWS VPN gateway")]
