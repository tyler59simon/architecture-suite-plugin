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

NETWORKS = {
    "aws_vpc": "aws",
    "AWS::EC2::VPC": "aws",
    "google_compute_network": "gcp",
    "azurerm_virtual_network": "azure",
    "Microsoft.Network/virtualNetworks": "azure",
}
SUBNETS = {
    "aws_subnet": "aws",
    "AWS::EC2::Subnet": "aws",
    "google_compute_subnetwork": "gcp",
    "azurerm_subnet": "azure",
    "Microsoft.Network/virtualNetworks/subnets": "azure",
}
CLUSTERS = {
    "aws_eks_cluster": "aws",
    "AWS::EKS::Cluster": "aws",
    "google_container_cluster": "gcp",
    "azurerm_kubernetes_cluster": "azure",
    "Microsoft.ContainerService/managedClusters": "azure",
}
# Azure resource groups: every resource names its group, which the draft draws itself.
GROUPS = {"azurerm_resource_group", "Microsoft.Resources/resourceGroups"}
# Azure infrastructure that is not regional sits in its resource group.
GLOBAL = {
    "azurerm_cdn_frontdoor_profile",
    "azurerm_cdn_frontdoor_firewall_policy",
    "azurerm_dns_zone",
    "Microsoft.Cdn/profiles",
    "Microsoft.Network/FrontDoorWebApplicationFirewallPolicies",
    "Microsoft.Network/dnsZones",
}
# Resource type -> (provider, infrastructure role, official service for the icon).
INFRASTRUCTURE = {
    "aws_lb": ("aws", "load-balancer", "Elastic Load Balancing"),
    "aws_alb": ("aws", "load-balancer", "Elastic Load Balancing"),
    "AWS::ElasticLoadBalancingV2::LoadBalancer": ("aws", "load-balancer", "Elastic Load Balancing"),
    "google_compute_global_forwarding_rule": ("gcp", "load-balancer", "Cloud Load Balancing"),
    "google_compute_forwarding_rule": ("gcp", "load-balancer", "Cloud Load Balancing"),
    "google_compute_security_policy": ("gcp", "waf", "Cloud Armor"),
    "google_compute_region_security_policy": ("gcp", "waf", "Cloud Armor"),
    "azurerm_lb": ("azure", "load-balancer", "Load Balancers"),
    "azurerm_application_gateway": ("azure", "load-balancer", "Application Gateways"),
    "azurerm_cdn_frontdoor_profile": ("azure", "cdn", "Front Door and CDN Profiles"),
    "azurerm_web_application_firewall_policy": (
        "azure",
        "waf",
        "Web Application Firewall Policies(WAF)",
    ),
    "azurerm_cdn_frontdoor_firewall_policy": (
        "azure",
        "waf",
        "Web Application Firewall Policies(WAF)",
    ),
    "azurerm_firewall": ("azure", "firewall", "Firewalls"),
    "azurerm_dns_zone": ("azure", "dns", "DNS Zones"),
    "azurerm_nat_gateway": ("azure", "nat", "NAT"),
    "azurerm_virtual_network_gateway": ("azure", "vpn-gateway", "Virtual Network Gateways"),
    "azurerm_api_management": ("azure", "api-gateway", "API Management Services"),
    "Microsoft.Network/loadBalancers": ("azure", "load-balancer", "Load Balancers"),
    "Microsoft.Network/applicationGateways": ("azure", "load-balancer", "Application Gateways"),
    "Microsoft.Cdn/profiles": ("azure", "cdn", "Front Door and CDN Profiles"),
    "Microsoft.Network/ApplicationGatewayWebApplicationFirewallPolicies": (
        "azure",
        "waf",
        "Web Application Firewall Policies(WAF)",
    ),
    "Microsoft.Network/FrontDoorWebApplicationFirewallPolicies": (
        "azure",
        "waf",
        "Web Application Firewall Policies(WAF)",
    ),
    "Microsoft.Network/azureFirewalls": ("azure", "firewall", "Firewalls"),
    "Microsoft.Network/dnsZones": ("azure", "dns", "DNS Zones"),
    "Microsoft.Network/natGateways": ("azure", "nat", "NAT"),
    "Microsoft.Network/virtualNetworkGateways": ("azure", "vpn-gateway", "Virtual Network Gateways"),
    "Microsoft.ApiManagement/service": ("azure", "api-gateway", "API Management Services"),
    "kubernetes/Ingress": (None, "ingress", None),
}
# Load-balancer plumbing: it routes traffic, and is drawn as the links it makes.
ROUTING = {
    "aws_lb_target_group",
    "aws_alb_target_group",
    "aws_lb_listener",
    "aws_alb_listener",
    "aws_lb_listener_rule",
    "aws_alb_listener_rule",
    "aws_lb_target_group_attachment",
    "aws_autoscaling_attachment",
    "AWS::ElasticLoadBalancingV2::TargetGroup",
    "AWS::ElasticLoadBalancingV2::Listener",
    "AWS::ElasticLoadBalancingV2::ListenerRule",
    "google_compute_backend_service",
    "google_compute_region_backend_service",
    "google_compute_url_map",
    "google_compute_target_http_proxy",
    "google_compute_target_https_proxy",
    "google_compute_region_url_map",
    "google_compute_region_target_http_proxy",
    "google_compute_region_target_https_proxy",
    "azurerm_public_ip",
    "azurerm_lb_backend_address_pool",
    "azurerm_lb_rule",
    "azurerm_lb_probe",
    "azurerm_network_interface_backend_address_pool_association",
    "azurerm_network_interface_application_gateway_backend_address_pool_association",
    "azurerm_cdn_frontdoor_endpoint",
    "azurerm_cdn_frontdoor_origin_group",
    "azurerm_cdn_frontdoor_origin",
    "azurerm_cdn_frontdoor_route",
    "azurerm_cdn_frontdoor_security_policy",
    "Microsoft.Network/publicIPAddresses",
    "Microsoft.Network/loadBalancers/backendAddressPools",
    "Microsoft.Cdn/profiles/afdEndpoints",
    "Microsoft.Cdn/profiles/afdEndpoints/routes",
    "Microsoft.Cdn/profiles/originGroups",
    "Microsoft.Cdn/profiles/originGroups/origins",
    "Microsoft.Cdn/profiles/securityPolicies",
}
# Routing behind the frontend: once a walk from a load balancer reaches one of these, it
# never climbs back to another frontend's listeners, URL maps or proxies.
BACKENDS = {
    "aws_lb_target_group",
    "aws_alb_target_group",
    "aws_lb_target_group_attachment",
    "aws_autoscaling_attachment",
    "AWS::ElasticLoadBalancingV2::TargetGroup",
    "google_compute_backend_service",
    "google_compute_region_backend_service",
    "kubernetes/Service",
    "azurerm_lb_backend_address_pool",
    "azurerm_network_interface_backend_address_pool_association",
    "azurerm_network_interface_application_gateway_backend_address_pool_association",
    "azurerm_cdn_frontdoor_origin_group",
    "azurerm_cdn_frontdoor_origin",
    "Microsoft.Network/loadBalancers/backendAddressPools",
    "Microsoft.Cdn/profiles/originGroups",
    "Microsoft.Cdn/profiles/originGroups/origins",
}
# A walk from a load balancer continues through a VM's network interface to the VM: the
# interface names the backend pool (or, in ARM, the gateway that holds it inline).
THROUGH_BACKENDS = {"azurerm_network_interface", "Microsoft.Network/networkInterfaces"}
# References that say where a resource belongs, not where traffic goes: a Front Door
# origin group names its profile even when no route sends traffic to it.
OWNERSHIP = {
    frozenset({"azurerm_cdn_frontdoor_profile", "azurerm_cdn_frontdoor_origin_group"}),
    frozenset({"Microsoft.Cdn/profiles", "Microsoft.Cdn/profiles/originGroups"}),
}
WAFS = {
    "google_compute_security_policy",
    "google_compute_region_security_policy",
    "azurerm_web_application_firewall_policy",
    "azurerm_cdn_frontdoor_firewall_policy",
    "Microsoft.Network/ApplicationGatewayWebApplicationFirewallPolicies",
    "Microsoft.Network/FrontDoorWebApplicationFirewallPolicies",
}
# References that carry traffic or configuration; deployment ordering does not route.
ROUTE_EDGES = {"explicit-reference", "resolved-resource-id", "selector", "ingress-backend"}
# Placed by their stated location, even when they name a subnet (Direct VPC egress).
# Azure App Service and Function Apps: VNet integration is egress, as with Cloud Run.
PLACED_BY_LOCATION = {
    "google_cloud_run_v2_service",
    "google_cloud_run_service",
    "azurerm_linux_web_app",
    "azurerm_windows_web_app",
    "azurerm_linux_function_app",
    "azurerm_windows_function_app",
    "Microsoft.Web/sites",
}
# A workload reaches its subnet through its launch or instance template, an Azure VM
# through its network interface, and a container app through its environment.
TEMPLATES = {
    "aws_launch_template",
    "aws_launch_configuration",
    "AWS::EC2::LaunchTemplate",
    "google_compute_instance_template",
    "google_compute_region_instance_template",
    "azurerm_network_interface",
    "azurerm_container_app_environment",
    "azurerm_service_plan",
    "Microsoft.Network/networkInterfaces",
    "Microsoft.App/managedEnvironments",
    "Microsoft.Web/serverfarms",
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
    "azurerm_linux_virtual_machine": ("azure", None, ()),
    "azurerm_windows_virtual_machine": ("azure", None, ()),
    "azurerm_linux_virtual_machine_scale_set": ("azure", "instances", ("instances",)),
    "azurerm_windows_virtual_machine_scale_set": ("azure", "instances", ("instances",)),
    "azurerm_orchestrated_virtual_machine_scale_set": ("azure", "instances", ("instances",)),
    "azurerm_container_app": ("azure", None, ()),
    "azurerm_linux_web_app": ("azure", None, ()),
    "azurerm_windows_web_app": ("azure", None, ()),
    "azurerm_linux_function_app": ("azure", None, ()),
    "azurerm_windows_function_app": ("azure", None, ()),
    "Microsoft.Compute/virtualMachines": ("azure", None, ()),
    # `capacity` is the scale set's `sku.capacity`, lifted by arm.read_template.
    "Microsoft.Compute/virtualMachineScaleSets": ("azure", "instances", ("capacity",)),
    "Microsoft.Web/sites": ("azure", None, ()),
    "Microsoft.App/containerApps": ("azure", None, ()),
    "kubernetes/Deployment": (None, "pods", ("replicas",)),
    "kubernetes/StatefulSet": (None, "pods", ("replicas",)),
}
# ARM resource types are case-insensitive: `microsoft.web/sites` is `Microsoft.Web/sites`.
_AZURE_TYPES = {
    kind.lower(): kind
    for table in (NETWORKS, SUBNETS, CLUSTERS, GROUPS, GLOBAL, INFRASTRUCTURE, ROUTING,
                  BACKENDS, THROUGH_BACKENDS, WAFS, PLACED_BY_LOCATION, TEMPLATES, WORKLOADS)
    for kind in table
    if kind.startswith("Microsoft.")
}


def azure_type(kind: str) -> str:
    """An ARM or Bicep resource type spelled as the deployment tables spell it."""
    return _AZURE_TYPES.get(kind.lower(), kind)


def _template_scoped(resource: dict) -> bool:
    """An ARM or Bicep resource: its resource group and location come from the deployment."""
    return resource["type"].startswith("Microsoft.")


# The root node each provider's draft starts from.
ROOT_PROVIDERS = {"account": "aws", "project": "gcp", "subscription": "azure"}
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


def _has_items(resource: dict, key: str) -> bool:
    """The resource states a non-empty list under `key` (inline blocks, zones)."""
    props = resource["properties"] if isinstance(resource["properties"], dict) else {}
    return isinstance(props.get(key), list) and bool(props[key])


def _zones(resource: dict) -> list[str]:
    """The Azure zones a resource states: `zone` ("1") or `zones` (["1", "2"])."""
    props = resource["properties"] if isinstance(resource["properties"], dict) else {}
    stated = props.get("zones") if isinstance(props.get("zones"), list) else [props.get("zone")]
    return [str(z) for z in (_known(z) for z in stated) if z is not None]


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
    if kind in GROUPS:
        return "group"
    if kind in INFRASTRUCTURE:
        return "infrastructure"
    if kind in ROUTING:
        return "routing"
    if kind in TEMPLATES:
        return "template"
    if kind in WORKLOADS:
        return "workload"
    return "element"


def citation(resource: dict) -> str:
    """The file that declares a resource and the resource's address in it."""
    source = resource["evidence"]
    return source["reference"] + (f" ({source['resource']})" if source.get("resource") else "")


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
        if edge["kind"] == "depends-on":
            continue  # deployment ordering places nothing (a VM depending on a subnet)
        out.setdefault(edge["source_id"], []).append(edge["destination_id"])
        into.setdefault(edge["destination_id"], []).append(edge["source_id"])
    gaps: list[str] = []
    nodes: dict[str, dict] = {}  # id -> plan node; children are linked at the end
    parent: dict[str, str | None] = {}
    providers = set()

    def sourced(resource):
        """What the input shows is a candidate with its source; a placeholder has none."""
        if resource is None:
            return {"status": "unknown"}
        return {"evidence": citation(resource), "status": "inferred"}

    def node(ident, name, kind, under=None, source=None, **extra):
        if ident not in nodes:
            nodes[ident] = {"id": ident, "name": name, "type": kind, **sourced(source), **extra}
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

    def aws_region(region, source=None):
        if region:
            return node("aws-region-" + slugify(region), region, "region", aws_account(), source)
        if "aws-region-not-stated" not in nodes:
            gaps.append("AWS region: no subnet states an availability zone; name the region")
        return node("aws-region-not-stated", "AWS region", "region", aws_account())

    projects = {
        _prop(r, "project")
        for r in resources.values()
        if r["type"].startswith("google_") and _prop(r, "project")
    }

    def gcp_project(resource):
        """The project a resource names, or the only project the input names."""
        name = _prop(resource, "project") or (next(iter(projects)) if len(projects) == 1 else None)
        providers.add("gcp")
        if name:
            return node("gcp-project-" + slugify(str(name)), str(name), "project", None, resource)
        gap = f"{resource['id']}: its project is not stated; it sits in `Google Cloud project`"
        if gap not in gaps:
            gaps.append(gap)
        return node("gcp-project", "Google Cloud project", "project")

    def gcp_region(region, resource):
        project = gcp_project(resource)
        return node(f"{project}-{slugify(region)}", region, "region", project, resource)

    # Azure: subscription > resource group > region (user decision 2026-12-10). A group
    # whose resources sit in two regions holds two region frames.
    def azure_subscription():
        if "azure-subscription" not in nodes:
            gaps.append(
                "Azure subscription: the input does not name it; rename the `Azure subscription` node"
            )
            providers.add("azure")
        return node("azure-subscription", "Azure subscription", "subscription")

    def azure_group(resource):
        # Read as written: `_prop` would turn a group named `123` into a count.
        props = resource["properties"] if isinstance(resource["properties"], dict) else {}
        name = props.get("resource_group_name")
        if isinstance(name, str) and name.strip() and not name.startswith("["):
            return node("azure-rg-" + slugify(name), name, "resource-group", azure_subscription(), resource)
        gap = (
            "Resource group: an ARM or Bicep template deploys into a group it does not "
            "name; rename the `Resource group` node"
            if _template_scoped(resource)
            else f"{resource['id']}: its resource group is not stated; it sits in `Resource group`"
        )
        if gap not in gaps:
            gaps.append(gap)
        return node("azure-rg", "Resource group", "resource-group", azure_subscription())

    def azure_location(resource):
        """`West Europe` and `westeurope` name one region; None when not stated."""
        location = _prop(resource, "location")
        return location.lower().replace(" ", "") if isinstance(location, str) else None

    def azure_region(resource):
        # `azure-region-<region>-<group>`: Azure region names have no dashes, so a region
        # id never meets a group id or another group's region (groups `app`, `app-westus`).
        group = azure_group(resource)
        within = group.removeprefix("azure-")
        region = azure_location(resource)
        if region:
            return node(f"azure-region-{slugify(region)}-{within}", region, "region", group, resource)
        gap = (
            "Azure region: the template takes its locations from the deployment "
            "(`resourceGroup().location` or a parameter without a default); name the region"
            if _template_scoped(resource)
            else f"{resource['id']}: its location is not stated; it sits in `Azure region`"
        )
        if gap not in gaps:
            gaps.append(gap)
        return node(f"azure-region-unstated-{within}", "Azure region", "region", group)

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
                subnet_zone[s][:-1]: resources[s]
                for s, n in subnet_network.items()
                if n == ident and s in subnet_zone
            }
            under = aws_region(*next(iter(regions.items()))) if len(regions) == 1 else aws_region(None)
        elif NETWORKS[r["type"]] == "azure":
            if ident not in nodes and _has_items(r, "subnet"):
                gaps.append(
                    f"{ident}: its inline subnets are not drawn; declare them as azurerm_subnet"
                )
            return node(ident, ident, "vnet", azure_region(r), r)
        else:
            under = gcp_project(r)
        return node(ident, ident, "vpc", under, r)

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
            under = node(f"zone-{network}-{slugify(zone)}", zone, "availability-zone", under, r)
        technology = _prop(r, "region") if SUBNETS[r["type"]] == "gcp" else None
        return node(ident, ident, "subnet", under, r, **({"technology": technology} if technology else {}))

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
            under = gcp_region(region, r) if region else gcp_project(r)
        elif provider == "azure":
            under = azure_region(r)  # AKS without a stated subnet uses a network Azure manages
        else:
            gaps.append(f"{ident}: its subnets are not in the input; it sits in the region")
            under = aws_region(None)
        return node(ident, ident, "cluster", under, r)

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
            host = gcp_project(r)
        elif provider == "azure":
            # On its VNet when it names subnets (an Application Gateway, an internal load
            # balancer); otherwise in its region, or in its group when it is global.
            networks = {subnet_network[s] for s in of_kind(ident, "subnet")} - {None}
            if len(networks) == 1:
                host = network_node(next(iter(networks)))
            elif r["type"] in GLOBAL:
                host = azure_group(r)
            else:
                host = azure_region(r)
        elif len(clusters) == 1:
            host = clusters[0]
        else:
            gaps.append(f"{ident}: {_clusters(clusters)}; place it by hand")
            continue
        entry = {"id": ident, "name": ident, "role": role, **sourced(r)}
        if service:
            entry[f"{provider}_service"] = service
        nodes[host].setdefault("infrastructure", []).append(entry)
    infrastructure = {
        entry["id"] for n in nodes.values() for entry in n.get("infrastructure", [])
    }

    # --- Workloads -----------------------------------------------------------------
    placements = []
    placed = set()
    zone_group = {}  # Azure zone node -> its deployment group (`Zone 1`)
    for ident, r in resources.items():
        if kinds[ident] != "workload":
            continue
        provider, replicas, count_keys = WORKLOADS[r["type"]]
        reached, frontier = set(), [] if r["type"] in PLACED_BY_LOCATION else [ident]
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
                hosts = [gcp_region(location, r)]
        if not hosts and provider == "azure":
            if r["type"] in PLACED_BY_LOCATION:
                hosts = [azure_region(r)]  # the `Azure region` placeholder when unstated
            elif azure_location(r):
                gaps.append(f"{ident}: no subnet found in the input; it sits on its region")
                hosts = [azure_region(r)]
        if not hosts:
            gaps.append(f"{ident}: no subnet or cluster found in the input; it is not placed")
            continue
        # Azure subnets span zones: a zonal workload is drawn in each zone it names,
        # inside its subnet (or its region when it has no subnet).
        zoned = _zones(r) if provider == "azure" else []
        if zoned:
            hosts = [
                node(f"zone-{h}-{slugify(z)}", f"Zone {z}", "availability-zone", h, r)
                for h in hosts
                for z in dict.fromkeys(zoned)
            ]
            for h in hosts:
                zone_group[h] = nodes[h]["name"]
        counts = [_prop(r, k) for k in count_keys]
        count = None
        if counts and isinstance(counts[0], int):
            count = counts[0]
        elif len(counts) == 3 and all(isinstance(c, int) for c in counts[1:]):
            count = f"{counts[1]}..{counts[2]}" if counts[1] != counts[2] else counts[1]
        if count == 0:
            # A node cannot hold zero instances; the workload is drawn without a count.
            gaps.append(f"{ident}: scaled to 0 {replicas}; drawn without a count")
            count = None
        elif replicas and count is None:
            gaps.append(f"{ident}: the number of {replicas} is not stated")
        if replicas and count is not None and len(hosts) > 1:
            where = "zones" if zoned else "subnets"
            gaps.append(
                f"{ident}: {count} {replicas} across {len(hosts)} {where}; "
                f"the count per {where[:-1]} is not stated"
            )
        for host in hosts:
            target = host
            # Replicas run in an execution environment, which sits in a subnet, cluster or
            # Azure zone; on a region the workload is placed directly, without its count.
            if replicas and nodes[host]["type"] in {"subnet", "cluster", "availability-zone"}:
                extra = {"instances": count} if count is not None and len(hosts) == 1 else {}
                target = node(
                    f"ee-{host}-{ident}", f"{ident} {replicas}", "execution-environment", host, r, **extra
                )
            elif replicas and count is not None:
                gaps.append(f"{ident}: {count} {replicas} in {nodes[host]['name']}; no subnet to draw them in")
            placement = {"element": ident, "node": target, **sourced(r)}
            zone = subnet_zone.get(host) or zone_group.get(host)
            if zone:
                placement["groups"] = [zone]
            placements.append(placement)
        placed.add(ident)
    # An element in one zone joins every zone group, so the multi-zone workloads it talks
    # to link to it from each zone (as a primary database serves both zones' services).
    zones = sorted({g for p in placements for g in p.get("groups", [])})
    by_element = {}
    for placement in placements:
        by_element.setdefault(placement["element"], []).append(placement)
    for element_placements in by_element.values():
        if len(element_placements) == 1 and "groups" in element_placements[0] and len(zones) > 1:
            element_placements[0]["groups"] = zones

    # --- Links: load-balancer routing, then references between infrastructure -------
    links, seen = [], set()

    def link(source, target, description):
        if (source, target) not in seen and source != target:
            seen.add((source, target))
            links.append({"from": source, "to": target, "description": description})

    routes = [e for e in topology["relationships"] if e["kind"] in ROUTE_EDGES]
    neighbours = {}
    for edge in routes:
        neighbours.setdefault(edge["source_id"], []).append(edge["destination_id"])
        neighbours.setdefault(edge["destination_id"], []).append(edge["source_id"])
    for ident in (i for i in resources if i in infrastructure):  # in input order
        if resources[ident]["type"] in WAFS:
            continue
        visited, frontier = {ident}, [(ident, False)]
        while frontier:  # through listeners, URL maps and proxies, then backends
            current, behind = frontier.pop()
            for other in neighbours.get(current, []):
                if other in visited:
                    continue
                kind = resources.get(other, {}).get("type")
                if frozenset({resources[current]["type"], kind}) in OWNERSHIP:
                    continue  # belongs to the frontend; only a configured route uses it
                if kind in THROUGH_BACKENDS:
                    visited.add(other)  # a backend pool reaches a VM through its NIC
                    frontier.append((other, True))
                elif kinds.get(other) == "routing":
                    if behind and kind not in BACKENDS:
                        continue  # another frontend's listener or URL map
                    visited.add(other)
                    frontier.append((other, behind or kind in BACKENDS))
                elif other in placed:
                    visited.add(other)
                    link(ident, other, "Routes requests")
                elif kind in WAFS:
                    visited.add(other)
                    link(other, ident, "Filters requests")
    for edge in routes:
        source, target = edge["source_id"], edge["destination_id"]
        # A gateway naming its WAF policy is already drawn as the WAF filtering it.
        if (source, target) in seen or (target, source) in seen:
            continue
        if source in infrastructure and target in infrastructure:
            link(source, target, "Routes requests")

    consumed = {
        i
        for i, k in kinds.items()
        if k in {"network", "subnet", "cluster", "infrastructure", "routing", "template", "group"}
        and resources[i]["type"] != "kubernetes/Service"
        or i in infrastructure
    }
    # A container that refers to a consumed resource (a database subnet group naming its
    # subnets) is not placed by this draft; a person places or links it. Every Azure
    # resource names its resource group, which places nothing.
    for ident in resources:
        if ident in consumed or kinds[ident] == "workload":
            continue
        targets = [t for t in out.get(ident, []) if t in consumed and kinds[t] != "group"]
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
            root["provider"] = ROOT_PROVIDERS[root["type"]]
    deployment["nodes"] = roots
    deployment["placements"] = placements
    if links:
        deployment["links"] = links
    return deployment, consumed, gaps


def bound_deployment(
    deployment: dict, bindings: dict, draft_gaps: list[str] = ()
) -> tuple[dict, list[str]]:
    """The drafted deployment with workloads replaced by the model containers they are
    bound to (`--bindings`), ready to paste into the main plan. Placements and links of
    an unbound workload are left out, with a gap for each; the draft's own gaps carry
    over."""
    gaps, kept = list(draft_gaps), {}
    for placement in deployment["placements"]:
        element = placement["element"]
        if element in bindings:
            bound = {**placement, "element": bindings[element]}
            key = (bound["element"], bound["node"], tuple(bound.get("groups", [])))
            if key in kept:  # two resources bound to one container on one node
                cited = [
                    ref
                    for value in (kept[key].get("evidence", []), bound.get("evidence", []))
                    for ref in ([value] if isinstance(value, str) else value)
                ]
                if cited:
                    kept[key]["evidence"] = list(dict.fromkeys(cited))
            else:
                kept[key] = bound
        else:
            gap = f"{element}: not bound to a container; its placements are left out"
            if gap not in gaps:
                gaps.append(gap)
    kept = list(kept.values())
    drafted = {p["element"] for p in deployment["placements"]}
    gaps += [
        f"{source}: bound to {target}, but the draft did not place it"
        for source, target in bindings.items()
        if source not in drafted
    ]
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
        ends = (link["from"], link["to"])
        # An end that was a placed workload must be bound; infrastructure ends stay.
        if all(end in bindings or end not in placed for end in ends):
            source, target = (bindings.get(end, end) if end in placed else end for end in ends)
            links.append({**link, "from": source, "to": target})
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
