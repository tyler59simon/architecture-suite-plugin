from copy import deepcopy
import json
import pytest
from architecture_suite.cli import main
from architecture_suite.plan import compile_plan, render_plan
from architecture_suite.review import render_review_markdown, review_exit_code, review_plan


def codes(review):
    return {f["code"] for f in review["findings"]}


def find(review, code):
    return [f for f in review["findings"] if f["code"] == code]


def test_complete_plan_is_ready_at_every_level(plan):
    review = review_plan(plan)
    assert review["ok"] and review["max_level"] == "code"
    assert review["ready_levels"] == ["system", "container", "component", "code", "deployment"]
    assert review["coverage"]["elements_with_evidence_percent"] == 100
    assert review["coverage"]["flows_with_evidence_percent"] == 100
    assert review["claim_status"]["unstated"] == review["coverage"]["elements"] + len(plan["flows"])
    assert not codes(review) & {
        "no-people",
        "isolated-element",
        "unplaced-container",
        "placeholder",
    }
    assert review_exit_code(review) == 0
    assert review_exit_code(review, strict=True) == (1 if review["findings"] else 0)


def test_lint_errors_block_every_level(plan):
    plan["flows"][0]["to"] = "Nowhere"
    review = review_plan(plan)
    assert not review["ok"] and review["max_level"] is None
    assert {v["status"] for v in review["levels"].values()} == {"blocked"}
    assert "unknown-endpoint" in codes(review) and review_exit_code(review) == 1
    assert "## Coverage" not in render_review_markdown(review)


def test_container_only_plan_reports_the_evidenced_prefix(plan):
    for container in plan["containers"]:
        container.pop("components", None)
    plan.pop("deployment")
    plan["flows"] = [
        f
        for f in plan["flows"]
        if {f["from"], f["to"]}
        <= {"Customer", "Payment Provider"} | {c["name"] for c in plan["containers"]}
    ]
    review = review_plan(plan)
    assert review["max_level"] == "container" and "deployment" not in review["levels"]
    assert review["levels"]["component"]["status"] == "blocked"
    assert review["levels"]["component"]["reasons"]


def test_publish_handles_the_empty_placements_that_review_blocks(plan, tmp_path, capsys):
    plan["deployment"]["placements"] = []
    plan["deployment"].pop("links")
    reasons = review_plan(plan)["levels"]["deployment"]["reasons"]
    assert reasons == ["deployment has no instances"]
    source = tmp_path / "plan.md"
    source.write_text(render_plan(plan), encoding="utf-8")
    argv = ["plan-render", "--plan", str(source), "--output", str(tmp_path / "out")]
    # Asked for directly, the deployment is refused with the review's reason.
    assert main(argv + ["--level", "deployment", "--dry-run"]) == 3
    assert reasons[0] in capsys.readouterr().err
    # Under all, it is skipped like a missing level and no deployment file is planned.
    assert main(argv + ["--level", "all", "--dry-run"]) == 0
    summary = json.loads(capsys.readouterr().out)
    assert "deployment" in summary["levels_skipped"]
    assert not any("deployment" in f for f in summary["files"])


def environments_plan(plan):
    """Production runs every container, DR only the API, Staging nothing."""
    shorthand = plan.pop("deployment")

    def env(name, prefix, placements):
        nodes = [{"id": f"{prefix}-account", "name": f"{name} account", "type": "account",
                  "provider": "aws"}]
        return {"name": name, "nodes": nodes, "evidence": "main.tf",
                "placements": [{"element": p["element"], "node": f"{prefix}-account"}
                               for p in placements]}

    placements = shorthand["placements"]
    plan["deployment"] = {"environments": [
        env("Production", "prod", placements),
        env("DR", "dr", [p for p in placements if p["element"] == "API"]),
        env("Staging", "stage", []),
    ]}
    return plan


def test_unplaced_container_names_the_environments_it_is_missing_from(plan):
    environments_plan(plan)
    production = plan["deployment"]["environments"][0]
    production["placements"] = [p for p in production["placements"] if p["element"] != "Worker"]
    review = review_plan(plan)
    assert review["ok"], [f for f in review["findings"] if f["severity"] == "error"]
    deployment = review["levels"]["deployment"]
    assert deployment["status"] == "ready"
    assert deployment["reasons"] == [
        "environment 'Staging' has no instances, so its view is not drawn"
    ]
    unplaced = [(f["where"], f["message"], f["question"]) for f in find(review, "unplaced-container")]
    # One advisory per container; Staging has no instances at all, so only DR is named.
    assert sorted(unplaced) == sorted(
        [("Worker", "Container has no deployment instance",
          "Where does 'Worker' run (account or project, region, network)?")]
        + [(name, "Container has no instance in: DR",
            f"Where does {name!r} run in DR, or does it not run there?")
           for name in {p["element"] for p in production["placements"]} - {"API"}]
    )


def test_publish_skips_an_environment_with_no_instances(plan, tmp_path, capsys):
    source = tmp_path / "plan.md"
    source.write_text(render_plan(environments_plan(plan)), encoding="utf-8")
    argv = ["plan-render", "--plan", str(source), "--output", str(tmp_path / "out"), "--dry-run"]
    for level in ("deployment", "all"):
        assert main(argv + ["--level", level]) == 0
        summary = json.loads(capsys.readouterr().out)
        folders = {f.split("/")[0] for f in summary["files"] if f.startswith("06-")}
        assert folders == {"06-deployment-production", "06-deployment-dr"}
        assert "deployment-staging" in summary["levels_skipped"]
        assert "deployment" not in summary["levels_skipped"]


def test_default_and_named_environments_publish_alike_from_plan_and_model(plan, tmp_path, capsys):
    environments_plan(plan)
    plan["deployment"]["environments"][0]["id"] = "default"  # Production is the default
    source, model = tmp_path / "plan.md", tmp_path / "model.json"
    source.write_text(render_plan(plan), encoding="utf-8")
    model.write_text(json.dumps(compile_plan(plan)[0]), encoding="utf-8")
    out = ["--output", str(tmp_path / "out"), "--dry-run"]
    for command in (["plan-render", "--plan", str(source)], ["render", "--model", str(model)]):
        for level in ("all", "deployment"):
            assert main(command + out + ["--level", level]) == 0
            summary = json.loads(capsys.readouterr().out)
            folders = {f.split("/")[0] for f in summary["files"] if f.startswith("06-")}
            assert folders == {"06-deployment", "06-deployment-dr"}
            assert [s for s in summary["levels_skipped"] if s.startswith("deployment")] == [
                "deployment-staging"
            ]


def test_render_from_a_model_with_no_instances_names_the_model(model, tmp_path, capsys):
    model["deployment"]["instances"] = []
    model["deployment"]["relationships"] = []
    source = tmp_path / "model.json"
    source.write_text(json.dumps(model), encoding="utf-8")
    argv = ["render", "--model", str(source), "--output", str(tmp_path / "out"), "--dry-run"]
    assert main(argv + ["--level", "deployment"]) == 3
    assert "or instances to the model" in capsys.readouterr().err


def mutate_people(p):
    p["people"] = []
    p["deployment"]["links"] = p["deployment"]["links"][1:]
    p["flows"] = [f for f in p["flows"] if "Customer" not in (f["from"], f["to"])]


def mutate_externals(p):
    p["external_systems"] = []
    p["flows"] = [f for f in p["flows"] if "Payment Provider" not in (f["from"], f["to"])]


def mutate_isolated(p):
    p["people"].append(
        {"name": "Auditor", "description": "Reviews monthly order reports", "evidence": "brief"}
    )


def mutate_technology(p):
    p["containers"][0].pop("technology")


def mutate_observed(p):
    p["containers"][0]["status"] = "observed"
    p["containers"][0].pop("evidence")


def mutate_observed_flow(p):
    p["flows"][0]["status"] = "observed"
    p["flows"][0].pop("evidence")


def mutate_thin(p):
    p["containers"][0]["description"] = p["containers"][0]["name"]


def mutate_placeholder(p):
    p["containers"][0]["technology"] = "Unspecified"
    p["system"]["scope"] = "Replace with the ownership boundary"


def mutate_unplaced(p):
    p["deployment"].pop("links")
    p["deployment"]["placements"] = [
        x for x in p["deployment"]["placements"] if x.get("element") != p["containers"][0]["name"]
    ]


def mutate_crowded(p):
    for i in range(36):
        p["people"].append(
            {"name": f"Person {i}", "description": "Uses the ordering system", "evidence": "brief"}
        )
        p["flows"].append(
            {
                "from": f"Person {i}",
                "to": p["containers"][0]["name"],
                "description": "Uses",
                "evidence": "brief",
            }
        )


@pytest.mark.parametrize(
    "mutate, code, level",
    [
        (mutate_people, "no-people", "system"),
        (mutate_externals, "no-external-systems", "system"),
        (mutate_isolated, "isolated-element", "system"),
        (mutate_technology, "missing-technology", "container"),
        (mutate_observed, "observed-without-evidence", "container"),
        (mutate_observed_flow, "observed-without-evidence", "plan"),
        (mutate_thin, "thin-description", "container"),
        (mutate_placeholder, "placeholder", "system"),  # system scope, then API technology
        (mutate_unplaced, "unplaced-container", "deployment"),
        (mutate_crowded, "crowded-view", "system"),
    ],
)
def test_review_findings_carry_level_and_question(plan, mutate, code, level):
    changed = deepcopy(plan)
    mutate(changed)
    review = review_plan(changed)
    assert review["ok"], [f for f in review["findings"] if f["severity"] == "error"]
    baseline = {(f["code"], f["where"]) for f in review_plan(plan)["findings"]}
    hits = [f for f in find(review, code) if (code, f["where"]) not in baseline]
    assert hits and hits[0]["level"] == level and hits[0]["severity"] == "advisory"
    if code != "crowded-view":
        assert hits[0]["question"].endswith("?")


def test_lint_advisories_get_questions(plan):
    plan["containers"][0].pop("evidence")
    plan["flows"][0].pop("evidence")
    review = review_plan(plan)
    element = find(review, "unevidenced-element")[0]
    assert element["level"] == "container" and plan["containers"][0]["name"] in element["question"]
    flow = find(review, "unevidenced-flow")[0]
    assert plan["flows"][0]["from"] in flow["question"]


def test_flow_that_collapses_everywhere_is_reported(plan):
    container = plan["containers"][0]
    plan["flows"].append(
        {
            "from": container["name"],
            "to": container["components"][0]["name"],
            "description": "Calls its own part",
            "evidence": "brief",
        }
    )
    review = review_plan(plan)
    assert find(review, "dropped-flow")


def test_markdown_lists_readiness_findings_and_gaps(plan):
    plan["containers"][0].pop("technology")
    plan["gaps"] = ["Retry policy is unknown"]
    plan["assumptions"] = ["Single region"]
    text = render_review_markdown(review_plan(plan))
    assert "| container | ready |" in text and "Deepest ready C4 level: code" in text
    assert "missing-technology" in text and "  - Ask: What is" in text
    assert "## Open gaps" in text and "Retry policy is unknown" in text and "Single region" in text


def test_markdown_without_findings():
    review = {
        "levels": {},
        "max_level": None,
        "coverage": {},
        "findings": [],
        "gaps": [],
        "assumptions": [],
    }
    assert "None." in render_review_markdown(review)


def test_plan_review_cli(inputs, tmp_path, capsys):
    plan_path = inputs[1]
    assert main(["plan-review", "--plan", str(plan_path)]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["operation"] == "plan-review" and result["max_level"] == "code"
    strict = main(["plan-review", "--plan", str(plan_path), "--strict"])
    assert strict == (1 if json.loads(capsys.readouterr().out)["findings"] else 0)
    report = tmp_path / "out" / "plan-review.md"
    argv = ["plan-review", "--plan", str(plan_path), "--output", str(report)]
    assert main(argv + ["--dry-run"]) == 0 and not report.exists()
    assert json.loads(capsys.readouterr().out)["output"] == str(report)
    assert main(argv) == 3 and not report.exists()  # writing needs --confirm-write
    capsys.readouterr()
    assert main(argv + ["--confirm-write"]) == 0
    assert report.read_text(encoding="utf-8").startswith("# Plan review")
    assert main(argv + ["--confirm-write"]) == 3  # existing file needs --confirm-overwrite
    assert main(argv + ["--confirm-write", "--confirm-overwrite"]) == 0
    capsys.readouterr()
    assert (
        main(["plan-review", "--plan", str(plan_path), "--output", str(plan_path), "--dry-run"])
        == 3
    )
    assert main(["plan-review", "--plan", str(plan_path), "--output", str(tmp_path)]) == 3


def test_plan_review_cli_blocked_plan(plan, tmp_path, capsys):
    plan["flows"][0]["from"] = "Ghost"
    path = tmp_path / "plan.md"
    path.write_text(render_plan(plan), encoding="utf-8")
    assert main(["plan-review", "--plan", str(path)]) == 1
    assert json.loads(capsys.readouterr().out)["ok"] is False


def test_unedited_template_fails_strict_lint(capsys):
    """plan-lint --strict must catch leftover template text, not only plan-review."""
    import json
    from pathlib import Path

    from architecture_suite.cli import main

    template = (
        Path(__file__).resolve().parents[1]
        / "skills/architecture-suite-runtime/assets/architecture-plan-template.md"
    )
    assert main(["plan-lint", "--plan", str(template)]) == 0  # advisories only
    capsys.readouterr()
    assert main(["plan-lint", "--plan", str(template), "--strict"]) == 1
    codes = {f["code"] for f in json.loads(capsys.readouterr().out)["findings"]}
    assert "placeholder" in codes


def guessed_topology():
    """What an agent wrote from API documents alone: the services are real, the network, the
    zones and the load balancer are not. 2.1.0 called it ready, with no finding."""
    def api(name, description, service):
        return {"name": name, "description": description, "technology": "Java",
                "aws_service": service, "evidence": "orders-api.yaml"}

    def zone(suffix):
        return {"name": f"AZ {suffix}", "type": "availability-zone",
                "children": [{"name": f"Private Subnet {suffix}", "type": "subnet"}]}

    def call(source, target, text):
        return {"from": source, "to": target, "description": text, "evidence": "orders-api.yaml"}

    return {
        "schema_version": "architecture-plan/v1",
        "system": {"name": "Order Platform", "description": "Takes orders and ships them",
                   "classification": "Internal", "scope": "Order APIs"},
        "people": [{"name": "Customer", "description": "Places orders on the site",
                    "evidence": "orders-api.yaml"}],
        "containers": [
            api("Orders API", "Accepts and validates orders", "Amazon ECS"),
            api("Order Events", "Carries order events", "Amazon SQS"),
            api("Order Store", "Keeps orders and their state", "Amazon DynamoDB"),
        ],
        "flows": [call("Customer", "Orders API", "Places an order"),
                  call("Orders API", "Order Events", "Publishes orders"),
                  call("Orders API", "Order Store", "Saves the order")],
        "deployment": {
            "nodes": [{"name": "Production", "type": "account", "children": [
                {"name": "us-east-1", "type": "region", "children": [
                    {"name": "Main VPC", "type": "vpc", "children": [zone("A"), zone("B")]}]}]}],
            "placements": [{"element": "Orders API", "node": "Private Subnet A"},
                           {"element": "Order Events", "node": "Private Subnet A"},
                           {"element": "Order Store", "node": "Private Subnet B"}],
        },
    }


def test_a_topology_guessed_from_api_documents_is_not_a_clean_plan():
    review = review_plan(guessed_topology())
    assert review["coverage"]["elements_with_evidence_percent"] == 100
    assert review["coverage"]["placements_with_evidence_percent"] == 0
    assert {f["where"] for f in find(review, "placement-scope")} == {"Order Events", "Order Store"}
    (entry,) = find(review, "no-entry-point")
    assert entry["where"] == "Customer" and "'Orders API'" in entry["question"]
    (source,) = find(review, "unevidenced-placement")
    assert "Terraform" in source["question"]
    assert "Not confirmed" in review["levels"]["deployment"]["reasons"][0]


def test_a_confirmed_topology_has_no_accuracy_finding():
    plan = guessed_topology()
    deployment = plan["deployment"]
    deployment["evidence"] = "main.tf"
    deployment["placements"][1]["node"] = deployment["placements"][2]["node"] = "us-east-1"
    vpc = deployment["nodes"][0]["children"][0]["children"][0]
    vpc["infrastructure"] = [{"name": "ALB", "role": "load-balancer"}]
    deployment["links"] = [{"from": "Customer", "to": "ALB"}, {"from": "ALB", "to": "Orders API"}]
    review = review_plan(plan)
    assert not codes(review) & {
        "placement-scope", "no-entry-point", "unevidenced-placement", "caller-ingress"
    }
    vpc["infrastructure"].append({"name": "CDN", "role": "cdn"})
    assert [f["where"] for f in find(review_plan(plan), "placement-scope")] == ["CDN"]


def test_an_internal_entry_point_is_asked_about_but_a_public_one_is_not():
    plan = guessed_topology()
    plan["deployment"]["nodes"][0]["infrastructure"] = [{"name": "Gateway", "role": "api-gateway"}]
    plan["containers"][1]["aws_service"] = "Amazon ECS"
    plan["deployment"]["links"] = [{"from": "Gateway", "to": "Order Events"}]
    assert [f["where"] for f in find(review_plan(plan), "caller-ingress")] == ["Orders API"]
    plan["deployment"]["links"].append({"from": "Customer", "to": "Gateway"})
    assert not find(review_plan(plan), "caller-ingress")


def test_services_outside_networks_are_in_the_catalogues():
    from architecture_suite.aws import OUTSIDE_NETWORKS, catalog, icon_provider

    assert not [s for s in OUTSIDE_NETWORKS if s not in catalog(icon_provider(s))]


def test_a_dns_record_is_no_entry_point():
    plan = guessed_topology()
    account = plan["deployment"]["nodes"][0]
    account["infrastructure"] = [{"name": "Route 53", "role": "dns"}]
    plan["deployment"]["links"] = [{"from": "Route 53", "to": "Orders API"}]
    review = review_plan(plan)
    assert find(review, "no-entry-point") and not find(review, "caller-ingress")


def test_an_app_in_a_browser_on_a_device_needs_an_entry_point():
    plan = guessed_topology()
    plan["containers"].append({"name": "Web App", "description": "Order pages", "technology": "React",
                               "evidence": "orders-api.yaml"})
    plan["flows"][0]["to"] = "Web App"
    plan["flows"].append({"from": "Web App", "to": "Orders API", "description": "Sends orders",
                          "evidence": "orders-api.yaml"})
    plan["deployment"]["nodes"].append({"name": "Laptop", "type": "device", "children": [
        {"name": "Browser", "type": "execution-environment"}]})
    plan["deployment"]["placements"].append({"element": "Web App", "node": "Browser"})
    assert [f["where"] for f in find(review_plan(plan), "no-entry-point")] == ["Web App"]


def test_a_browser_app_needs_an_entry_point_too():
    plan = guessed_topology()
    plan["containers"].append({"name": "Web App", "description": "Order pages", "technology": "React",
                               "aws_service": "Amazon CloudFront", "evidence": "orders-api.yaml"})
    plan["flows"][0]["to"] = "Web App"
    plan["flows"].append({"from": "Web App", "to": "Orders API", "description": "Sends orders",
                          "evidence": "orders-api.yaml"})
    plan["deployment"]["placements"].append({"element": "Web App", "node": "Production"})
    assert [f["where"] for f in find(review_plan(plan), "no-entry-point")] == ["Web App"]
    account = plan["deployment"]["nodes"][0]
    account["infrastructure"] = [{"name": "ALB", "role": "load-balancer"}]
    plan["deployment"]["links"] = [{"from": "Web App", "to": "ALB"}, {"from": "ALB", "to": "Orders API"}]
    assert not find(review_plan(plan), "no-entry-point")
