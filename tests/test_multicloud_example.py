"""The checked-in Quillmoor Learning example: AWS and Google Cloud in one environment."""

import importlib.util
from pathlib import Path

from architecture_suite.model import validate_model
from architecture_suite.overview_layout import build_cloud_scene
from architecture_suite.plan import compile_plan, lint_plan, parse_plan_document

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "examples/multicloud-learning/plans/architecture-plan.md"


def load_generator():
    spec = importlib.util.spec_from_file_location(
        "generate_multicloud_samples", ROOT / "tools/generate_multicloud_samples.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_checked_in_plan_is_strictly_clean_and_matches_the_generator():
    plan = parse_plan_document(PLAN.read_text(encoding="utf-8"))
    assert plan == load_generator().multicloud_plan()  # regenerate if this fails
    assert not lint_plan(plan)  # no errors and no advisories
    assert not validate_model(compile_plan(plan)[0], "container")  # no components: L1-L2


def test_one_environment_holds_an_aws_account_and_a_google_cloud_project():
    model = compile_plan(load_generator().multicloud_plan())[0]
    deployment = model["deployment"]
    assert [e["id"] for e in deployment["environments"]] == ["default"]
    nodes = {n["id"]: n for n in deployment["nodes"]}
    roots = {n["name"]: n["provider"] for n in nodes.values() if not n.get("parent_id")}
    assert roots == {"AWS Cloud": "aws", "Google Cloud": "gcp"}
    owners = {n["name"]: nodes[n["parent_id"]]["name"] for n in nodes.values()
              if n["type"] in ("account", "project")}
    assert owners == {"Quillmoor AWS account": "AWS Cloud", "quillmoor-insights": "Google Cloud"}
    assert build_cloud_scene(model).title == "Quillmoor Learning · Deployment (AWS, Google Cloud)"


def test_the_clouds_meet_only_through_the_vpn():
    model = compile_plan(load_generator().multicloud_plan())[0]
    deployment = model["deployment"]
    names = {e["id"]: e["name"] for e in model["elements"]}
    names |= {n["id"]: n["name"] for n in deployment["infrastructure_nodes"]}
    instances = {i["id"]: i for i in deployment["instances"]}
    cloud = {i["id"]: i["deployment_groups"][0] for i in instances.values()}

    def name(ref):
        return names[instances[ref]["element_id"]] if ref in instances else names[ref]

    implied = [r for r in deployment["relationships"] if r.get("linked_relationship_id")]
    callers = {name(r["source_id"]) for r in implied if r["source_id"] not in instances}
    implied = [r for r in implied if r["source_id"] in instances]
    assert callers == {"Data Analyst", "Instructor", "Learner"}
    assert all(cloud[r["source_id"]] == cloud[r["destination_id"]] for r in implied)
    assert sorted((name(r["source_id"]), name(r["destination_id"])) for r in implied) == [
        ("Activity Events", "Learning Analytics"), ("Course API", "Course Database"),
        ("Course API", "Video Library"), ("Course Web App", "Course API"),
        ("Course Web App", "Video Library"), ("Recommendation Service", "Learning Analytics"),
        ("Recommendation Service", "Recommendation Model"),
    ]
    declared = sorted((name(r["source_id"]), name(r["destination_id"]), r.get("technology"))
                      for r in deployment["relationships"] if not r.get("linked_relationship_id"))
    assert declared == [
        ("AWS VPN gateway", "Cloud VPN gateway", "IPsec"),
        ("Cloud VPN gateway", "Activity Events", "Pub/Sub API"),
        ("Cloud VPN gateway", "Internal Application Load Balancer", "gRPC"),
        ("Course API", "AWS VPN gateway", "HTTPS"),
        ("Internal Application Load Balancer", "Recommendation Service", "gRPC"),
    ]
    pubsub = next(r for r in deployment["relationships"]
                  if name(r["destination_id"]) == "Activity Events"
                  and not r.get("linked_relationship_id"))
    assert "Private Service Connect endpoint" in pubsub["description"]
