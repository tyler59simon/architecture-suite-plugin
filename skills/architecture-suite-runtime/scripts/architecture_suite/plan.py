"""Human-authored Markdown/YAML plan parser, lint, and fidelity compiler."""

from __future__ import annotations
from collections import Counter
from dataclasses import asdict, dataclass, field
import difflib
import json
import re
from typing import Any
import yaml
from .aws import CATALOG_PROVIDERS, GLYPH_NAMES, PROVIDERS, normalize_gcp_icon_style, provider_label, resolve_service
from .model import (
    CLAIM_STATUSES,
    FOREIGN_NODE_TYPES,
    ID_PATTERN,
    NO_CALLER_GAP,
    EXTERNAL_KINDS,
    OUTSIDE_TYPES,
    SCHEMA_VERSION,
    TRIGGER_KINDS,
    unstarted,
    derive_views,
    reached_through,
    slugify,
    validate_model,
)
from .safety import contains_secret, redact, safe_text

# Values left over from assets/architecture-plan-template.md or common stand-ins.
PLACEHOLDER = re.compile(r"(replace with\b|unspecified$|tbd$|todo$|\?+$)", re.IGNORECASE)

PLAN_SCHEMA_VERSION = "architecture-plan/v1"
SECTION_KEYS = (
    "system",
    "people",
    "triggers",
    "external_systems",
    "containers",
    "flows",
    "deployment",
    "layout",
    "evidence",
    "assumptions",
    "gaps",
)
ERROR, ADVISORY = "error", "advisory"
META_KEYS = {"schema_version", "title", "gcp_icon_style"}
CLOUD_ROOTS = {
    "aws": ("aws-cloud", "AWS Cloud"),
    "gcp": ("gcp-cloud", "Google Cloud"),
    "azure": ("azure-cloud", "Microsoft Azure"),
    None: ("unstated-cloud", "Cloud (provider not stated)"),
}
OFF_CLOUD_TYPES = {"device", "off-cloud"}
# Keys each part of a plan's deployment section may hold; any other key is a lint error.
DEPLOYMENT_KEYS = {
    "deployment": {"provider", "nodes", "placements", "links", "environments", "evidence", "status"},
    "environment": {"id", "name", "provider", "nodes", "placements", "links", "evidence", "status"},
    "node": {
        "id",
        "name",
        "type",
        "provider",
        "instances",
        "technology",
        "infrastructure",
        "children",
        "nodes",
        "evidence",
        "status",
    },
    "infrastructure": {
        "id", "name", "role", "technology", "aws_service", "gcp_service", "azure_service",
        "evidence", "status",
    },
    "placement": {
        "element", "element_id", "container", "node", "node_id", "groups", "deployment_groups",
        "evidence", "status",
    },
    "link": {"from", "to", "description", "technology", "evidence", "status"},
}


class PlanError(ValueError):
    """A plan cannot compile without silently losing or inventing facts."""


class _Loader(yaml.SafeLoader):
    pass


def _mapping(loader, node):
    result = {}
    for k, v in node.value:
        key = loader.construct_object(k)
        if not isinstance(key, str) or key in result:
            raise PlanError("Mapping keys must be unique strings")
        result[key] = loader.construct_object(v)
    return result


_Loader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _mapping)


def parse_yaml(source: str, line_offset: int = 0) -> Any:
    """Parse YAML; `line_offset` is the number of file lines before the first line of `source`."""
    if len(source) > 2_000_000:
        raise PlanError("Plan exceeds 2 MB")
    try:
        for token in yaml.scan(source):
            if isinstance(
                token,
                (yaml.tokens.AliasToken, yaml.tokens.AnchorToken, yaml.tokens.TagToken),
            ):
                raise PlanError("YAML anchors, aliases, and tags are unsupported")
        return yaml.load(source, Loader=_Loader)
    except (yaml.YAMLError, RecursionError) as exc:
        mark = getattr(exc, "problem_mark", None)
        if mark is not None:
            problem = getattr(exc, "problem", None) or str(exc)
            raise PlanError(
                f"Malformed YAML at line {line_offset + mark.line + 1}: {problem[:200]}"
            ) from exc
        raise PlanError(f"Malformed YAML: {str(exc)[:200]}") from exc


FENCE_OPEN = re.compile(r"\s*(`{3,}|~{3,})(.*)")


def _fenced_blocks(source: str):
    """Yield (language, body, start, closed) for each CommonMark fenced block.

    `language` is the first info-string word in lower case; `start` is the
    number of file lines before the body. Lines inside any fence are content,
    and a fence closes only on the same character at least as long as it opened.
    """
    fence = None
    for number, line in enumerate(source.splitlines(), 1):
        if fence is None:
            match = FENCE_OPEN.fullmatch(line)
            if match and not (match[1][0] == "`" and "`" in match[2]):
                words = match[2].split()
                fence = (match[1], words[0].lower() if words else "", number, [])
        elif re.fullmatch(r"\s*(`{3,}|~{3,})\s*", line) and (
            line.strip()[0] == fence[0][0] and len(line.strip()) >= len(fence[0])
        ):
            yield fence[1], "\n".join(fence[3]), fence[2], True
            fence = None
        else:
            fence[3].append(line)
    if fence is not None:
        yield fence[1], "\n".join(fence[3]), fence[2], False


def _plan_source(source: str) -> str:
    source = source.removeprefix("\ufeff")  # editors on Windows may add a BOM
    if len(source) > 2_000_000:
        raise PlanError("Plan exceeds 2 MB")
    return source


def parse_plan_document(source: str) -> dict:
    blocks = []
    for language, body, start, closed in _fenced_blocks(_plan_source(source)):
        if language in ("yaml", "yml"):
            if not closed:
                raise PlanError("Expected closed fenced YAML blocks")
            blocks.append((body, start))
    if not blocks:
        hint = fence_advisories(source)
        raise PlanError(
            "Expected closed fenced YAML blocks"
            + (f"; {hint[0].message} ({hint[0].where})" if hint else "")
        )
    result = {}
    for block, offset in blocks:
        value = parse_yaml(block, offset)
        if value in (None, {}, []):
            continue
        if not isinstance(value, dict):
            raise PlanError("A plan block must be a mapping")
        for key, item in value.items():
            if key not in result or result[key] in (None, [], {}):
                result[key] = item
            elif isinstance(result[key], list) and isinstance(item, list):
                result[key].extend(item)
            else:
                raise PlanError(f"Section {key!r} is already set by an earlier block")
    return result


@dataclass
class Finding:
    code: str
    message: str
    where: str = ""
    severity: str = ERROR

    @property
    def blocking(self) -> bool:
        return self.severity == ERROR

    def render(self) -> str:
        return f"{self.severity}: {self.code}: {self.message}" + (
            f" [{self.where}]" if self.where else ""
        )


def errors(findings: list[Finding]) -> list[Finding]:
    return [f for f in findings if f.blocking]


def advisories(findings: list[Finding]) -> list[Finding]:
    return [f for f in findings if not f.blocking]


def fence_advisories(source: str) -> list[Finding]:
    """Advise on non-YAML fences that look like plan blocks, which compile skips."""
    findings = []
    for language, body, start, _closed in _fenced_blocks(_plan_source(source)):
        if language in ("yaml", "yml"):
            continue
        try:  # compose builds no values, so a bad date or tag in an example cannot raise
            node = yaml.compose(body, Loader=yaml.SafeLoader)
        except (yaml.YAMLError, RecursionError):
            continue
        names = (
            {k.value for k, _ in node.value if isinstance(k, yaml.ScalarNode)}
            if isinstance(node, yaml.MappingNode)
            else set()
        )
        keys = sorted(names & set(SECTION_KEYS))
        if keys:
            findings.append(
                Finding(
                    "non-yaml-fence",
                    f"Fence is not marked yaml, so its {', '.join(keys)} are ignored; "
                    "open it with ```yaml",
                    f"line {start}",
                    ADVISORY,
                )
            )
    return findings


def _references(value) -> bool:
    """Whether a value is a reference or a list of them. An empty string cites nothing, as an
    unfilled template does; blank text would look like a source."""
    if isinstance(value, str):
        return not value or bool(value.strip())
    return isinstance(value, list) and all(isinstance(ref, str) and ref.strip() for ref in value)


def claim_status(item: dict) -> str | None:
    """The stated status of an element or flow. One with neither a status nor evidence is
    `unknown`: the diagram must not show it as a fact."""
    return item.get("status") or (None if item.get("evidence") else "unknown")


def stated_claim(item: dict, *defaults: dict) -> dict:
    """The first of a deployment item and its defaults (the environment, then the whole
    deployment) that states evidence or a status. A parent node is no default: a documented
    region does not show that a network inside it exists."""
    return next((i for i in (item, *defaults) if i.get("evidence") or i.get("status")), {})


def element_id(item: dict) -> str:
    """An element's id: its explicit `id`, or the slug of its name."""
    ident = item.get("id")
    return ident if isinstance(ident, str) and ident else slugify(item["name"])


def _entries(plan):
    yield plan.get("system"), "system", None

    def walk(items, typ, parent):
        if isinstance(items, list):
            for item in items:
                yield item, typ, parent
                if isinstance(item, dict):
                    if typ == "container":
                        yield from walk(
                            item.get("components"), "component", item.get("name")
                        )
                    if typ == "component":
                        yield from walk(item.get("code"), "code", item.get("name"))

    for section, typ in (
        ("people", "person"),
        ("triggers", "trigger"),
        ("external_systems", "software_system"),
        ("containers", "container"),
    ):
        yield from walk(
            plan.get(section),
            typ,
            plan.get("system", {}).get("name")
            if typ == "container" and isinstance(plan.get("system"), dict)
            else None,
        )


def plan_provider(plan: dict) -> str | None:
    """Explicit deployment.provider wins; otherwise infer from *_service fields. None when
    they name no cloud or several: the plan then has to say which one."""
    deployment = plan.get("deployment")
    explicit = deployment.get("provider") if isinstance(deployment, dict) else None
    if explicit in PROVIDERS:
        return explicit
    entries = [item for item, _, _ in _entries(plan) if isinstance(item, dict)]
    entries += _infrastructure_entries(deployment)
    used = [p for p in CATALOG_PROVIDERS if any(item.get(f"{p}_service") for item in entries)]
    return used[0] if len(used) == 1 else None


def _typed_provider(node: dict) -> str | None:
    """The one cloud whose boundaries a node and its children name: only Google Cloud has
    projects, only AWS has accounts. None when the types fit several clouds."""
    kinds, stack = set(), [node]
    while stack:
        item = stack.pop()
        kinds.add(item.get("type"))
        stack += item.get("children", item.get("nodes", []))
    kinds &= set().union(*FOREIGN_NODE_TYPES.values())
    fits = [p for p in PROVIDERS if kinds and not kinds & FOREIGN_NODE_TYPES[p]]
    return fits[0] if len(fits) == 1 else None


def _infrastructure_entries(deployment) -> list[dict]:
    """The infrastructure mappings whose provider the plan-wide guess decides: those under no
    environment or top-level node that names its own provider. Unchecked input is skipped."""
    found = []

    def listed(value):
        return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []

    def walk(nodes, top=False):
        for node in listed(nodes):
            if top and node.get("provider") in PROVIDERS:
                continue  # this subtree has its own provider
            found.extend(listed(node.get("infrastructure")))
            walk(node.get("children", node.get("nodes")))

    if isinstance(deployment, dict):
        walk(deployment.get("nodes"), top=True)
        for env in listed(deployment.get("environments")):
            if env.get("provider") not in PROVIDERS:
                walk(env.get("nodes"), top=True)
    return found


def _environments(deployment: dict) -> list[tuple[str, str, dict]]:
    """(id, name, section) per environment; a deployment without environments is `default`."""
    if "environments" not in deployment:
        return [("default", "Default", deployment)]
    return [
        (env.get("id") or slugify(env["name"]), env["name"], env)
        for env in deployment["environments"]
    ]


def _infrastructure(entry: dict, ident: str, env: str, parent: str, style: str = "auto") -> dict:
    item = {"id": ident, "environment": env, "parent_id": parent, "name": safe_text(entry["name"])}
    for key in ("role", "technology", "status"):
        if key in entry:
            item[key] = safe_text(entry[key]) if key == "technology" else entry[key]
    for provider in CATALOG_PROVIDERS:  # the first provider named wins, as on elements
        service = entry.get(f"{provider}_service")
        if "cloud" not in item and service and resolve_service(service, provider):
            item["cloud"] = {"provider": provider, "service": resolve_service(service, provider)}
            # The plan's gcp_icon_style applies here as on elements: no artwork, no icon.
            if provider == "gcp":
                styled = resolve_service(service, "gcp", style)
                if styled:
                    item["cloud"]["service"] = styled
                else:
                    item["cloud"]["icon"] = False
    return item


def _implied(rel: dict, source: dict, destination: dict) -> dict:
    """The deployment link that a containers view relationship implies between two ends."""
    return {
        "source_id": source["id"],
        "destination_id": destination["id"],
        **{k: rel[k] for k in ("description", "technology", "status") if rel.get(k)},
        "linked_relationship_id": rel["id"],
    }


def _merged_links(links: list[dict], deployment: dict, outside) -> list[dict]:
    """The links without an implied arrow that the plan's own links already draw. A link
    between the same two ends adds its words, and its claim when it has one, to the implied
    arrow. A route through infrastructure replaces it: shopper -> CDN -> API replaces
    shopper -> API, and orders -> internal load balancer -> stock replaces orders -> stock."""
    own = [link for link in links if "linked_relationship_id" not in link]
    said = {(link["source_id"], link["destination_id"]): link for link in own}
    ends = outside | {i["id"] for i in deployment["instances"]}
    merged, repeated = [], set()
    for link in links:
        if "linked_relationship_id" not in link:
            continue
        pair = (link["source_id"], link["destination_id"])
        if pair in said:
            repeated.add(pair)
            words = {k: v for k, v in said[pair].items() if k in ("description", "technology")}
            if said[pair]["own_claim"]:
                link = {k: v for k, v in link.items() if k != "status"}
                words = said[pair]
            merged.append({**link, **words})
        elif pair[0] not in ends or pair[1] not in reached_through(deployment, [pair[0]], own):
            merged.append(link)
    kept = [link for link in own if (link["source_id"], link["destination_id"]) not in repeated]
    return [{k: v for k, v in link.items() if k != "own_claim"} for link in kept + merged]


def _deployment(
    deployment: dict,
    names: dict,
    default_provider: str | None = None,
    relationships=(),
    style: str = "auto",
    outside=frozenset(),
    evidence_ids=lambda value: [],
) -> tuple[dict, list[tuple]]:
    """The schema 3.x deployment, and problems for plan-lint: links that name nothing, and
    the items of each environment that no source confirms.

    `relationships` are the containers view relationships; each becomes an implied link
    between instances that share a deployment group (Structurizr's replication rule).
    `outside` holds the ids of people, triggers and external systems. They sit on no node,
    so a link names them directly, and a flow from one becomes an implied link too. Calls to
    an external system get no arrow, which would hide the placement: the caller's card
    names the system.
    An instance states its placement's claim; its element keeps its own.
    """
    result = {
        key: []
        for key in ("environments", "nodes", "infrastructure_nodes", "instances", "relationships")
    }
    problems = []
    for env, env_name, section in _environments(deployment):
        fallback = section.get("provider") or deployment.get("provider") or default_provider
        node_ids, infra_ids, roots, unsourced, unseen = {}, {}, {}, [], []

        def claim(item, name="", section=section, unsourced=unsourced, unseen=unseen):
            """The status and evidence of a node, an infrastructure node or a placement."""
            stated = stated_claim(item, section, deployment)
            if not stated:
                unsourced.append(safe_text(name))
            elif stated.get("status") == "observed" and not stated.get("evidence"):
                unseen.append(safe_text(name))
            ids = evidence_ids(stated.get("evidence"))
            status = claim_status(stated)
            return {**({"status": status} if status else {}), **({"evidence_ids": ids} if ids else {})}

        def scoped(name, ident=None, env=env):
            return ident or (slugify(name) if env == "default" else f"{env}-{slugify(name)}")

        def walk(item, parent, env=env, node_ids=node_ids, infra_ids=infra_ids, fallback=fallback, claim=claim):
            ident = scoped(item["name"], item.get("id"))
            node_ids[item["name"]] = node_ids[ident] = ident
            node = {"id": ident, "environment": env, "name": safe_text(item["name"])}
            if "type" in item:
                node["type"] = item["type"]
            if "technology" in item:
                node["technology"] = safe_text(item["technology"])
            if "instances" in item:
                node["instances"] = str(item["instances"])
            if parent:
                node["parent_id"] = parent
            if item.get("type") == "cloud":
                provider = item.get("provider") or fallback or _typed_provider(item)
                if provider:
                    node["provider"] = provider
            # The cloud itself is no claim about where something runs.
            if item.get("type") != "cloud" or stated_claim(item):
                node |= claim(item, item["name"])
            result["nodes"].append(node)
            for entry in item.get("infrastructure", []):
                infra_id = scoped(entry["name"], entry.get("id"))
                infra_ids[entry["name"]] = infra_ids[infra_id] = infra_id
                result["infrastructure_nodes"].append(
                    _infrastructure(entry, infra_id, env, ident, style) | claim(entry, entry["name"])
                )
            for child in item.get("children", item.get("nodes", [])):
                walk(child, ident)

        for item in section.get("nodes", []):
            # Devices and off-cloud locations (a shopper's browser, an on-premises site)
            # sit beside the cloud roots; explicit cloud nodes are roots themselves.
            if item.get("type") in OFF_CLOUD_TYPES | {"cloud"}:
                walk(item, None)
                continue
            provider = item.get("provider") or fallback or _typed_provider(item)
            if provider not in roots:
                # A root only when something goes in it: on-premises-only gets no cloud.
                ident, name = CLOUD_ROOTS[provider]
                roots[provider] = ident if env == "default" else f"{env}-{ident}"
                node_ids[name] = node_ids[roots[provider]] = roots[provider]
                result["nodes"].append(
                    {
                        "id": roots[provider],
                        "environment": env,
                        "type": "cloud",
                        "name": name,
                        **({"provider": provider} if provider else {}),
                    }
                )
            walk(item, roots[provider])

        by_element, groups, counts = {}, [], Counter()
        for p in section.get("placements", []):
            element = p.get("element", p.get("element_id", p.get("container")))
            element_id = names.get(element, element)
            node = p.get("node", p.get("node_id"))
            counts[element_id] += 1
            instance = {
                "id": f"{env}-{element_id}-{counts[element_id]}",
                "environment": env,
                "element_id": element_id,
                "node_id": node_ids.get(node, node),
                "instance_id": counts[element_id],
            }
            placed_groups = list(p.get("groups", p.get("deployment_groups", [])))
            if placed_groups:
                instance["deployment_groups"] = placed_groups
            groups += [g for g in placed_groups if g not in groups]
            # An empty list says that no source shows it: the element's evidence does not.
            instance |= {"evidence_ids": [], **claim(p, f"{element} on {node}")}
            by_element.setdefault(element_id, []).append(instance)
            result["instances"].append(instance)

        links = []

        for rel in relationships:
            caller = rel["source_id"]
            unplaced = [{"id": caller}] if caller in outside else []
            for a in by_element.get(caller, unplaced):
                for b in by_element.get(rel["destination_id"], []):
                    if a in unplaced:
                        links.append(_implied(rel, a, b))
                        continue
                    ga, gb = set(a.get("deployment_groups", [])), set(b.get("deployment_groups", []))
                    # Ungrouped instances share the implicit default group.
                    if ga & gb or not (ga or gb):
                        links.append(_implied(rel, a, b))
        element_names = {name: ident for name, ident in names.items() if ident in by_element}
        for i, link in enumerate(section.get("links", [])):
            ends = []
            for key in ("from", "to"):
                name = link.get(key)
                if name in node_ids:
                    ends.append([node_ids[name]])
                elif name in infra_ids:
                    ends.append([infra_ids[name]])
                elif name in element_names:
                    ends.append([x["id"] for x in by_element[element_names[name]]])
                elif names.get(name) in outside:
                    ends.append([names[name]])
                else:
                    known = list(node_ids) + list(infra_ids) + list(element_names)
                    close = difflib.get_close_matches(str(name), known, n=1)
                    unplaced = name in names
                    problems.append(
                        (
                            "deployment-link",
                            f"Link {key} {name!r} "
                            + (
                                f"has no instance in {env_name}; place it first"
                                if unplaced
                                else "is not a node, infrastructure node or placed element"
                                + (f" (did you mean {close[0]!r}?)" if close else "")
                            ),
                            f"{env_name} links[{i}]",
                        )
                    )
            if len(ends) < 2:
                continue
            extra = {k: safe_text(link[k]) for k in ("description", "technology") if k in link}
            # A link without a claim makes none: its two ends carry theirs.
            if stated_claim(link, section, deployment):
                extra |= claim(link, f"{link['from']} -> {link['to']}")
            extra["own_claim"] = bool(stated_claim(link))
            links += [
                {"source_id": s, "destination_id": d, **extra} for s in ends[0] for d in ends[1]
            ]
        for code, text, items in (
            ("unevidenced-placement",
             "No source shows {} deployment item(s), so the diagram marks them 'Not confirmed': ", unsourced),
            ("unevidenced-observation",
             "{} deployment item(s) are marked observed but cite no evidence: ", unseen),
        ):
            if items := list(dict.fromkeys(items)):
                more = f"; and {len(items) - 6} more" if len(items) > 6 else ""
                problems.append(
                    (code, text.format(len(items)) + "; ".join(items[:6]) + more, env_name, ADVISORY)
                )
        links = _merged_links(links, result, outside)
        links.sort(key=lambda r: (r["source_id"], r["destination_id"]))
        result["relationships"] += [
            {"id": f"{env}-d{n}", "environment": env, **rel} for n, rel in enumerate(links, 1)
        ]
        result["environments"].append(
            {"id": env, "name": safe_text(env_name), "deployment_groups": groups}
        )
    return result, problems


def _deployment_shape(deployment) -> list[tuple[str, str, str]]:
    """Errors that stop the deployment from being built: shape, keys, names, providers."""
    found = []

    def mapping(item, kind, where):
        if not isinstance(item, dict):
            found.append(("deployment-shape", f"Each {kind} must be a mapping", where))
            return False
        extra = set(item) - DEPLOYMENT_KEYS[kind]
        if extra:
            found.append(
                ("unknown-field", f"Unknown {kind} field: " + ", ".join(sorted(map(str, extra))), where)
            )
        if "provider" in item and item["provider"] not in PROVIDERS:
            found.append(
                (
                    "unknown-provider",
                    "provider must be " + ", ".join(PROVIDERS[:-1]) + " or " + PROVIDERS[-1],
                    where,
                )
            )
        if "status" in item and item["status"] not in CLAIM_STATUSES:
            found.append(("claim-status", "status must be " + ", ".join(CLAIM_STATUSES), where))
        if "evidence" in item and not _references(item["evidence"]):
            found.append(("evidence-type", "Evidence must be a reference or a list of them", where))
        return True

    def mappings(items, kind, where):
        if items is None:
            return []
        if not isinstance(items, list):
            found.append(("deployment-shape", f"{where} must be a list", where))
            return []
        return [item for i, item in enumerate(items) if mapping(item, kind, f"{where}[{i}]")]

    def named(item):
        return isinstance(item.get("name"), str) and item["name"].strip()

    def pinned(item, where):
        # A given id must be one: an empty or non-string id would quietly become the name's slug.
        if "id" in item and not (isinstance(item["id"], str) and ID_PATTERN.fullmatch(item["id"])):
            found.append(
                ("deployment-id", "id must be lower-case letters, digits and single hyphens", where)
            )

    def nodes(items, where):
        for node in mappings(items, "node", where):
            label = str(node.get("name") or node.get("id", ""))
            if not named(node):
                found.append(("deployment-node-name", "Every deployment node needs a name", label))
            pinned(node, label)
            for entry in mappings(node.get("infrastructure"), "infrastructure", f"{label} infrastructure"):
                if not named(entry):
                    found.append(("deployment-node-name", "Every infrastructure node needs a name", label))
                pinned(entry, str(entry.get("name", label)))
                for provider in CATALOG_PROVIDERS:
                    service = entry.get(f"{provider}_service")
                    key = f"{provider}_service"
                    if key in entry and not (isinstance(service, str) and resolve_service(service, provider)):
                        found.append(
                            (
                                f"unknown-{provider}-service",
                                f"No matching official {provider_label(provider)} service",
                                str(entry.get("name", label)),
                            )
                        )
            nodes(node.get("children", node.get("nodes")), f"{label} children")

    if not mapping(deployment, "deployment", "deployment"):
        return found
    sections = [("deployment", deployment)]
    if "environments" in deployment:
        mixed = [key for key in ("nodes", "placements", "links") if key in deployment]
        if mixed:
            found.append(
                (
                    "deployment-shape",
                    "Use environments or top-level " + ", ".join(mixed) + ", not both",
                    "deployment",
                )
            )
        sections = []
        for env in mappings(deployment["environments"], "environment", "deployment.environments"):
            if not named(env):
                found.append(("deployment-node-name", "Every environment needs a name", str(env.get("id", ""))))
            else:
                sections.append((env["name"], env))
    for where, section in sections:
        nodes(section.get("nodes"), f"{where} nodes")
        for i, placement in enumerate(mappings(section.get("placements"), "placement", f"{where} placements")):
            for key in ("groups", "deployment_groups"):
                value = placement.get(key, [])
                # `groups: az-a` would otherwise become the groups a, z, -, a.
                if not (isinstance(value, list) and all(isinstance(g, str) and g.strip() for g in value)):
                    found.append(
                        ("deployment-shape", f"{key} must be a list of names", f"{where} placements[{i}]")
                    )
        for i, link in enumerate(mappings(section.get("links"), "link", f"{where} links")):
            if not all(isinstance(link.get(key), str) for key in ("from", "to")):
                found.append(("deployment-link", "Links need from and to names", f"{where} links[{i}]"))
    return found


def _root_providers(nodes: list[dict]) -> dict[str, str]:
    """Node id to the provider of its cloud root; nodes under no cloud are left out."""
    by_id = {n["id"]: n for n in nodes}
    result = {}
    for ident in by_id:
        node, seen = by_id[ident], {ident}
        while node.get("parent_id") in by_id and node["parent_id"] not in seen:
            seen.add(node["parent_id"])
            node = by_id[node["parent_id"]]
        if node.get("type") == "cloud" and node.get("provider"):
            result[ident] = node["provider"]
    return result


def lint_plan(plan: dict, gcp_icon_style: str | None = None) -> list[Finding]:
    findings = []

    def add(code, message, where="", severity=ERROR):
        findings.append(Finding(code, redact(message), redact(where), severity))

    if not isinstance(plan, dict):
        return [Finding("plan-object", "Plan must be a mapping")]
    if set(plan) - set(SECTION_KEYS) - META_KEYS:
        unknown = ", ".join(sorted(map(str, set(plan) - set(SECTION_KEYS) - META_KEYS)))
        add("unknown-section", "Unknown plan section: " + unknown, unknown)
    try:
        style = normalize_gcp_icon_style(gcp_icon_style or plan.get("gcp_icon_style"))
    except (ValueError, AttributeError):
        add("gcp-icon-style", "gcp_icon_style must be auto, modern or legacy")
        style = "auto"
    if plan.get("schema_version", PLAN_SCHEMA_VERSION) != PLAN_SCHEMA_VERSION:
        add("schema-version", "Unsupported plan schema")
    system = plan.get("system")
    if not isinstance(system, dict):
        return findings + [Finding("system-required", "System must be a mapping")]
    for key in ("name", "description", "classification", "scope"):
        if not isinstance(system.get(key), str) or not system[key].strip():
            add("system-field", f"System {key} is required", "system")
    for section in (
        "people",
        "external_systems",
        "containers",
        "flows",
        "assumptions",
        "gaps",
        "evidence",
    ):
        if section in plan and not isinstance(plan[section], list):
            add("section-list", f"{section} must be a list", section)
    if isinstance(plan.get("evidence"), list) and not all(
        isinstance(ref, str) and ref.strip()
        or isinstance(ref, dict)
        and isinstance(ref.get("reference"), str)
        and ref["reference"].strip()
        for ref in plan["evidence"]
    ):
        add(
            "evidence-type",
            "Evidence entries must be references or mappings with a reference",
            "evidence",
        )
    for section in ("containers", "flows"):
        if section not in plan:
            add("section-required", f"{section} is required", section)
    names, ids, groups, decomposed = {}, set(), {}, set()
    starters = set()
    firsts, slugs, owners = {}, set(), {}
    entries = list(_entries(plan))
    for item, typ, parent in entries:
        if not isinstance(item, dict):
            add("element-object", "Element must be a mapping", typ)
            continue
        allowed = {"id", "name", "description", "technology", "group", "icon", "evidence", "tags", "status"}
        allowed |= {"classification", "scope"} if typ == "system" else set()
        services = {f"{provider}_service" for provider in CATALOG_PROVIDERS}
        allowed |= {"components", *services} if typ == "container" else set()
        allowed |= {"code", *services} if typ == "component" else set()
        allowed |= {"kind", "members"} if typ == "code" else set()
        allowed |= {"kind"} if typ in {"trigger", "software_system"} else set()
        if set(item) - allowed:
            add(
                "unknown-field",
                "Unknown element field: " + ", ".join(sorted(set(item) - allowed)),
                str(item.get("name", typ)),
            )
        name = item.get("name")
        if not isinstance(name, str) or not name.strip():
            add("element-name", "Element name is required", typ)
            continue
        if "id" in item and (
            not isinstance(item["id"], str) or not ID_PATTERN.fullmatch(item["id"])
        ):
            add("element-id", "id must be lower-case letters, digits and single hyphens", name)
        slug_of_name = slugify(name)
        ident = element_id(item) if isinstance(item.get("id"), str) else slug_of_name
        message = f"Names must slugify to unique IDs ({slug_of_name!r} is already used)"
        if ident in owners and slug_of_name not in slugs:
            add(
                "duplicate-id",
                f"Ids must be unique ({ident!r} is already used by {owners[ident]!r})",
                name,
            )
        owners.setdefault(ident, name)
        if slug_of_name in slugs:
            first = firsts[slug_of_name]
            kind = item.get("kind", "class")
            if typ == "code" and first == (typ, parent, kind, name):
                message += (
                    "; these look like overloads of one declaration saved before analyze merged them."
                    " Merge them into one code element: combine their members, list every evidence"
                    " reference, or re-run plan-draft"
                )
            add("duplicate-name", message, name)
        else:
            firsts[slug_of_name] = (typ, parent, item.get("kind", "class"), name)
        slugs.add(slug_of_name)
        ids.add(ident)
        names[name] = ident
        # Component-level flows to components with code are normal (code views are a
        # selection); only a container-level flow on a decomposed container is flagged.
        if typ == "container" and isinstance(item.get("components"), list) and item["components"]:
            decomposed.add(ident)
        if typ != "code" and (
            not isinstance(item.get("description"), str)
            or not item["description"].strip()
        ):
            add("element-description", "Description required", name)
        if typ != "system" and not item.get("evidence"):
            add(
                "unevidenced-element",
                "Cite evidence or record an assumption",
                name,
                ADVISORY,
            )
        if "evidence" in item and not isinstance(item["evidence"], (str, list)):
            add("evidence-type", "Evidence must be a reference or list", name)
        elif "evidence" in item and not _references(item["evidence"]):
            add("evidence-type", "Evidence references must be non-empty strings", name)
        for text_key in ("technology", "group"):
            if text_key in item and not isinstance(item[text_key], str):
                add("element-field", f"{text_key} must be a string", name)
        if "icon" in item and item["icon"] not in GLYPH_NAMES:
            add("unknown-icon", "icon must be one of " + ", ".join(GLYPH_NAMES), name)
        if "tags" in item and not (
            isinstance(item["tags"], list)
            and all(isinstance(tag, str) and tag.strip() for tag in item["tags"])
        ):
            add("element-tags", "Tags must be a list of non-empty strings", name)
        if "status" in item and item["status"] not in CLAIM_STATUSES:
            add("claim-status", "status must be " + ", ".join(CLAIM_STATUSES), name)
        for provider in ("aws", "azure"):
            service = item.get(f"{provider}_service")
            if f"{provider}_service" in item and not (
                isinstance(service, str) and resolve_service(service, provider)
            ):
                add(
                    f"unknown-{provider}-service",
                    f"No matching official {provider_label(provider)} service",
                    name,
                )
        if "gcp_service" in item:
            if not isinstance(item["gcp_service"], str) or not resolve_service(
                item["gcp_service"], "gcp"
            ):
                add("unknown-gcp-service", "No matching official GCP service", name)
            elif not resolve_service(item["gcp_service"], "gcp", style):
                add(
                    "gcp-icon-unavailable",
                    f"No {style} icon for this service; it renders without an icon "
                    "(the service is kept)",
                    name,
                    ADVISORY,
                )
        for nested in ("components", "code"):
            if nested in item and not isinstance(item[nested], list):
                add("nested-list", f"{nested} must be a list", name)
        if typ == "trigger":
            starters.add(ident)
            if item.get("kind") not in TRIGGER_KINDS:
                add("trigger-kind", "kind must be " + ", ".join(TRIGGER_KINDS), name)
        if typ == "software_system" and "kind" in item and item["kind"] not in tuple(EXTERNAL_KINDS):
            add("external-kind", "kind must be " + ", ".join(EXTERNAL_KINDS), name)
        if typ == "code":
            if item.get("kind", "class") not in (
                "class",
                "interface",
                "module",
                "function",
            ):
                add("code-kind", "Unsupported code kind", name)
            if (
                not isinstance(item.get("members"), list)
                or not item["members"]
                or not all(isinstance(m, str) and m.strip() for m in item["members"])
            ):
                add("code-members", "At least one UML member required", name)
        for key in ("description", "technology", "scope", "evidence"):
            values = item.get(key)
            for value in [values] if isinstance(values, str) else values if isinstance(values, list) else []:
                if isinstance(value, str) and PLACEHOLDER.match(value.strip()):
                    add(
                        "placeholder",
                        f"{key} still holds template placeholder text",
                        name,
                        ADVISORY,
                    )
        if item.get("group"):
            groups.setdefault((parent, str(item["group"])), []).append(name)
    for group, members in groups.items():
        if len(members) == 1:
            add(
                "single-member-group",
                "A single-member group has no frame",
                str(group[1]),
                ADVISORY,
            )
    # A reference names an element or gives its id; one string must not mean both.
    for name, ident in names.items():
        if name in owners and owners[name] != name and ident != name:
            add(
                "ambiguous-reference",
                f"{name!r} is this element's name and the id of {owners[name]!r}",
                name,
            )
    refs = {**{ident: ident for ident in ids}, **names}
    flows = plan.get("flows", [])
    for i, flow in enumerate(flows if isinstance(flows, list) else []):
        if not isinstance(flow, dict):
            add("flow-object", "Flow must be a mapping", str(i))
            continue
        extra = set(flow) - {"from", "to", "description", "technology", "order", "evidence", "status"}
        if extra:
            add("unknown-field", "Unknown flow field: " + ", ".join(sorted(map(str, extra))), str(i))
        if "status" in flow and flow["status"] not in CLAIM_STATUSES:
            add("claim-status", "status must be " + ", ".join(CLAIM_STATUSES), str(i))
        for key in ("from", "to"):
            if not isinstance(flow.get(key), str) or flow[key] not in refs:
                close = (
                    difflib.get_close_matches(flow[key], list(names), n=1)
                    if isinstance(flow.get(key), str)
                    else []
                )
                add(
                    "unknown-endpoint",
                    f"Unknown flow {key}: {flow.get(key)!r}"
                    + (f" (did you mean {close[0]!r}?)" if close else ""),
                    str(i),
                )
        ends = [refs.get(flow.get(key)) if isinstance(flow.get(key), str) else None
                for key in ("from", "to")]
        if flow.get("from") == flow.get("to") or ends[0] and ends[0] == ends[1]:
            add("self-flow", "Flow endpoints must differ", str(i))
        if ends[1] in starters:
            add(
                "trigger-flow",
                f"{flow['to']!r} is a trigger, which only starts flows; if something calls it, "
                "make it a container or an external system",
                str(i),
            )
        for key in ("from", "to"):
            # The scope's own view shows its parts, not the scope, so the arrow is dropped there.
            if isinstance(flow.get(key), str) and refs.get(flow[key]) in decomposed:
                add(
                    "hidden-flow",
                    f"Flow {key} {flow[key]!r} names a container that has components, so "
                    "this flow is missing from its component view; name the component instead",
                    str(i),
                    ADVISORY,
                )
        if (
            not isinstance(flow.get("description"), str)
            or not flow["description"].strip()
        ):
            add("flow-description", "Flow description required", str(i))
        if "order" in flow and (
            not isinstance(flow["order"], int) or flow["order"] < 1
        ):
            add("flow-order", "Order must be a positive integer", str(i))
        if not flow.get("evidence"):
            add("unevidenced-flow", "Flow has no evidence", str(i), ADVISORY)
        if "technology" in flow and not isinstance(flow["technology"], str):
            add("flow-technology", "Technology must be a string", str(i))
        if "evidence" in flow and not _references(flow["evidence"]):
            add("evidence-type", "Flow evidence must contain string references", str(i))
    for section in ("assumptions", "gaps"):
        if isinstance(plan.get(section), list) and not all(
            isinstance(x, str) for x in plan[section]
        ):
            add("text-list", f"{section} must contain strings", section)
    layout = plan.get("layout", {})
    valid_views = (
        {"system-context", "containers"}
        | {
            f"component-{element_id(e)}"
            for e, t, _ in entries
            if isinstance(e, dict)
            and t == "container"
            and e.get("components")
            and isinstance(e.get("name"), str)
        }
        | {
            f"code-{element_id(e)}"
            for e, t, _ in entries
            if isinstance(e, dict)
            and t == "component"
            and e.get("code")
            and isinstance(e.get("name"), str)
        }
    )
    if (
        not isinstance(layout, dict)
        or set(layout) - {"direction", "views"}
        or layout.get("direction", "auto") not in ("auto", "down", "right")
        or not isinstance(layout.get("views", {}), dict)
    ):
        add(
            "layout",
            "Invalid layout mapping: use direction (auto, down or right) and views",
            "layout",
        )
    else:
        for v, direction in layout.get("views", {}).items():
            if v not in valid_views:
                add("unknown-view", "Layout names an absent view", v)
            if direction not in ("auto", "down", "right"):
                add("layout-direction", "Unknown layout direction", v)
    shape = _deployment_shape(plan["deployment"]) if "deployment" in plan else []
    for code, message, where in shape:
        add(code, message, where)
    if "deployment" in plan and not shape:
        try:
            deployment, problems = _deployment(
                plan["deployment"], refs, plan_provider(plan), style=style,
                outside={names[e["name"]] for e, t, _ in entries
                         if t in OUTSIDE_TYPES and isinstance(e, dict) and e.get("name") in names},
            )
            dummy = {
                "schema_version": SCHEMA_VERSION,
                "system": system,
                "elements": [
                    {
                        "id": names[e["name"]],
                        "type": "software_system" if t == "system" else t,
                        "name": e["name"],
                        "description": "lint",
                        **({"external": True} if t == "software_system" else {}),
                    }
                    for e, t, _ in entries
                    if isinstance(e, dict) and e.get("name") in names
                ],
                "relationships": [],
                "views": [],
                "evidence": [],
                "deployment": deployment,
            }
            for finding in validate_model(dummy):
                # Shape errors inside the deployment are the plan's; the rest is the dummy's.
                if finding["code"].startswith("deployment") or (
                    finding["code"] == "model-schema" and finding["path"].startswith("deployment")
                ):
                    add(finding["code"], finding["message"], finding["path"])
            for problem in problems:
                add(*problem)
            for node in deployment["nodes"]:
                if node["type"] == "cloud" and not node.get("provider"):
                    add(
                        "provider-not-stated",
                        "The plan does not say which cloud this is; set provider to "
                        + ", ".join(PROVIDERS[:-1]) + " or " + PROVIDERS[-1],
                        node["name"],
                        ADVISORY,
                    )
            for infra in deployment["infrastructure_nodes"]:
                if infra.get("cloud", {}).get("icon") is False:
                    add(
                        "gcp-icon-unavailable",
                        f"No {style} icon for this service; it renders without an icon "
                        "(the service is kept)",
                        infra["name"],
                        ADVISORY,
                    )
            # An element drawn with one cloud's icon, placed in another cloud.
            service_provider = {
                names[e["name"]]: next(p for p in CATALOG_PROVIDERS if e.get(f"{p}_service"))
                for e, _, _ in entries
                if isinstance(e, dict)
                and e.get("name") in names
                and any(e.get(f"{p}_service") for p in CATALOG_PROVIDERS)
            }
            hosts = _root_providers(deployment["nodes"])
            flagged = set()
            for instance in deployment["instances"]:
                want = service_provider.get(instance["element_id"])
                got = hosts.get(instance["node_id"])
                if want and got and want != got and instance["element_id"] not in flagged:
                    flagged.add(instance["element_id"])
                    add(
                        "provider-service",
                        f"Uses {'an' if want in ('aws', 'azure') else 'a'} {provider_label(want)} service "
                        f"but is placed in {provider_label(got)}; "
                        "its icon would be drawn in the wrong cloud",
                        instance["element_id"],
                        ADVISORY,
                    )
        except (KeyError, TypeError, AttributeError, RecursionError):
            add("deployment-shape", "Invalid deployment mapping")
    if contains_secret(json.dumps(plan, default=str)):
        add(
            "credential",
            "Remove credential-like values",
            _credential_path(plan) or "plan",
        )
    return findings


def _credential_path(value, path="") -> str:
    """Dotted path (e.g. containers.0.description) of the first credential-like value."""
    items = (
        value.items() if isinstance(value, dict)
        else enumerate(value) if isinstance(value, list)
        else ()
    )
    for key, child in items:
        where = f"{path}.{key}" if path else str(key)
        if isinstance(child, (dict, list)):
            found = _credential_path(child, where)
            if found:
                return found
        elif contains_secret(json.dumps({str(key): child}, default=str)):
            return where
    return ""


def measure(
    model: dict, flows: list[dict], merges: list[str], selected: dict | None = None
) -> Fidelity:
    """Compare the plan's declarations with what the views of `selected` draw.

    `dropped` always describes the whole compiled model, so `lossless` is about
    compiling, not about a --level choice; `unviewed` reports what the choice hid.
    """
    shown = selected or model
    parents = {e["id"]: e.get("parent_id") for e in model["elements"]}
    types = {e["id"]: e["type"] for e in model["elements"]}
    flow_ids = {r["id"]: r["flow_ids"] for r in shown["relationships"]}
    arrows = {r for v in shown["views"] for r in v["relationship_ids"]}
    viewed, drawn, per_view = set(), set(), {}
    for view in shown["views"]:
        boundary = view.get("boundary_id")
        boxes = set(view["element_ids"]) - {boundary}
        here = {f for r in view["relationship_ids"] for f in flow_ids.get(r, [])}
        viewed.update(view["element_ids"])
        drawn |= here
        # Component and code views draw neighbours only to anchor arrows; a flow
        # is hidden there only when it touches the view's own children.
        scope = (
            {b for b in boxes if parents.get(b) == boundary}
            if view["type"] in {"component", "code"}
            else boxes
        )

        def inside(ident):
            seen = set()
            while ident and ident not in scope and ident not in seen:
                seen.add(ident)
                ident = parents.get(ident)
            return ident in scope

        per_view[view["id"]] = {
            "elements": len(boxes),
            "arrows": len(view["relationship_ids"]),
            "hidden_flows": sum(
                1
                for f in flows
                if f["id"] not in here
                and (inside(f["source_id"]) or inside(f["destination_id"]))
            ),
        }

    def by_type(ids):
        counts = {}
        for ident in ids:
            counts[types[ident]] = counts.get(types[ident], 0) + 1
        return dict(sorted(counts.items()))

    used = {f for r in model["relationships"] for f in r["flow_ids"]}
    return Fidelity(
        declared={
            "elements": len(types),
            "element_types": by_type(types),
            "flows": len(flows),
            "views": len(model["views"]),
        },
        compiled={
            "elements": len(viewed & types.keys()),
            "element_types": by_type(viewed & types.keys()),
            "flows": len(drawn),
            "arrows": len(arrows),
            "views": len(shown["views"]),
        },
        merged=[m for m in merges if m.split(":", 1)[0] in arrows],
        dropped=[
            f"{f['id']}: collapses within every view" for f in flows if f["id"] not in used
        ],
        unviewed=[e["id"] for e in model["elements"] if e["id"] not in viewed],
        views=[v["id"] for v in shown["views"]],
        per_view=per_view,
        source=(model, flows),
    )


@dataclass
class Fidelity:
    declared: dict = field(default_factory=dict)
    compiled: dict = field(default_factory=dict)
    merged: list[str] = field(default_factory=list)
    dropped: list[str] = field(default_factory=list)
    unviewed: list[str] = field(default_factory=list)
    views: list[str] = field(default_factory=list)
    per_view: dict = field(default_factory=dict)
    # The compiled model and source flows, kept so a --level selection can be measured.
    source: tuple | None = field(default=None, repr=False, compare=False)

    @property
    def lossless(self) -> bool:
        return not self.dropped

    def select(self, selected: dict) -> Fidelity:
        """Measure what a projected model (from --level) still draws."""
        model, flows = self.source
        return measure(model, flows, self.merged, selected)

    def as_dict(self) -> dict:
        data = {k: v for k, v in asdict(self).items() if k != "source"}
        return {**data, "lossless": self.lossless}

    @property
    def is_lossless(self) -> bool:
        return self.lossless

    def payload(self) -> dict:
        return self.as_dict()

    def render(self) -> list[str]:
        return [
            "Plan fidelity",
            json.dumps(self.as_dict(), indent=2, ensure_ascii=False),
        ]


def compile_plan(
    plan: dict, gcp_icon_style: str | None = None
) -> tuple[dict, Fidelity]:
    blocking = errors(lint_plan(plan, gcp_icon_style))
    style = normalize_gcp_icon_style(gcp_icon_style or plan.get("gcp_icon_style"))
    if blocking:
        raise PlanError("\n".join(f.render() for f in blocking[:10]))
    elements, evidence, flows = [], [], []
    refs = {}

    def evidence_ids(value):
        ids = []
        for reference in [value] if isinstance(value, str) else value or []:
            reference = safe_text(reference)
            if reference not in refs:
                ident = f"evidence-{len(refs) + 1}"
                refs[reference] = ident
                evidence.append({"id": ident, "reference": reference, "kind": "plan"})
            ids.append(refs[reference])
        return ids

    # Names (and the ids themselves) to ids; lint has made both unique and unambiguous.
    ids = {item["name"]: element_id(item) for item, _, _ in _entries(plan)}
    ids |= {ident: ident for ident in list(ids.values())}
    for item, typ, parent in _entries(plan):
        element = {
            k: safe_text(item[k])
            for k in ("name", "description", "technology", "group", "kind", "icon")
            if k in item
        }
        element.update(id=ids[item["name"]], type="software_system" if typ == "system" else typ)
        if typ == "code" and not element.get("description"):
            element["description"] = f"{item.get('kind', 'class')} {item['name']}"
        if parent:
            element["parent_id"] = ids[parent]
        if typ == "software_system":
            element["external"] = True
        if typ == "trigger":
            element["kind"] = item["kind"]
        if typ == "code":
            element["kind"] = item.get("kind", "class")
            element["members"] = [safe_text(m) for m in item["members"]]
        if item.get("tags"):
            element["tags"] = [safe_text(tag) for tag in item["tags"]]
        # Nobody cites evidence for the system itself, so only a stated status counts.
        if status := item.get("status") if typ == "system" else claim_status(item):
            element["status"] = status
        if item.get("aws_service"):
            element["cloud"] = {
                "provider": "aws",
                "service": resolve_service(item["aws_service"]),
            }
        elif item.get("gcp_service"):
            # Icon style is presentation only: a style without artwork keeps the service.
            service = resolve_service(item["gcp_service"], "gcp", style)
            element["cloud"] = {
                "provider": "gcp",
                "service": service or resolve_service(item["gcp_service"], "gcp"),
            }
            if not service:
                element["cloud"]["icon"] = False
        elif item.get("azure_service"):
            element["cloud"] = {
                "provider": "azure",
                "service": resolve_service(item["azure_service"], "azure"),
            }
        element["evidence_ids"] = evidence_ids(item.get("evidence"))
        elements.append(element)
    for i, flow in enumerate(plan["flows"]):
        flows.append(
            {
                "id": f"flow-{i + 1}",
                "source_id": ids.get(flow["from"], flow["from"]),
                "destination_id": ids.get(flow["to"], flow["to"]),
                # `order` numbers the step on the arrow, as in a C4 dynamic diagram.
                "description": safe_text(
                    f"{flow['order']}. {flow['description']}"
                    if "order" in flow
                    else flow["description"]
                ),
                "technology": safe_text(flow.get("technology", "")),
                "evidence_ids": evidence_ids(flow.get("evidence")),
                **({"status": claim_status(flow)} if claim_status(flow) else {}),
            }
        )
    for reference in plan.get("evidence", []) or []:
        evidence_ids(
            reference.get("reference", str(reference))
            if isinstance(reference, dict)
            else reference
        )
    views, relationships, merges = derive_views(elements, flows, plan.get("layout"))
    waiting = set(unstarted(elements, views, relationships))
    for element in elements:
        if element["id"] in waiting:
            element["unstarted"] = True
    model = {
        "schema_version": SCHEMA_VERSION,
        "system": {
            k: safe_text(plan["system"][k])
            for k in ("name", "description", "classification", "scope")
        },
        "elements": elements,
        "relationships": relationships,
        "views": views,
        "evidence": evidence,
        "assumptions": list(plan.get("assumptions", [])),
        "gaps": list(plan.get("gaps", []))
        + [NO_CALLER_GAP + e["name"] for e in elements if e["id"] in waiting and e["type"] == "container"],
    }
    if plan.get("deployment"):
        # Implied instance links follow the containers view's relationships.
        shown = {r for v in views if v["type"] == "container" for r in v["relationship_ids"]}
        model["deployment"], _ = _deployment(
            plan["deployment"],
            {**{e["id"]: e["id"] for e in elements}, **{e["name"]: e["id"] for e in elements}},
            plan_provider(plan),
            [r for r in relationships if r["id"] in shown],
            style,
            {e["id"] for e in elements if e["type"] in OUTSIDE_TYPES and e["id"] != elements[0]["id"]},
            evidence_ids,
        )
    return model, measure(model, flows, merges)


def slug(value: str) -> str:
    return slugify(value)


def render_plan(plan: dict) -> str:
    return (
        "# Architecture plan\n\nDrafted by bounded static analysis. Review candidate boundaries and gaps before publishing.\n\n```yaml\n"
        + yaml.safe_dump(plan, allow_unicode=True, sort_keys=False)
        + "```\n"
    )
