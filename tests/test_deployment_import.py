"""import-infra drafts a deployment section from Terraform, CloudFormation and Kubernetes."""

import re
import json
from copy import deepcopy
from pathlib import Path

import pytest
import yaml

from architecture_suite.cli import main
from architecture_suite.deployment_import import bound_deployment, draft_deployment
from architecture_suite.infrastructure import import_infrastructure, topology_plan
from architecture_suite.model import validate_model
from architecture_suite.plan import compile_plan, lint_plan, parse_plan_document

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
    containers = {c["id"] for c in plan["containers"]}
    assert asg in containers and lb not in containers
    kinds = {c["description"] for c in plan["containers"]}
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
    infra = {n["id"]: n["role"] for n in model["deployment"]["infrastructure_nodes"]}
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
    assert "input-0-shop-service-storefront-public" in {c["id"] for c in plan["containers"]}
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


# --- Review fixes (MS12) ---------------------------------------------------------------


def terraform(tmp_path, resources):
    """A minimal `terraform show -json` plan: (address, values, expressions) per resource."""

    def entry(address, extra):
        kind, name = address.split(".")
        return {"address": address, "mode": "managed", "type": kind, "name": name, **extra}

    doc = {
        "format_version": "1.2",
        "planned_values": {"root_module": {"resources": [
            entry(a, {"values": v}) for a, v, _ in resources]}},
        "configuration": {"root_module": {"resources": [
            entry(a, {"expressions": e}) for a, _, e in resources]}},
    }
    path = tmp_path / "plan.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    return path


def ref(*addresses):
    return {"references": [part for a in addresses for part in (a + ".id", a)]}


def strict(plan, profile="container"):
    assert lint_plan(plan) == []
    assert validate_model(compile_plan(plan)[0], profile) == []
    return plan


def test_regional_instance_group_without_a_drawn_subnet_sits_on_its_region(tmp_path):
    # MS12-A1: an execution environment cannot sit on a region; the plan must still lint.
    path = terraform(tmp_path, [
        ("google_compute_network.shop", {"project": "p1"}, {}),
        ("google_compute_instance_template.web", {"project": "p1"}, {}),
        ("google_compute_region_instance_group_manager.web",
         {"project": "p1", "region": "europe-west1", "target_size": 3},
         {"version": [{"instance_template": ref("google_compute_instance_template.web")}]}),
    ])
    plan = strict(topology_plan(import_infrastructure([path])))
    [placement] = plan["deployment"]["placements"]
    assert placement["node"] == "gcp-project-p1-europe-west1"
    assert ("input-0-google-compute-region-instance-group-manager-web: 3 instances in "
            "europe-west1; no subnet to draw them in") in plan["gaps"]


def test_a_workload_scaled_to_zero_still_lints():
    # MS12-A2: `instances: 0` fails the count rule.
    topology = import_infrastructure([INPUTS / "gcp-terraform-plan.json", INPUTS / "kubernetes.yaml"])
    for resource in topology["resources"]:
        if resource["id"] == "input-1-shop-deployment-storefront":
            resource["properties"]["replicas"] = 0
    plan = strict(topology_plan(topology))
    assert "input-1-shop-deployment-storefront: scaled to 0 pods; drawn without a count" in plan["gaps"]


def test_generated_zone_ids_never_meet_resource_ids(tmp_path):
    # MS12-A3: the zone under aws_vpc.prod used to take the id of aws_vpc.prod-eu-west-1a.
    path = terraform(tmp_path, [
        ("aws_vpc.prod", {}, {}),
        ("aws_vpc.prod-eu-west-1a", {}, {}),
        ("aws_subnet.a", {"availability_zone": "eu-west-1a"}, {"vpc_id": ref("aws_vpc.prod")}),
    ])
    plan = strict(topology_plan(import_infrastructure([path])))
    regions = plan["deployment"]["nodes"][0]["children"]
    vpcs = {vpc["id"]: vpc for region in regions for vpc in region["children"]}
    assert vpcs.keys() == {"input-0-aws-vpc-prod", "input-0-aws-vpc-prod-eu-west-1a"}
    assert "children" not in vpcs["input-0-aws-vpc-prod-eu-west-1a"]  # no stolen subnet


def test_routing_does_not_cross_to_another_frontends_backends(tmp_path):
    # MS12-A4: url maps A and B share backend X; A must not reach B's backend Y.
    path = terraform(tmp_path, [
        ("google_compute_network.n", {"project": "p1"}, {}),
        ("google_compute_subnetwork.s", {"project": "p1", "region": "europe-west1"},
         {"network": ref("google_compute_network.n")}),
        *[(f"google_compute_instance_template.{g}", {"project": "p1"},
           {"network_interface": [{"subnetwork": ref("google_compute_subnetwork.s")}]})
          for g in ("x", "y")],
        *[(f"google_compute_region_instance_group_manager.{g}",
           {"project": "p1", "region": "europe-west1", "target_size": 1},
           {"version": [{"instance_template": ref(f"google_compute_instance_template.{g}")}]})
          for g in ("x", "y")],
        *[(f"google_compute_backend_service.{g}", {"project": "p1"},
           {"backend": [{"group": ref(f"google_compute_region_instance_group_manager.{g}")}]})
          for g in ("x", "y")],
        ("google_compute_url_map.a", {"project": "p1"},
         {"default_service": ref("google_compute_backend_service.x")}),
        ("google_compute_url_map.b", {"project": "p1"},
         {"default_service": ref("google_compute_backend_service.x", "google_compute_backend_service.y")}),
        ("google_compute_global_forwarding_rule.a", {"project": "p1"},
         {"target": ref("google_compute_url_map.a")}),
        ("google_compute_global_forwarding_rule.b", {"project": "p1"},
         {"target": ref("google_compute_url_map.b")}),
    ])
    plan = strict(topology_plan(import_infrastructure([path])))
    links = {(link["from"].rsplit("-", 1)[1], link["to"].rsplit("-", 1)[1])
             for link in plan["deployment"]["links"]}
    assert links == {("a", "x"), ("b", "x"), ("b", "y")}


def test_cluster_ip_services_stay_containers():
    # MS12-A5: a ClusterIP Service is not drawn in the deployment, so it keeps its flows.
    plan, _ = drafted("gcp-terraform-plan.json", "kubernetes.yaml")
    assert "input-1-shop-service-storefront" in {c["id"] for c in plan["containers"]}
    assert any(f["from"] == "input-1-shop-service-storefront" for f in plan["flows"])


def test_each_stated_project_gets_its_own_node():
    # MS12-A6: two projects used to share one unnamed root.
    topology = import_infrastructure([INPUTS / "gcp-terraform-plan.json"])
    for resource in topology["resources"]:
        if resource["id"] == "input-0-google-cloud-run-v2-service-api":
            resource["properties"]["project"] = "acme-api-prod"
    plan = strict(topology_plan(topology))
    assert [n["name"] for n in plan["deployment"]["nodes"]] == ["acme-shop-prod", "acme-api-prod"]


def test_a_workload_in_one_zone_joins_every_zone_group():
    # MS12-A7: the ECS service in eu-west-1a links to the Auto Scaling instances in both zones.
    plan, _ = drafted("aws-terraform-plan.json")
    [ecs] = [p for p in plan["deployment"]["placements"]
             if p["element"] == "input-0-aws-ecs-service-worker"]
    assert ecs["groups"] == ["eu-west-1a", "eu-west-1b"]


def test_autoscaling_attachment_routes_the_load_balancer(tmp_path):
    # MS12-R4: an ASG registered through aws_autoscaling_attachment.
    path = terraform(tmp_path, [
        ("aws_vpc.main", {}, {}),
        ("aws_subnet.a", {"availability_zone": "eu-west-1a"}, {"vpc_id": ref("aws_vpc.main")}),
        ("aws_lb.web", {}, {"subnets": ref("aws_subnet.a")}),
        ("aws_lb_target_group.web", {}, {"vpc_id": ref("aws_vpc.main")}),
        ("aws_alb_listener.web", {}, {"load_balancer_arn": ref("aws_lb.web"),
                                      "default_action": [{"target_group_arn": ref("aws_lb_target_group.web")}]}),
        ("aws_autoscaling_group.web", {"desired_capacity": 2},
         {"vpc_zone_identifier": ref("aws_subnet.a")}),
        ("aws_autoscaling_attachment.web", {},
         {"autoscaling_group_name": ref("aws_autoscaling_group.web"),
          "lb_target_group_arn": ref("aws_lb_target_group.web")}),
    ])
    plan = strict(topology_plan(import_infrastructure([path])))
    assert plan["deployment"]["links"] == [{
        "from": "input-0-aws-lb-web", "to": "input-0-aws-autoscaling-group-web",
        "description": "Routes requests"}]


def test_regional_cloud_armor_filters_its_load_balancer():
    # MS12-R5: regional URL maps and security policies.
    topology = import_infrastructure([INPUTS / "gcp-terraform-plan.json"])
    for resource in topology["resources"]:
        resource["type"] = {
            "google_compute_security_policy": "google_compute_region_security_policy",
            "google_compute_url_map": "google_compute_region_url_map",
            "google_compute_target_http_proxy": "google_compute_region_target_http_proxy",
        }.get(resource["type"], resource["type"])
    plan = strict(topology_plan(topology))
    assert {"from": "input-0-google-compute-security-policy-edge",
            "to": "input-0-google-compute-global-forwarding-rule-web",
            "description": "Filters requests"} in plan["deployment"]["links"]


def test_cloud_run_with_vpc_egress_stays_on_its_region():
    # MS12-R7: a subnetwork named for Direct VPC egress is not where the service runs.
    topology = import_infrastructure([INPUTS / "gcp-terraform-plan.json"])
    topology["relationships"].append({
        "source_id": "input-0-google-cloud-run-v2-service-api",
        "destination_id": "input-0-google-compute-subnetwork-app",
        "kind": "explicit-reference"})
    plan = strict(topology_plan(topology))
    [run] = [p for p in plan["deployment"]["placements"]
             if p["element"] == "input-0-google-cloud-run-v2-service-api"]
    assert run["node"] == "gcp-project-acme-shop-prod-europe-west1"


def test_two_resources_bound_to_one_container_on_one_node_give_one_placement():
    # MS12-C1
    deployment = {"nodes": [], "placements": [{"element": "a", "node": "n"},
                                              {"element": "b", "node": "n"}]}
    bound, _ = bound_deployment(deployment, {"a": "api", "b": "api"})
    assert bound["placements"] == [{"element": "api", "node": "n"}]


def test_a_link_to_an_unbound_workload_is_dropped_even_when_a_container_shares_its_id():
    # MS12-C3: unbound `a`, and `b` bound to a container whose id is also `a`.
    deployment = {"nodes": [], "placements": [{"element": "a", "node": "n1"},
                                              {"element": "b", "node": "n2"}],
                  "links": [{"from": "b", "to": "a", "description": "Calls"}]}
    bound, _ = bound_deployment(deployment, {"b": "a"})
    assert "links" not in bound


def test_bound_deployment_pastes_into_the_models_plan(tmp_path, capsys):
    # MS12-C4 and MS12-D1: draft gaps carry over, and the section lints in the target plan.
    bindings = tmp_path / "bindings.json"
    bindings.write_text(json.dumps({
        "input-0-aws-autoscaling-group-web": "api",
        "input-0-aws-ecs-service-worker": "worker",
        "input-0-aws-db-instance-orders": "order-store",
    }))
    output = tmp_path / "import"
    assert main(["import-infra", "--input", str(INPUTS / "aws-terraform-plan.json"),
                 "--bindings", str(bindings), "--model",
                 str(ROOT / "examples/cli-features/model.json"),
                 "--output", str(output), "--confirm-write"]) == 0
    capsys.readouterr()
    text = (output / "deployment-plan.md").read_text(encoding="utf-8")
    section = yaml.safe_load(text.split("```yaml\n", 1)[1].split("```", 1)[0])
    assert "AWS account: the input does not name it; rename the `AWS account` node" in section["gaps"]
    assert ("input-0-aws-db-instance-orders: bound to order-store, but the draft did not "
            "place it") in section["gaps"]
    target = parse_plan_document(
        (ROOT / "examples/starter-systems/order-platform/architecture-plan.md").read_text(encoding="utf-8"))
    target["deployment"] = section["deployment"]
    strict(target, "code")


def test_drafted_items_cite_the_input_and_placeholders_do_not():
    plan = topology_plan(import_infrastructure([INPUTS / "aws-terraform-plan.json"]))

    def walk(nodes):
        for n in nodes:
            yield n
            yield from n.get("infrastructure", [])
            yield from walk(n.get("children", []))

    items = [*walk(plan["deployment"]["nodes"]), *plan["deployment"]["placements"]]
    guessed = [i for i in items if "evidence" not in i]
    assert [(i["name"], i["status"]) for i in guessed] == [("AWS account", "unknown")]
    assert {i["status"] for i in items if "evidence" in i} == {"inferred"}
    cited = [i["evidence"] for i in items if "evidence" in i]
    assert all(re.search(r"aws-terraform-plan\.json \(.*\baws_\w+\.\w+.*\)$", c) for c in cited)
    network = next(i for i in items if i.get("type") == "vpc")
    assert "(aws_vpc." in network["evidence"]


def test_two_resources_bound_to_one_placement_keep_both_sources():
    deployment = {"nodes": [], "placements": [
        {"element": e, "node": "n", "evidence": f"main.tf: {e}", "status": "inferred"} for e in "ab"]}
    bound, _ = bound_deployment(deployment, {"a": "api", "b": "api"})
    assert [p["evidence"] for p in bound["placements"]] == [["main.tf: a", "main.tf: b"]]
