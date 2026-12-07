"""import-infra drafts a deployment section from Terraform, CloudFormation and Kubernetes."""

import json
from copy import deepcopy
from pathlib import Path

import pytest
import yaml

from architecture_suite.cli import main
from architecture_suite.deployment_import import bound_deployment, draft_deployment
from architecture_suite.infrastructure import import_infrastructure, topology_plan
from architecture_suite.model import validate_model
from architecture_suite.plan import compile_plan, lint_plan

ROOT = Path(__file__).resolve().parents[1]
INPUTS = ROOT / "examples/cli-features/infrastructure-inputs"


def drafted(*names):
    plan = topology_plan(import_infrastructure([INPUTS / n for n in names]))
    assert lint_plan(plan) == []  # strict-clean: only the gaps list asks for review
    model = compile_plan(plan)[0]
    assert validate_model(model, "container") == []
    return plan, model


def instances_by_element(model):
    nodes = {n["id"]: n for n in model["deployment"]["nodes"]}
    result = {}
    for instance in model["deployment"]["instances"]:
        result.setdefault(instance["element_id"], []).append(
            (nodes[instance["node_id"]], instance.get("deployment_groups", []))
        )
    return result


def parent_types(model, node):
    nodes = {n["id"]: n for n in model["deployment"]["nodes"]}
    chain = []
    while node.get("parent_id"):
        node = nodes[node["parent_id"]]
        chain.append(node["type"])
    return chain


@pytest.mark.parametrize(
    "source, asg, ecs, lb",
    [
        ("aws-terraform-plan.json", "input-0-aws-autoscaling-group-web",
         "input-0-aws-ecs-service-worker", "input-0-aws-lb-web"),
        ("aws-cloudformation.yaml", "input-0-webgroup", "input-0-workerservice",
         "input-0-webloadbalancer"),
    ],
)
def test_aws_draft_places_workloads_per_zone_behind_the_load_balancer(source, asg, ecs, lb):
    plan, model = drafted(source)
    placed = instances_by_element(model)
    # One Auto Scaling execution environment per subnet, each in its zone's group.
    assert sorted(groups for _, groups in placed[asg]) == [["eu-west-1a"], ["eu-west-1b"]]
    for node, _ in placed[asg]:
        assert node["type"] == "execution-environment" and "instances" not in node
        assert parent_types(model, node)[:5] == [
            "subnet", "availability-zone", "vpc", "region", "account"]
    [(tasks, _)] = placed[ecs]
    assert tasks["instances"] == "3"
    infra = {n["id"]: n for n in model["deployment"]["infrastructure_nodes"]}
    assert infra[lb]["role"] == "load-balancer"
    instances = {i["id"]: i["element_id"] for i in model["deployment"]["instances"]}
    links = [(r["source_id"], instances.get(r["destination_id"]))
             for r in model["deployment"]["relationships"] if not r.get("linked_relationship_id")]
    assert links == [(lb, asg), (lb, asg)]  # one per zone
    # Networks, subnets and load-balancer plumbing are no longer containers.
    containers = {c["name"] for c in plan["containers"]}
    assert asg in containers and lb not in containers
    kinds = {c["technology"] for c in plan["containers"]}
    assert not kinds & {"aws_vpc", "aws_subnet", "aws_lb_listener", "aws_lb_target_group",
                        "aws_launch_template", "AWS::EC2::VPC", "AWS::EC2::Subnet",
                        "AWS::ElasticLoadBalancingV2::Listener"}
    gaps = plan["gaps"]
    assert "AWS account: the input does not name it; rename the `AWS account` node" in gaps
    assert f"{asg}: 2 instances across 2 subnets; the count per subnet is not stated" in gaps


def test_terraform_container_referring_to_subnets_is_a_gap():
    plan, _ = drafted("aws-terraform-plan.json")
    assert ("input-0-aws-db-subnet-group-orders refers to input-0-aws-subnet-app-a, "
            "input-0-aws-subnet-app-b, now in the deployment; place or link it by hand") in plan["gaps"]


def test_gcp_draft_with_kubernetes_uses_the_imported_cluster():
    plan, model = drafted("gcp-terraform-plan.json", "kubernetes.yaml")
    assert plan["deployment"]["provider"] == "gcp"
    placed = instances_by_element(model)
    [(pods, _)] = placed["input-1-shop-deployment-storefront"]
    assert (pods["type"], pods["instances"]) == ("execution-environment", "3")
    assert parent_types(model, pods)[:4] == ["cluster", "subnet", "vpc", "project"]
    [(mig, _)] = placed["input-0-google-compute-region-instance-group-manager-web"]
    assert (mig["instances"], parent_types(model, mig)[0]) == ("3", "subnet")
    [(run, _)] = placed["input-0-google-cloud-run-v2-service-api"]
    assert (run["type"], run["name"]) == ("region", "europe-west1")
    infra = {n["name"]: n["role"] for n in model["deployment"]["infrastructure_nodes"]}
    assert infra == {
        "input-0-google-compute-security-policy-edge": "waf",
        "input-0-google-compute-global-forwarding-rule-web": "load-balancer",
        "input-1-shop-service-storefront-public": "load-balancer",
        "input-1-shop-ingress-storefront": "ingress",
    }
    instances = {i["id"]: i["element_id"] for i in model["deployment"]["instances"]}
    links = {(r["source_id"], instances.get(r["destination_id"], r["destination_id"]))
             for r in model["deployment"]["relationships"] if not r.get("linked_relationship_id")}
    assert links == {
        ("input-0-google-compute-global-forwarding-rule-web",
         "input-0-google-compute-region-instance-group-manager-web"),
        ("input-0-google-compute-security-policy-edge",
         "input-0-google-compute-global-forwarding-rule-web"),
        # The ingress reaches the pods through the ClusterIP Service.
        ("input-1-shop-ingress-storefront", "input-1-shop-deployment-storefront"),
        ("input-1-shop-service-storefront-public", "input-1-shop-deployment-storefront"),
    }


def test_kubernetes_without_a_cluster_drafts_no_deployment():
    plan = topology_plan(import_infrastructure([INPUTS / "kubernetes.yaml"]))
    assert "deployment" not in plan
    assert "input-0-shop-service-storefront-public" in {c["name"] for c in plan["containers"]}
    assert ("input-0-shop-deployment-storefront: no cluster in the input; place it by hand"
            in plan["gaps"])


def test_unstated_zones_and_regions_are_gaps_not_guesses():
    topology = import_infrastructure([INPUTS / "aws-terraform-plan.json"])
    for resource in topology["resources"]:
        resource["properties"].pop("availability_zone", None)
    deployment, _, gaps = draft_deployment(topology)
    account = deployment["nodes"][0]
    [region] = account["children"]
    assert (region["id"], region["name"]) == ("aws-region-not-stated", "AWS region")
    [vpc] = region["children"]
    assert {c["type"] for c in vpc["children"]} == {"subnet"}  # directly in the VPC
    assert "AWS region: no subnet states an availability zone; name the region" in gaps
    assert "input-0-aws-subnet-app-a: availability zone not stated; it sits directly in its VPC" in gaps
    assert all("groups" not in p for p in deployment["placements"])


def test_bindings_write_a_deployment_for_the_models_containers(tmp_path, capsys):
    bindings = tmp_path / "bindings.json"
    bindings.write_text(json.dumps({"input-0-aws-autoscaling-group-web": "api"}))
    output = tmp_path / "import"
    argv = ["import-infra", "--input", str(INPUTS / "aws-terraform-plan.json"),
            "--bindings", str(bindings), "--model", str(ROOT / "examples/cli-features/model.json"),
            "--output", str(output), "--confirm-write"]
    assert main(argv) == 0
    capsys.readouterr()
    text = (output / "deployment-plan.md").read_text(encoding="utf-8")
    section = yaml.safe_load(text.split("```yaml\n", 1)[1].split("```", 1)[0])
    deployment = section["deployment"]
    assert {p["element"] for p in deployment["placements"]} == {"api"}
    assert deployment["links"] == [
        {"from": "input-0-aws-lb-web", "to": "api", "description": "Routes requests"}]
    # The unbound ECS service is left out with its execution environment.
    assert "input-0-aws-ecs-service-worker" not in json.dumps(deployment)
    assert ("input-0-aws-ecs-service-worker: not bound to a container; its placements are "
            "left out") in section["gaps"]


def test_bound_deployment_drops_links_to_unbound_workloads():
    plan, _ = drafted("aws-terraform-plan.json")
    deployment, gaps = bound_deployment(deepcopy(plan["deployment"]), {})
    assert deployment["placements"] == [] and "links" not in deployment
    assert len(gaps) == 2
