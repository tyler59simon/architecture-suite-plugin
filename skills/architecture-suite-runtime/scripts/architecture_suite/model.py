"""Schema 3.x validation and scope projection."""

from __future__ import annotations
from collections import Counter, defaultdict
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
from typing import Any
import unicodedata
from .safety import contains_secret

SCHEMA_VERSION = "3.1"
READABLE_VERSIONS = ("3.0", "3.1")  # 3.1 added triggers and callers in deployments
DIRECTIONS = ("auto", "down", "right")  # a view's reading direction
VIEW_LEVELS = (
    ("system-context", "context", "01-system-context"),
    ("containers", "container", "02-containers"),
    ("components", "component", "03-components"),
    ("code", "code", "04-code"),
)
VIEW_NAMES = {
    "context": "System context",
    "container": "Containers",
    "component": "Components",
    "code": "Code",
}
VIEW_FOLDERS = {t: f for _, t, f in VIEW_LEVELS}
OVERVIEW_ID, OVERVIEW_FOLDER = "overview", "05-overview"
VALIDATION_PROFILES = ("context", "container", "component", "code")
ELEMENT_TYPE_DEPTH = {
    "person": 1,
    "trigger": 1,
    "software_system": 1,
    "container": 2,
    "component": 3,
    "code": 4,
}
VIEW_TYPE_DEPTH = dict(zip(VALIDATION_PROFILES, range(1, 5)))
VIEW_BOUNDARY_TYPES = {
    "container": "software_system",
    "component": "container",
    "code": "component",
}
# What starts a flow without a person or a system: not a C4 element, drawn beside them.
TRIGGER_KINDS = ("schedule", "event", "webhook", "manual", "device")
# Whose an external system is. Optional: the plan states it, nothing guesses it.
EXTERNAL_KINDS = {"vendor": "Vendor", "partner": "Partner", "internal": "Internal, other team"}
OUTSIDE_TYPES = {"person", "trigger", "software_system"}  # an external system, when software
NO_CALLER_GAP = "Caller not confirmed: "
ID_PATTERN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
# Optional per-claim status, weakest first. Absent means "not stated" and renders as today.
CLAIM_STATUSES = ("unknown", "proposed", "inferred", "observed")

NODE_TYPES = frozenset(
    {
        "cloud",
        "organization",
        "folder",
        "project",
        "zone",
        "account",
        "region",
        "vpc",
        "availability-zone",
        "subnet",
        "cluster",
        "tenant",
        "management-group",
        "subscription",
        "resource-group",
        "vnet",
        "device",
        "off-cloud",
        "execution-environment",
    }
)
INFRASTRUCTURE_ROLES = frozenset(
    {
        "load-balancer",
        "api-gateway",
        "waf",
        "firewall",
        "dns",
        "cdn",
        "nat",
        "vpn-gateway",
        "ingress",
    }
)
_RUNTIME_PARENTS = {"device", "off-cloud", "execution-environment"}
SITE_TYPES = {"device", "off-cloud"}
# Allowed parent types per node type, by the provider of the node's cloud root. Under a
# device or off-cloud root (provider None) only execution environments, devices and
# off-cloud sites nest (SITE_TYPES are checked separately); every cloud-only type gets an
# empty set, so it is always out of place there.
NODE_PARENT_TYPES = {
    "aws": {
        "account": {"cloud"},
        "region": {"account"},
        "vpc": {"region"},
        "availability-zone": {"vpc"},
        "subnet": {"availability-zone", "vpc"},
        "cluster": {"subnet", "availability-zone", "vpc", "region"},
        # Pods in a cluster, tasks or instances in a subnet.
        "execution-environment": _RUNTIME_PARENTS | {"cluster", "subnet"},
    },
    "gcp": {
        "organization": {"cloud"},
        "folder": {"organization", "folder"},
        "project": {"cloud", "organization", "folder"},
        "region": {"project"},
        "vpc": {"project", "region"},
        "zone": {"region", "vpc"},
        "subnet": {"region", "zone", "vpc"},
        "cluster": {"subnet", "zone", "vpc", "region", "project"},
        "execution-environment": _RUNTIME_PARENTS | {"cluster", "subnet"},
    },
    # A resource group and a region nest either way round. Azure subnets span the zones of
    # their region, so a zone may sit in a subnet as well as hold one.
    "azure": {
        "tenant": {"cloud"},
        "management-group": {"cloud", "tenant", "management-group"},
        "subscription": {"cloud", "tenant", "management-group"},
        "resource-group": {"subscription", "region"},
        "region": {"subscription", "resource-group"},
        "vnet": {"region", "resource-group"},
        "availability-zone": {"region", "vnet", "subnet"},
        "subnet": {"vnet", "availability-zone"},
        "cluster": {"subnet", "availability-zone", "vnet", "region", "resource-group"},
        # A zonal scale set's instances in one zone of a subnet: subnet > zone > instances.
        "execution-environment": _RUNTIME_PARENTS | {"cluster", "subnet", "availability-zone"},
    },
    None: {
        **{t: set() for t in NODE_TYPES - _RUNTIME_PARENTS - {"cloud"}},
        "execution-environment": _RUNTIME_PARENTS,
    },
}
# Boundaries that belong to another provider's hierarchy.
_AZURE_ONLY = {"tenant", "management-group", "subscription", "resource-group", "vnet"}
FOREIGN_NODE_TYPES = {
    "aws": {"organization", "folder", "project", "zone"} | _AZURE_ONLY,
    "gcp": {"account", "availability-zone"} | _AZURE_ONLY,
    "azure": {"organization", "folder", "project", "zone", "account", "vpc"},
}
# Structurizr's instance counts: "3", or a range "1..5", "0..N", "2..*".
INSTANCES_PATTERN = re.compile(r"([1-9][0-9]*)|([0-9]+)\.\.([0-9]+|N|\*)")


SLUG_MAX = 80


def slugify(value: str, fallback: str = "item") -> str:
    """ASCII ID; Latin text (accents included) maps as before.

    Characters with no ASCII form (CJK, Arabic, emoji) and over-long names add a short
    stable hash, so distinct names keep distinct IDs and IDs stay usable as file names.
    """
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    lost = any(
        ord(c) > 127
        and unicodedata.category(c)[0] in "LNS"
        and not re.search(r"[A-Za-z0-9]", unicodedata.normalize("NFKD", c))
        for c in value
    )
    if not lost and len(slug) <= SLUG_MAX:
        return slug or fallback
    digest = hashlib.sha256(value.strip().lower().encode("utf-8")).hexdigest()[:8]
    return "-".join((slug[:SLUG_MAX].strip("-") or fallback, digest))


def view_id_for(view_type: str, boundary_id: str) -> str:
    return f"{view_type}-{boundary_id}"


def deployment_view_id(environment_id: str) -> str:
    """The deployment view of an environment: `deployment` for the shorthand's `default`."""
    return "deployment" + ("" if environment_id == "default" else "-" + environment_id)


def weaker(first: str | None, second: str | None) -> str | None:
    """The weaker of two claims. None is a claim with evidence, as strong as `observed`."""
    order = CLAIM_STATUSES.index
    return min(first or "observed", second or "observed", key=order) if (
        {first, second} - {None, "observed"}
    ) else second


def reached_through(deployment: dict, starts, links=None) -> set[str]:
    """The ids that calls from `starts` reach directly or through infrastructure only. A link
    to a node reaches what runs on it; another workload or a person passes no call on."""
    onward: dict[str, set[str]] = {}
    for link in deployment["relationships"] if links is None else links:
        onward.setdefault(link["source_id"], set()).add(link["destination_id"])
    nodes = {n["id"] for n in deployment["nodes"]}
    for item in [*deployment["nodes"], *deployment["infrastructure_nodes"], *deployment["instances"]]:
        holder = item.get("node_id", item.get("parent_id"))
        if holder and item.get("role") is None:
            onward.setdefault(holder, set()).add(item["id"])
    passes = nodes | {i["id"] for i in deployment["infrastructure_nodes"]}
    found, stack = set(), list(starts)
    while stack:
        for ident in onward.get(stack.pop(), ()):
            if ident not in found:
                found.add(ident)
                if ident in passes:
                    stack.append(ident)
    return found


PROVIDER_NAMES = {"aws": "AWS", "gcp": "Google Cloud", "azure": "Azure"}


def deployment_providers(model: dict, environment_id: str) -> list[str]:
    """Where an environment runs, by display name: the clouds of its cloud root nodes, then
    "on-premises" when it has an off-cloud root. Devices alone (a browser) are not named."""
    roots = [
        n
        for n in model["deployment"]["nodes"]
        if n["environment"] == environment_id and not n.get("parent_id")
    ]
    clouds = [
        PROVIDER_NAMES[n["provider"]]
        for n in roots
        if n["type"] == "cloud" and n.get("provider") in PROVIDER_NAMES
    ]
    sites = ["on-premises"] if any(n["type"] == "off-cloud" for n in roots) else []
    return list(dict.fromkeys(clouds)) + sites


def deployment_title(model: dict, environment_id: str) -> str:
    """`<system> · <environment> deployment (<clouds>)`. Folders are named by environment,
    which can mix clouds, so the title says which clouds it runs on."""
    env = next(e for e in model["deployment"]["environments"] if e["id"] == environment_id)
    name = model["system"]["name"]
    title = (
        f"{name} · Deployment"
        if environment_id == "default"
        else f"{name} · {env['name']} deployment"
    )
    providers = deployment_providers(model, environment_id)
    return title + (f" ({', '.join(providers)})" if providers else "")


def load_model(path: Path, label: str = "") -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8-sig"))  # tolerate a BOM
    except json.JSONDecodeError as exc:
        hint = (
            "; expected architecture-model.json from plan-render --emit-model or analyze"
            if label == "--model"
            else ""
        )
        where = f"{label}: " if label else ""
        raise ValueError(
            f"{where}{path} is not valid JSON (line {exc.lineno}, column {exc.colno}): "
            f"{exc.msg}{hint}"
        ) from exc
    if not isinstance(value, dict):
        raise ValueError("Architecture model root must be a JSON object")
    return value


def normalize_validation_profile(profile: str = "full") -> str:
    profile = "code" if profile == "full" else profile
    if profile not in VALIDATION_PROFILES:
        raise ValueError(
            "validation profile must be full, context, container, component, or code"
        )
    return profile


def normalized_model(model: dict) -> dict:
    value = deepcopy(model)
    value.setdefault("schema_version", SCHEMA_VERSION)
    for key in ("elements", "relationships", "evidence"):
        value.setdefault(key, []).sort(key=lambda item: str(item.get("id", "")))
    value.setdefault("views", []).sort(
        key=lambda v: (
            VIEW_TYPE_DEPTH.get(v.get("type"), 9),
            v.get("boundary_id", ""),
            v.get("id", ""),
        )
    )
    for key in ("assumptions", "gaps"):
        value.setdefault(key, []).sort()
    if isinstance(value.get("deployment"), dict):
        deployment = value["deployment"]
        for key in ("environments", "nodes", "infrastructure_nodes", "relationships"):
            deployment.setdefault(key, []).sort(key=lambda item: str(item.get("id", "")))
        # By number, so instance 10 follows instance 2.
        deployment.setdefault("instances", []).sort(
            key=lambda i: (
                str(i.get("environment", "")),
                str(i.get("element_id", "")),
                i.get("instance_id", 0),
            )
        )
    return value


def project_model(model: dict, profile: str) -> dict:
    depth = VIEW_TYPE_DEPTH[normalize_validation_profile(profile)]
    result = deepcopy(model)
    result["elements"] = [
        e
        for e in result.get("elements", [])
        if ELEMENT_TYPE_DEPTH.get(e.get("type"), 99) <= depth
    ]
    visible = {e["id"] for e in result["elements"]}
    result["views"] = [
        v
        for v in result.get("views", [])
        if VIEW_TYPE_DEPTH.get(v.get("type"), 99) <= depth
    ]
    used = {r for v in result["views"] for r in v.get("relationship_ids", [])}
    result["relationships"] = [
        r
        for r in result.get("relationships", [])
        if r["id"] in used and {r["source_id"], r["destination_id"]} <= visible
    ]
    if "deployment" in result:
        if depth == 1:
            result.pop("deployment")
        else:
            deployment = result["deployment"]
            deployment["instances"] = [
                i
                for i in deployment.get("instances", [])
                if i.get("element_id") in visible
            ]
            kept = {
                item.get("id")
                for key in ("nodes", "infrastructure_nodes", "instances")
                for item in deployment.get(key, [])
            } | visible
            deployment["relationships"] = [
                r
                for r in deployment.get("relationships", [])
                if {r.get("source_id"), r.get("destination_id")} <= kept
            ]
    result["gaps"] = [
        g
        for g in result.get("gaps", [])
        if not (depth < 4 and ("L4" in g or "code structure" in g))
        and not (depth < 3 and "L3" in g)
        and not (depth < 2 and g.startswith(NO_CALLER_GAP))
    ]
    return normalized_model(result)


FLOW_FIELDS = ("id", "description", "technology", "status", "evidence_ids")


def merge_flows(ident: str, src: str, dst: str, entries: list[dict]) -> dict:
    """One arrow for these flows. A merged arrow keeps each flow's label data in
    `flows` so a view that draws only some of them can merge just those."""
    relationship = {
        "id": ident,
        "source_id": src,
        "destination_id": dst,
        "description": "; ".join(dict.fromkeys(e["description"] for e in entries)),
        "evidence_ids": sorted({r for e in entries for r in e.get("evidence_ids", [])}),
        "flow_ids": [e["id"] for e in entries],
    }
    technology = "; ".join(
        dict.fromkeys(e["technology"] for e in entries if e.get("technology"))
    )
    if technology:
        relationship["technology"] = technology
    # A merged arrow is only as certain as its weakest stated flow.
    declared = [e["status"] for e in entries if e.get("status") in CLAIM_STATUSES]
    if declared:
        relationship["status"] = min(declared, key=CLAIM_STATUSES.index)
    if len(entries) > 1:
        relationship["flows"] = [
            {k: e[k] for k in FLOW_FIELDS if k in e} for e in entries
        ]
    return relationship


def derive_views(
    elements: list[dict], flows: list[dict], layout: dict | None = None
) -> tuple[list[dict], list[dict], list[str]]:
    """Project each declared flow to the nearest visible ancestor in every scope."""
    by_id = {e["id"]: e for e in elements}
    systems = [
        e for e in elements if e["type"] == "software_system" and not e.get("external")
    ]
    system_id = systems[0]["id"]
    views = [
        {
            "id": "system-context",
            "type": "context",
            "element_ids": [
                e["id"] for e in elements if ELEMENT_TYPE_DEPTH[e["type"]] == 1
            ],
        }
    ]
    views.append(
        {
            "id": "containers",
            "type": "container",
            "boundary_id": system_id,
            "element_ids": [
                e["id"]
                for e in elements
                if e["id"] != system_id and ELEMENT_TYPE_DEPTH[e["type"]] <= 2
            ],
        }
    )
    for typ, parent_type in (("component", "container"), ("code", "component")):
        for parent in elements:
            children = [e["id"] for e in elements if e.get("parent_id") == parent["id"]]
            if parent["type"] == parent_type and children:
                views.append(
                    {
                        "id": view_id_for(typ, parent["id"]),
                        "type": typ,
                        "boundary_id": parent["id"],
                        "element_ids": children,
                    }
                )
    relationships, merges = [], []
    for view in views:
        visible = set(view["element_ids"])
        boundary = view.get("boundary_id")
        # Coarser dependencies remain outside the scope; sibling internals collapse to their container.
        if view["type"] in {"component", "code"}:
            visible.update(
                e["id"]
                for e in elements
                if e["type"] in {"person", "trigger", "software_system", "container"}
                and e["id"] not in {boundary, system_id}
            )
            if view["type"] == "code":
                visible.update(
                    e["id"]
                    for e in elements
                    if e["type"] == "component" and e["id"] != boundary
                )
                visible.discard(by_id[boundary].get("parent_id"))

        def ancestor(ident):
            seen = set()
            while ident not in visible and ident in by_id and ident not in seen:
                seen.add(ident)
                ident = by_id[ident].get("parent_id")
            return ident if ident in visible else None

        pairs: dict[tuple, list] = {}
        for flow in flows:
            src, dst = ancestor(flow["source_id"]), ancestor(flow["destination_id"])
            if not src or not dst or src == dst:
                continue
            if view["type"] in {"component", "code"} and not any(
                by_id[x].get("parent_id") == boundary for x in (src, dst)
            ):
                continue
            pairs.setdefault((src, dst), []).append(flow)
        used = set(view["element_ids"])
        view["relationship_ids"] = []
        for (src, dst), entries in pairs.items():
            ident = f"{view['id']}-r{len(view['relationship_ids']) + 1}"
            relationship = merge_flows(ident, src, dst, entries)
            relationships.append(relationship)
            view["relationship_ids"].append(ident)
            used.update((src, dst))
            if len(entries) > 1:
                merges.append(f"{ident}: " + ", ".join(e["id"] for e in entries))
        view["element_ids"] = [e["id"] for e in elements if e["id"] in used]
        if boundary and boundary not in view["element_ids"]:
            view["element_ids"].insert(0, boundary)
        scope = by_id.get(boundary, systems[0])["name"]
        view["title"] = f"{scope} · {VIEW_NAMES[view['type']]}"
        view["direction"] = (
            (layout or {})
            .get("views", {})
            .get(view["id"], (layout or {}).get("direction", "auto"))
        )
    return views, relationships, merges


def _entry_points(nodes: list[str], reached: set[str], arrows: dict[str, set[str]]) -> list[str]:
    """The fewest of `nodes` that must be started so that every one of them is reached,
    given what is `reached` already. A cycle gives one entry point: its first node."""

    def reach(start):
        seen, stack = set(start), list(start)
        while stack:
            for nxt in arrows.get(stack.pop(), ()):
                if nxt not in seen:
                    seen.add(nxt)
                    stack.append(nxt)
        return seen

    done, entries = reach(reached), []
    spans = {n: reach([n]) for n in nodes if n not in done}
    # An entry of a cycle or a chain reaches the most: its successors never reach more.
    for n in sorted(spans, key=lambda n: -len(spans[n])):
        if n not in done:
            entries.append(n)
            done |= spans[n]
    return sorted(entries, key=nodes.index)


def unstarted(elements: list[dict], views: list[dict], relationships: list[dict]) -> list[str]:
    """Ids of the system and containers that no person, trigger or outside system starts,
    directly or through others. A container without any flow is a separate finding."""
    by_id = {r["id"]: r for r in relationships}
    owned = {e["id"] for e in elements if e["type"] == "software_system" and not e.get("external")}
    outside = {e["id"] for e in elements if e["type"] in OUTSIDE_TYPES} - owned
    found = []
    for view in views:
        if view["type"] not in {"context", "container"}:
            continue
        arrows: dict[str, set[str]] = {}
        for r in (by_id[i] for i in view["relationship_ids"]):
            arrows.setdefault(r["source_id"], set()).add(r["destination_id"])
        linked = set(arrows) | {d for ends in arrows.values() for d in ends}
        nodes = (
            sorted(owned)
            if view["type"] == "context"
            else [e["id"] for e in elements if e["type"] == "container" and e["id"] in linked]
        )
        found += _entry_points(nodes, outside, arrows)
    return found


def format_findings(findings: list[dict], limit: int = 8) -> str:
    """One finding per line: "code: message (path)"."""
    lines = [
        f"{f.get('code', '')}: {f.get('message', '')}"
        + (f" ({f['path']})" if f.get("path") else "")
        for f in findings[:limit]
    ]
    if len(findings) > limit:
        lines.append(f"... and {len(findings) - limit} more")
    return "\n".join(lines)


def validate_model(model: dict, profile: str = "full") -> list[dict[str, str]]:
    """Validate model shape, C4 prefix, containment, endpoints, and placements."""
    from .aws import GLYPH_NAMES

    findings = []

    def add(code, message, path=""):
        findings.append({"code": code, "message": message, "path": path})

    depth = VIEW_TYPE_DEPTH[normalize_validation_profile(profile)]
    if not isinstance(model, dict):
        return [
            {"code": "model-object", "message": "Model must be an object", "path": ""}
        ]
    # Before the shape check: a 1.x model fails it everywhere, and this says why.
    version = model.get("schema_version")
    if version not in READABLE_VERSIONS:
        message = (
            "This model uses schema 2.0 from Architecture Suite 1.x; regenerate it "
            "from its plan with `plan-render --emit-model`"
            if version == "2.0"
            else "schema_version must be " + " or ".join(repr(v) for v in READABLE_VERSIONS)
        )
        return [{"code": "schema-version", "message": message, "path": "schema_version"}]
    from jsonschema import Draft202012Validator
    from .aws import ASSETS

    schema = json.loads(
        (ASSETS / "architecture-model.schema.json").read_text(encoding="utf-8")
    )
    shape_errors = sorted(
        Draft202012Validator(schema).iter_errors(model), key=lambda e: str(list(e.path))
    )
    if shape_errors:
        return [
            {
                "code": "model-schema",
                "message": e.message,
                "path": ".".join(map(str, e.path)),
            }
            for e in shape_errors
        ]
    system = model.get("system")
    if not isinstance(system, dict):
        add("system-required", "system must be an object", "system")
    else:
        for key in ("name", "description", "classification", "scope"):
            if not isinstance(system.get(key), str) or not system[key].strip():
                add("system-field", f"system.{key} must be non-empty", f"system.{key}")
    arrays = {}
    for key in ("elements", "relationships", "views", "evidence"):
        items = model.get(key)
        if not isinstance(items, list):
            add(f"{key}-array", f"{key} must be an array", key)
            items = []
        lookup = {}
        for i, item in enumerate(items):
            path = f"{key}[{i}]"
            if not isinstance(item, dict):
                add("entry-object", "Entry must be an object", path)
                continue
            ident = item.get("id")
            if not isinstance(ident, str) or not ID_PATTERN.fullmatch(ident):
                add("invalid-id", "IDs must be kebab-case", path)
                continue
            if ident in lookup:
                add("duplicate-id", f"Duplicate id {ident}", path)
            lookup[ident] = item
        arrays[key] = lookup
    elements, relationships, views, evidence = (
        arrays[k] for k in ("elements", "relationships", "views", "evidence")
    )
    owned_systems = [
        e
        for e in elements.values()
        if e.get("type") == "software_system" and not e.get("external")
    ]
    if len(owned_systems) != 1:
        add("system-boundary", "Exactly one owned software system is required")
    for ident, e in elements.items():
        typ = e.get("type")
        if typ not in ELEMENT_TYPE_DEPTH or ELEMENT_TYPE_DEPTH.get(typ, 99) > depth:
            add("element-depth", "Unsupported element type or selected depth", ident)
        for key in ("name", "description"):
            if not isinstance(e.get(key), str) or not e[key].strip():
                add("element-field", f"Element {key} required", ident)
        if (
            typ in VIEW_BOUNDARY_TYPES
            and elements.get(e.get("parent_id"), {}).get("type")
            != VIEW_BOUNDARY_TYPES[typ]
        ):
            add("element-hierarchy", "Missing or wrong parent type", ident)
        if typ in OUTSIDE_TYPES and e.get("parent_id"):
            add("element-hierarchy", "Context elements cannot have a parent", ident)
        if typ == "trigger" and e.get("kind") not in TRIGGER_KINDS:
            add("trigger-kind", "Trigger kind must be " + ", ".join(TRIGGER_KINDS), ident)
        if e.get("external") and "kind" in e and e["kind"] not in tuple(EXTERNAL_KINDS):
            add("external-kind", "External system kind must be " + ", ".join(EXTERNAL_KINDS), ident)
        if typ == "code" and (
            not isinstance(e.get("members"), list)
            or not e["members"]
            or not all(isinstance(x, str) and x.strip() for x in e["members"])
        ):
            add("code-members", "Code requires UML members", ident)
        if "confidence" in e and (
            not isinstance(e["confidence"], (int, float))
            or not 0 <= e["confidence"] <= 1
        ):
            add("confidence", "Confidence must be between 0 and 1", ident)
        if e.get("cloud") and (problem := _cloud_problem(e["cloud"])):
            add(*problem, ident)
        if "icon" in e and e["icon"] not in GLYPH_NAMES:
            add("element-icon", "icon must be one of " + ", ".join(GLYPH_NAMES), ident)
        for ref in e.get("evidence_ids", []):
            if ref not in evidence:
                add("evidence-reference", "Unknown evidence id", ident)
    for ident, r in relationships.items():
        if (
            r.get("source_id") not in elements
            or r.get("destination_id") not in elements
        ):
            add("relationship-endpoint", "Unknown relationship endpoint", ident)
        if r.get("source_id") == r.get("destination_id"):
            add("relationship-self", "Relationship endpoints must differ", ident)
        if not isinstance(r.get("description"), str) or not r["description"].strip():
            add("relationship-description", "Relationship description required", ident)
        if any(ref not in evidence for ref in r.get("evidence_ids", [])):
            add("evidence-reference", "Unknown relationship evidence", ident)
    for typ in VALIDATION_PROFILES[:depth]:
        count = sum(v.get("type") == typ for v in views.values())
        if typ in {"context", "container"} and count != 1:
            add("view-count", f"Exactly one {typ} view required")
        if typ in {"component", "code"} and count == 0:
            add(
                "view-prefix",
                f"Selected {typ} depth requires an evidenced {typ} view; choose a shallower --level",
            )
        parent_type = VIEW_BOUNDARY_TYPES.get(typ)
        if typ in {"component", "code"}:
            expected = {
                e["id"]
                for e in elements.values()
                if e.get("type") == parent_type
                and any(x.get("parent_id") == e["id"] for x in elements.values())
            }
            actual = [
                v.get("boundary_id") for v in views.values() if v.get("type") == typ
            ]
            if set(actual) != expected or len(actual) != len(set(actual)):
                add(
                    "view-scopes",
                    f"{typ} scopes must expand every eligible parent exactly once",
                )
    for ident, v in views.items():
        typ = v.get("type")
        if typ not in VIEW_TYPE_DEPTH or VIEW_TYPE_DEPTH.get(typ, 99) > depth:
            add("view-type", "Unsupported view or selected depth", ident)
        if (
            typ in VIEW_BOUNDARY_TYPES
            and elements.get(v.get("boundary_id"), {}).get("type")
            != VIEW_BOUNDARY_TYPES[typ]
        ):
            add("view-boundary", "Wrong view boundary type", ident)
        expected_id = {"context": "system-context", "container": "containers"}.get(typ)
        if expected_id is None and typ in {"component", "code"}:
            expected_id = view_id_for(typ, str(v.get("boundary_id")))
        if expected_id and ident != expected_id:
            add("view-id", "View id must match its canonical scope", ident)
        ids, rids = v.get("element_ids"), v.get("relationship_ids")
        if (
            not isinstance(ids, list)
            or len(ids) != len(set(map(str, ids)))
            or any(x not in elements for x in ids if isinstance(x, str))
        ):
            add("view-elements", "Invalid view element references", ident)
            ids = []
        if not isinstance(rids, list) or any(
            x not in relationships for x in rids if isinstance(x, str)
        ):
            add("view-relationships", "Invalid view relationship references", ident)
            rids = []
        for rid in rids:
            r = relationships.get(rid, {})
            if r.get("source_id") not in ids or r.get("destination_id") not in ids:
                add(
                    "view-endpoint",
                    "View must contain both relationship endpoints",
                    ident,
                )
        for eid in ids:
            element = elements.get(eid, {})
            etype = element.get("type")
            if typ == "context" and etype not in OUTSIDE_TYPES:
                add(
                    "view-scope", "Context cannot contain implementation details", ident
                )
            if typ == "container" and (
                etype in {"component", "code"}
                or etype == "container"
                and element.get("parent_id") != v.get("boundary_id")
            ):
                add("view-scope", "Container view must stay within its system", ident)
            if typ == "component" and (
                etype == "code"
                or etype == "component"
                and element.get("parent_id") != v.get("boundary_id")
            ):
                add(
                    "view-scope",
                    "Component view cannot expand sibling container internals",
                    ident,
                )
            if (
                typ == "code"
                and etype == "code"
                and element.get("parent_id") != v.get("boundary_id")
            ):
                add(
                    "view-scope",
                    "Code view cannot expand sibling component internals",
                    ident,
                )
        if v.get("direction", "auto") not in DIRECTIONS:
            add("view-direction", "Direction must be auto, down or right", ident)
    deployment = model.get("deployment")
    if deployment is not None:
        _deployment_findings(deployment, elements, relationships, evidence, add)
    if contains_secret(json.dumps(model, ensure_ascii=False)):
        add("credential", "Credential-like value must be redacted")
    return findings


def _cloud_problem(cloud) -> tuple[str, str] | None:
    """The finding code and message for cloud metadata outside the bundled catalog."""
    from .aws import CATALOG_PROVIDERS, catalog, provider_label

    provider = cloud.get("provider") if isinstance(cloud, dict) else None
    if provider not in CATALOG_PROVIDERS or cloud.get("service") not in catalog(provider):
        provider = provider if provider in CATALOG_PROVIDERS else "aws"
        return f"{provider}-service", f"Invalid {provider_label(provider)} service metadata"
    return None


def _instances_problem(value: str) -> bool:
    match = INSTANCES_PATTERN.fullmatch(value)
    if not match:
        return True
    low, high = match.group(2), match.group(3)
    return bool(low and high.isdigit() and int(low) > int(high))


# Deployment relationship endpoints the Structurizr DSL allows. Instance to instance
# is allowed too, but only as an implied link (linked_relationship_id set).
DEPLOYMENT_LINKS = {
    ("node", "node"),
    ("infrastructure", "node"),
    ("infrastructure", "infrastructure"),
    ("infrastructure", "instance"),
    ("instance", "infrastructure"),
    # A person, trigger or external system is on no node.
    ("outside", "infrastructure"),
    ("infrastructure", "outside"),
    ("outside", "node"),
    ("outside", "instance"),
    ("instance", "outside"),
}


def _deployment_findings(deployment, elements, relationships, evidence, add) -> None:
    """Semantic checks of a schema 3.x deployment; the JSON schema already checked its shape."""
    envs = {}
    for env in deployment["environments"]:
        ident = env["id"]
        if not ID_PATTERN.fullmatch(ident):
            add("deployment-id", "Deployment ids must be kebab-case", ident)
        if ident in envs:
            add("deployment-environment", f"Duplicate environment {ident}", ident)
        envs[ident] = env
        if not env["name"].strip():
            add("deployment-environment", "Environment name required", ident)
        groups = env.get("deployment_groups", [])
        if len(groups) != len(set(groups)):
            add("deployment-environment", "Duplicate deployment group", ident)
    if not envs:
        add("deployment-environment", "Deployment requires at least one environment")

    kinds = ("nodes", "infrastructure_nodes", "instances", "relationships")
    items = {kind: {} for kind in kinds}
    ids = list(elements)
    for kind in kinds:
        for item in deployment[kind]:
            ident = item["id"]
            ids.append(ident)
            items[kind][ident] = item
            if not ID_PATTERN.fullmatch(ident):
                add("deployment-id", "Deployment ids must be kebab-case", ident)
            if item["environment"] not in envs:
                add("deployment-environment", "Unknown environment", ident)
            if any(ref not in evidence for ref in item.get("evidence_ids", [])):
                add("evidence-reference", "Unknown deployment evidence", ident)
    # One id namespace: element and deployment ids name scene boxes side by side.
    repeated = sorted(i for i, n in Counter(ids).items() if n > 1)
    if repeated:
        add(
            "deployment-id",
            "Duplicate id across elements and deployment: " + ", ".join(repeated),
            ", ".join(repeated),
        )
    nodes, infra, instances, links = (items[kind] for kind in kinds)

    def in_env(item, ref, pool):
        return ref in pool and pool[ref]["environment"] == item["environment"]

    for nid, node in nodes.items():
        typ, parent_id = node["type"], node.get("parent_id")
        root, seen, parent = node, {nid}, parent_id
        while parent:
            if parent in seen or parent not in nodes:
                add("deployment-parent", "Missing or cyclic deployment parent", nid)
                root = None
                break
            seen.add(parent)
            root, parent = nodes[parent], nodes[parent].get("parent_id")
        if parent_id in nodes and not in_env(node, parent_id, nodes):
            add("deployment-parent", "Parent node is in another environment", nid)
        if typ not in NODE_TYPES:
            add("deployment-node", "Unsupported deployment node", nid)
            continue
        if typ == "cloud" and parent_id:
            add("deployment-node", "Cloud nodes have no parent", nid)
        if typ != "cloud" and node.get("provider"):
            add("deployment-node", "Only cloud nodes take a provider", nid)
        if "instances" in node and _instances_problem(node["instances"]):
            add("deployment-instances", "instances must be like 3, 1..5, 0..N or 2..*", nid)
        provider = root.get("provider") if root and root["type"] == "cloud" else None
        # A cloud that is not stated has no hierarchy to check against.
        unstated = bool(root and root["type"] == "cloud" and not provider)
        rules = {} if unstated else NODE_PARENT_TYPES[provider]
        if typ in FOREIGN_NODE_TYPES.get(provider, ()):
            cloud = PROVIDER_NAMES[provider]
            article = "an" if cloud[0] in "AEIOU" else "a"
            add("deployment-node", f"{typ} nodes are not part of {article} {cloud} deployment", nid)
        elif typ in rules and nodes.get(parent_id, {}).get("type") not in rules[typ]:
            add("deployment-hierarchy", "Invalid deployment boundary parent type", nid)
        # A device or on-premises site is a root, or sits in an off-cloud site (a store
        # holding its terminals); never inside a cloud boundary.
        if typ in SITE_TYPES and parent_id in nodes and nodes[parent_id]["type"] != "off-cloud":
            add(
                "deployment-hierarchy",
                "Devices and off-cloud nodes are roots or sit in an off-cloud node",
                nid,
            )

    for ident, item in infra.items():
        if not in_env(item, item["parent_id"], nodes):
            add(
                "deployment-infrastructure",
                "Infrastructure nodes need a parent node in the same environment",
                ident,
            )
        if item["role"] not in INFRASTRUCTURE_ROLES:
            add("deployment-infrastructure", "Unsupported infrastructure role", ident)
        if item.get("cloud") and (problem := _cloud_problem(item["cloud"])):
            add(*problem, ident)

    placed, numbers = set(), defaultdict(list)
    for ident, item in instances.items():
        env, element = item["environment"], item["element_id"]
        if elements.get(element, {}).get("type") not in ("container", "software_system"):
            add(
                "deployment-instance",
                "Instances need a container or software system",
                ident,
            )
        if not in_env(item, item["node_id"], nodes):
            add(
                "deployment-instance",
                "Instances need a node in the same environment",
                ident,
            )
        pair = (env, element, item["node_id"])
        if pair in placed:
            add(
                "deployment-instance",
                "Element already has an instance on this node; use the node's instances count",
                ident,
            )
        placed.add(pair)
        numbers[env, element].append(item["instance_id"])
        declared = envs.get(env, {}).get("deployment_groups", [])
        if any(g not in declared for g in item.get("deployment_groups", [])):
            add("deployment-instance", "Undeclared deployment group", ident)
    for (env, element), got in sorted(numbers.items()):
        if sorted(got) != list(range(1, len(got) + 1)):
            add(
                "deployment-instance",
                "instance_id must run 1..n per element and environment",
                f"{env}/{element}",
            )

    outside = {
        i for i, e in elements.items()
        if e.get("type") in {"person", "trigger"} or e.get("type") == "software_system" and e.get("external")
    }
    kind_of = {
        **{i: "outside" for i in outside},
        **{i: "node" for i in nodes},
        **{i: "infrastructure" for i in infra},
        **{i: "instance" for i in instances},
    }
    pool = {**nodes, **infra, **instances}
    for ident, rel in links.items():
        ends = (rel["source_id"], rel["destination_id"])
        if not all(end in outside or in_env(rel, end, pool) for end in ends):
            add(
                "deployment-relationship",
                "Relationship endpoints must exist in its environment",
                ident,
            )
            continue
        if elements.get(ends[1], {}).get("type") == "trigger":
            add("deployment-relationship", "A trigger starts flows, so no link leads to it", ident)
        linked = rel.get("linked_relationship_id")
        pair = tuple(kind_of[end] for end in ends)
        if pair not in DEPLOYMENT_LINKS and not (
            pair == ("instance", "instance") and linked is not None
        ):
            add(
                "deployment-relationship",
                f"A {pair[0]} cannot link to a {pair[1]}"
                + (" without linked_relationship_id" if pair == ("instance", "instance") else ""),
                ident,
            )
        if linked is not None and linked not in relationships:
            add("deployment-relationship", "Unknown linked relationship", ident)
