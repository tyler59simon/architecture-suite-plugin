"""Draft a plan's deployment section from imported infrastructure (`import-infra`).

It reads the topology `infrastructure.import_infrastructure` builds: resources and the
references between them. Networks, subnets and clusters become deployment nodes; load
balancers, ingresses and Cloud Armor policies become infrastructure nodes; workloads are
placed on the subnets or clusters they reference, one placement per subnet grouped by
availability zone; load-balancer routing becomes links. Whatever the input does not state
(an account, a region, a zone, a count) becomes a gap, never a guess.
"""

from __future__ import annotations
import re
import yaml
from .model import slugify

NETWORKS = {"aws_vpc": "aws", "AWS::EC2::VPC": "aws", "google_compute_network": "gcp"}
SUBNETS = {"aws_subnet": "aws", "AWS::EC2::Subnet": "aws", "google_compute_subnetwork": "gcp"}
CLUSTERS = {
    "aws_eks_cluster": "aws",
    "AWS::EKS::Cluster": "aws",
    "google_container_cluster": "gcp",
}
# Resource type -> (provider, infrastructure role, official service for the icon).
INFRASTRUCTURE = {
    "aws_lb": ("aws", "load-balancer", "Elastic Load Balancing"),
    "aws_alb": ("aws", "load-balancer", "Elastic Load Balancing"),
    "AWS::ElasticLoadBalancingV2::LoadBalancer": ("aws", "load-balancer", "Elastic Load Balancing"),
    "google_compute_global_forwarding_rule": ("gcp", "load-balancer", "Cloud Load Balancing"),
    "google_compute_forwarding_rule": ("gcp", "load-balancer", "Cloud Load Balancing"),
    "google_compute_security_policy": ("gcp", "waf", "Cloud Armor"),
    "kubernetes/Ingress": (None, "ingress", None),
}
# Load-balancer plumbing: it routes traffic, and is drawn as the links it makes.
ROUTING = {
    "aws_lb_target_group",
    "aws_alb_target_group",
    "aws_lb_listener",
    "aws_alb_listener",
    "aws_lb_listener_rule",
    "aws_lb_target_group_attachment",
    "AWS::ElasticLoadBalancingV2::TargetGroup",
    "AWS::ElasticLoadBalancingV2::Listener",
    "AWS::ElasticLoadBalancingV2::ListenerRule",
    "google_compute_backend_service",
    "google_compute_region_backend_service",
    "google_compute_url_map",
    "google_compute_target_http_proxy",
    "google_compute_target_https_proxy",
}
# A workload reaches its subnet through its launch or instance template.
TEMPLATES = {
    "aws_launch_template",
    "aws_launch_configuration",
    "AWS::EC2::LaunchTemplate",
    "google_compute_instance_template",
    "google_compute_region_instance_template",
}
# Resource type -> (provider, what its replicas are called, count properties). A workload
# with replicas runs in an execution environment on each subnet; one without is placed on
# the subnet itself.
WORKLOADS = {
    "aws_autoscaling_group": ("aws", "instances", ("desired_capacity", "min_size", "max_size")),
    "AWS::AutoScaling::AutoScalingGroup": (
        "aws",
        "instances",
        ("DesiredCapacity", "MinSize", "MaxSize"),
    ),
    "aws_ecs_service": ("aws", "tasks", ("desired_count",)),
    "AWS::ECS::Service": ("aws", "tasks", ("DesiredCount",)),
    "aws_instance": ("aws", None, ()),
    "AWS::EC2::Instance": ("aws", None, ()),
    "google_compute_instance": ("gcp", None, ()),
    "google_compute_instance_group_manager": ("gcp", "instances", ("target_size",)),
    "google_compute_region_instance_group_manager": ("gcp", "instances", ("target_size",)),
    "google_cloud_run_v2_service": ("gcp", None, ()),
    "google_cloud_run_service": ("gcp", None, ()),
    "kubernetes/Deployment": (None, "pods", ("replicas",)),
    "kubernetes/StatefulSet": (None, "pods", ("replicas",)),
}
AVAILABILITY_ZONE = re.compile(r"[a-z]{2}(?:-[a-z]+)+-\d[a-z]")
GCP_REGION = re.compile(r"[a-z]+-[a-z]+\d")


def _known(value):
    """A value the input states: a plain string or number, not a masked placeholder."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.strip() and not value.startswith("["):
        # CloudFormation writes numbers as strings ("2").
        return int(value) if value.isdigit() else value
    return None


def _clusters(clusters: list) -> str:
    return "no cluster in the input" if not clusters else f"{len(clusters)} clusters in the input"


def _prop(resource: dict, *keys: str):
    props = resource["properties"] if isinstance(resource["properties"], dict) else {}
    for key in keys:
        value = _known(props.get(key))
        if value is not None:
            return value
    return None


def _kind(resource: dict) -> str:
    kind = resource["type"]
    if kind == "kubernetes/Service":
        spec = resource["properties"] if isinstance(resource["properties"], dict) else {}
        return "infrastructure" if spec.get("type") == "LoadBalancer" else "routing"
    if kind in NETWORKS:
        return "network"
    if kind in SUBNETS:
        return "subnet"
    if kind in CLUSTERS:
        return "cluster"
    if kind in INFRASTRUCTURE:
        return "infrastructure"
    if kind in ROUTING:
        return "routing"
    if kind in TEMPLATES:
        return "template"
    if kind in WORKLOADS:
        return "workload"
    return "element"


def draft_deployment(topology: dict) -> tuple[dict | None, set[str], list[str]]:
    """(deployment section or None, ids of resources it consumed, gaps).

    Consumed resources (networks, subnets, clusters, infrastructure, routing and
    templates) leave the plan's containers; workloads stay containers and are placed."""
    resources = {r["id"]: r for r in topology["resources"]}
    kinds = {ident: _kind(r) for ident, r in resources.items()}
    if not any(k in {"network", "subnet", "cluster", "infrastructure"} for k in kinds.values()):
        return None, set(), []
    out, into = {}, {}
    for edge in topology["relationships"]:
        out.setdefault(edge["source_id"], []).append(edge["destination_id"])
        into.setdefault(edge["destination_id"], []).append(edge["source_id"])
    gaps: list[str] = []
    nodes: dict[str, dict] = {}  # id -> plan node; children are linked at the end
    parent: dict[str, str | None] = {}
    providers = set()

    def node(ident, name, kind, under=None, **extra):
        if ident not in nodes:
            nodes[ident] = {"id": ident, "name": name, "type": kind, **extra}
            parent[ident] = under
        return ident

    def of_kind(ident, kind):
        return [t for t in out.get(ident, []) if kinds.get(t) == kind]

    # --- Roots: an AWS account and a Google Cloud project ---------------------------
    def aws_account():
        if "aws-account" not in nodes:
            gaps.append("AWS account: the input does not name it; rename the `AWS account` node")
            providers.add("aws")
        return node("aws-account", "AWS account", "account")

    def aws_region(region):
        if region:
            return node("aws-region-" + slugify(region), region, "region", aws_account())
        if "aws-region-not-stated" not in nodes:
            gaps.append("AWS region: no subnet states an availability zone; name the region")
        return node("aws-region-not-stated", "AWS region", "region", aws_account())

    projects = {
        _prop(r, "project")
        for r in resources.values()
        if r["type"].startswith("google_") and _prop(r, "project")
    }

    def gcp_project():
        ident = "gcp-project-" + slugify(next(iter(projects))) if len(projects) == 1 else "gcp-project"
        if ident not in nodes:
            providers.add("gcp")
            if len(projects) != 1:
                gaps.append(
                    "Google Cloud project: the input names "
                    + (", ".join(sorted(projects)) if projects else "none")
                    + "; name the project node"
                )
        name = next(iter(projects)) if len(projects) == 1 else "Google Cloud project"
        return node(ident, name, "project")

    def gcp_region(region):
        return node("gcp-region-" + slugify(region), region, "region", gcp_project())

    # --- Networks and subnets ------------------------------------------------------
    subnet_zone = {}
    for ident, r in resources.items():
        if kinds[ident] == "subnet" and SUBNETS[r["type"]] == "aws":
            zone = _prop(r, "availability_zone", "AvailabilityZone")
            if isinstance(zone, str) and AVAILABILITY_ZONE.fullmatch(zone):
                subnet_zone[ident] = zone
            else:
                gaps.append(f"{ident}: availability zone not stated; it sits directly in its VPC")
    subnet_network = {
        ident: r.get("parent_id") if r.get("parent_id") in resources else None
        for ident, r in resources.items()
        if kinds[ident] == "subnet"
    }

    def network_node(ident):
        r = resources[ident]
        if NETWORKS[r["type"]] == "aws":
            regions = {
                subnet_zone[s][:-1]
                for s, n in subnet_network.items()
                if n == ident and s in subnet_zone
            }
            under = aws_region(next(iter(regions)) if len(regions) == 1 else None)
        else:
            under = gcp_project()
        return node(ident, ident, "vpc", under)

    def subnet_node(ident):
        if ident in nodes:
            return ident
        network = subnet_network[ident]
        r = resources[ident]
        if network is None:
            gaps.append(f"{ident}: its network is not in the input; the subnet is not drawn")
            return None
        under = network_node(network)
        if SUBNETS[r["type"]] == "aws" and ident in subnet_zone:
            zone = subnet_zone[ident]
            under = node(f"{network}-{slugify(zone)}", zone, "availability-zone", under)
        technology = _prop(r, "region") if SUBNETS[r["type"]] == "gcp" else None
        return node(ident, ident, "subnet", under, **({"technology": technology} if technology else {}))

    for ident in resources:
        if kinds[ident] == "network":
            network_node(ident)
        elif kinds[ident] == "subnet":
            subnet_node(ident)

    # --- Clusters ------------------------------------------------------------------
    def cluster_node(ident):
        r = resources[ident]
        provider = CLUSTERS[r["type"]]
        subnets = [s for s in of_kind(ident, "subnet") if subnet_node(s)]
        networks = {subnet_network[s] for s in subnets} | set(of_kind(ident, "network"))
        if len(subnets) == 1:
            under = subnets[0]
        elif len(networks) == 1:
            under = network_node(next(iter(networks)))
        elif provider == "gcp":
            location = _prop(r, "location", "region")
            region = location if isinstance(location, str) and GCP_REGION.fullmatch(location) else None
            under = gcp_region(region) if region else gcp_project()
        else:
            gaps.append(f"{ident}: its subnets are not in the input; it sits in the region")
            under = aws_region(None)
        return node(ident, ident, "cluster", under)

    clusters = [cluster_node(i) for i in resources if kinds[i] == "cluster"]

    # --- Infrastructure ------------------------------------------------------------
    for ident, r in resources.items():
        if kinds[ident] != "infrastructure":
            continue
        if r["type"].startswith("kubernetes/"):
            provider, role, service = None, INFRASTRUCTURE.get(r["type"], (None, "load-balancer", None))[1], None
        else:
            provider, role, service = INFRASTRUCTURE[r["type"]]
        if provider == "aws":
            networks = {subnet_network[s] for s in of_kind(ident, "subnet")} - {None}
            if len(networks) == 1:
                host = network_node(next(iter(networks)))
            else:
                gaps.append(f"{ident}: its subnets are not in the input; it sits in the account")
                host = aws_account()
        elif provider == "gcp":
            host = gcp_project()
        elif len(clusters) == 1:
            host = clusters[0]
        else:
            gaps.append(f"{ident}: {_clusters(clusters)}; place it by hand")
            continue
        entry = {"id": ident, "name": ident, "role": role, "status": "inferred"}
        if service:
            entry[f"{provider}_service"] = service
        nodes[host].setdefault("infrastructure", []).append(entry)
    infrastructure = {
        entry["id"] for n in nodes.values() for entry in n.get("infrastructure", [])
    }

    # --- Workloads -----------------------------------------------------------------
    placements = []
    placed = set()
    for ident, r in resources.items():
        if kinds[ident] != "workload":
            continue
        provider, replicas, count_keys = WORKLOADS[r["type"]]
        reached, frontier = set(), [ident]
        while frontier:  # through templates to subnets
            for target in out.get(frontier.pop(), []):
                if target not in reached and kinds.get(target) in {"template", "subnet"}:
                    reached.add(target)
                    frontier.append(target)
        hosts = [s for s in sorted(reached, key=list(resources).index) if kinds[s] == "subnet"]
        hosts = [s for s in hosts if subnet_node(s)]
        if not hosts and r["type"].startswith("kubernetes/"):
            if len(clusters) == 1:
                hosts = clusters
            else:
                gaps.append(f"{ident}: {_clusters(clusters)}; place it by hand")
                continue
        if not hosts and provider == "gcp":
            location = _prop(r, "location", "region")
            if isinstance(location, str) and GCP_REGION.fullmatch(location):
                hosts = [gcp_region(location)]
        if not hosts:
            gaps.append(f"{ident}: no subnet or cluster found in the input; it is not placed")
            continue
        counts = [_prop(r, k) for k in count_keys]
        count = None
        if counts and isinstance(counts[0], int):
            count = counts[0]
        elif len(counts) == 3 and all(isinstance(c, int) for c in counts[1:]):
            count = f"{counts[1]}..{counts[2]}" if counts[1] != counts[2] else counts[1]
        if replicas and count is None:
            gaps.append(f"{ident}: the number of {replicas} is not stated")
        if replicas and count is not None and len(hosts) > 1:
            gaps.append(
                f"{ident}: {count} {replicas} across {len(hosts)} subnets; "
                "the count per subnet is not stated"
            )
        for host in hosts:
            target = host
            if replicas:
                extra = {"instances": count} if count is not None and len(hosts) == 1 else {}
                target = node(
                    f"{host}-{ident}", f"{ident} {replicas}", "execution-environment", host, **extra
                )
            placement = {"element": ident, "node": target}
            zone = subnet_zone.get(host)
            if zone:
                placement["groups"] = [zone]
            placements.append(placement)
        placed.add(ident)

    # --- Links: load-balancer routing, then references between infrastructure -------
    links, seen = [], set()

    def link(source, target, description):
        if (source, target) not in seen and source != target:
            seen.add((source, target))
            links.append({"from": source, "to": target, "description": description})

    neighbours = {}
    for edge in topology["relationships"]:
        neighbours.setdefault(edge["source_id"], []).append(edge["destination_id"])
        neighbours.setdefault(edge["destination_id"], []).append(edge["source_id"])
    for ident in (i for i in resources if i in infrastructure):  # in input order
        if resources[ident]["type"] == "google_compute_security_policy":
            continue
        visited, frontier = {ident}, [ident]
        while frontier:  # through listeners, target groups, backends and Services
            for other in neighbours.get(frontier.pop(), []):
                if other in visited:
                    continue
                visited.add(other)
                if kinds.get(other) == "routing":
                    frontier.append(other)
                elif other in placed:
                    link(ident, other, "Routes requests")
                elif resources.get(other, {}).get("type") == "google_compute_security_policy":
                    link(other, ident, "Filters requests")
    for edge in topology["relationships"]:
        source, target = edge["source_id"], edge["destination_id"]
        if source in infrastructure and target in infrastructure:
            link(source, target, "Routes requests")

    consumed = {
        i for i, k in kinds.items() if k in {"network", "subnet", "cluster", "infrastructure", "routing", "template"}
    }
    # A container that refers to a consumed resource (a database subnet group naming its
    # subnets) is not placed by this draft; a person places or links it.
    for ident in resources:
        if ident in consumed or kinds[ident] == "workload":
            continue
        targets = [t for t in out.get(ident, []) if t in consumed]
        if targets:
            gaps.append(
                f"{ident} refers to {', '.join(targets)}, now in the deployment; "
                "place or link it by hand"
            )

    if not nodes:  # nothing to place on: the resources stay containers
        return None, set(), gaps
    roots = []
    for ident, n in nodes.items():
        under = parent[ident]
        if under is None:
            roots.append(n)
        else:
            nodes[under].setdefault("children", []).append(n)
    deployment = {}
    if len(providers) == 1:
        deployment["provider"] = next(iter(providers))
    else:
        for root in roots:
            root["provider"] = "aws" if root["type"] == "account" else "gcp"
    deployment["nodes"] = roots
    deployment["placements"] = placements
    if links:
        deployment["links"] = links
    return deployment, consumed, gaps


def bound_deployment(deployment: dict, bindings: dict) -> tuple[dict, list[str]]:
    """The drafted deployment with workloads replaced by the model containers they are
    bound to (`--bindings`), ready to paste into the main plan. Placements and links of
    an unbound workload are left out, with a gap for each."""
    gaps, kept = [], []
    for placement in deployment["placements"]:
        element = placement["element"]
        if element in bindings:
            kept.append({**placement, "element": bindings[element]})
        else:
            gap = f"{element}: not bound to a container; its placements are left out"
            if gap not in gaps:
                gaps.append(gap)
    used = {p["node"] for p in kept}

    def prune(items):
        # An execution environment drafted for an unbound workload holds nothing now.
        result = []
        for item in items:
            item = dict(item)
            if "children" in item:
                item["children"] = prune(item["children"])
                if not item["children"]:
                    del item["children"]
            if item["type"] != "execution-environment" or item["id"] in used:
                result.append(item)
        return result

    bound = {k: v for k, v in deployment.items() if k not in {"placements", "links"}}
    bound["nodes"] = prune(deployment["nodes"])
    bound["placements"] = kept
    placed = {p["element"] for p in deployment["placements"]}
    links = []
    for link in deployment.get("links", []):
        ends = [bindings.get(end, end) if end in placed else end for end in (link["from"], link["to"])]
        if all(end in bindings.values() or end not in placed for end in ends):
            links.append({**link, "from": ends[0], "to": ends[1]})
    if links:
        bound["links"] = links
    return bound, gaps


def render_deployment_plan(deployment: dict, gaps: list[str]) -> str:
    return (
        "# Deployment plan\n\n"
        "Drafted by import-infra from the infrastructure input and the `--bindings` file. "
        "Review the gaps, then copy the `deployment` section into the architecture plan; "
        "its placements name the bound containers by id.\n\n```yaml\n"
        + yaml.safe_dump({"deployment": deployment, "gaps": gaps}, allow_unicode=True, sort_keys=False)
        + "```\n"
    )
