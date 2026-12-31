"""Plan readiness review: which C4 levels can render, and what would make the plan sounder.

Read-only and deterministic. It reuses lint, compile and model validation and never edits
or completes a plan; each finding carries a question for the person who knows the system.
"""

from __future__ import annotations
from .aws import BROWSER_APP_HOSTS, OUTSIDE_NETWORKS
from .model import CLAIM_STATUSES, OUTSIDE_TYPES, project_model, reached_through, slugify, validate_model
from .overview_layout import MOST_CAPABILITIES
from .plan import ADVISORY, _entries, claim_status, compile_plan, errors, lint_plan

LEVELS = ("system", "container", "component", "code")
PROFILES = dict(zip(LEVELS, ("context", "container", "component", "code")))
VIEW_LEVELS = {profile: level for level, profile in PROFILES.items()}
ELEMENT_LEVELS = {
    "system": "system",
    "person": "system",
    "trigger": "system",
    "software_system": "system",
    "container": "container",
    "component": "component",
    "code": "code",
}
ARROW_WORDS, NAME_WORDS = 6, 4  # what a reader takes in at a glance
CROWDED_VIEW = 35  # boxes; matches the layout readability advisory


def deployment_placement_problem(deployment) -> str | None:
    """Why a deployment section cannot be drawn, shared by plan-review and publication."""
    if isinstance(deployment, dict) and not deployment.get("instances"):
        return "deployment has no instances"
    return None


def empty_environments(deployment: dict) -> list[dict]:
    """Environments no instance runs in, in model order; their views are not drawn."""
    placed = {i["environment"] for i in deployment.get("instances", [])}
    return [e for e in deployment.get("environments", []) if e["id"] not in placed]


NETWORK_TYPES = {"vpc", "vnet", "subnet", "availability-zone", "zone"}
# Infrastructure that takes requests for a workload; a WAF, NAT or DNS zone does not.
ENTRY_ROLES = {"load-balancer", "api-gateway", "ingress", "cdn"}
NOT_ON_THE_PATH = {"dns", "nat"}  # a name and the way out: no request arrives through them


def _network_of(deployment: dict, ident: str | None) -> str | None:
    """The name of the innermost network boundary around a deployment node, itself included."""
    nodes = {n["id"]: n for n in deployment["nodes"]}
    while ident in nodes:
        if nodes[ident]["type"] in NETWORK_TYPES:
            return nodes[ident]["name"]
        ident = nodes[ident].get("parent_id")
    return None


def _misplaced(model: dict) -> list[tuple[str, str]]:
    """(name, network) of services that never run inside a customer's network, drawn in one."""
    deployment, elements = model["deployment"], {e["id"]: e for e in model["elements"]}
    held = [(elements[i["element_id"]], i["node_id"]) for i in deployment["instances"]]
    held += [(i, i["parent_id"]) for i in deployment["infrastructure_nodes"]]
    return list(
        dict.fromkeys(
            (item["name"], network)
            for item, node in held
            if (item.get("cloud") or {}).get("service") in OUTSIDE_NETWORKS or item.get("role") == "cdn"
            if (network := _network_of(deployment, node))
        )
    )


def _no_entry(model: dict) -> list[tuple[str, str, str]]:
    """(caller, element, network) names where a person, an outside system or an app in a
    browser calls a workload inside a network and the deployment names nothing that lets the
    call in."""
    deployment, elements = model["deployment"], {e["id"]: e for e in model["elements"]}
    runs = {i["id"]: i for i in deployment["instances"]}
    links = deployment["relationships"]
    infra = {i["id"] for i in deployment["infrastructure_nodes"] if i["role"] not in NOT_ON_THE_PATH}
    behind = {r["destination_id"] for r in links if r["source_id"] in infra}  # caller-ingress asks
    devices = {n["id"] for n in deployment["nodes"] if n["type"] == "device"}
    on_devices = reached_through(deployment, devices, links=())  # a browser on a laptop
    callers = {i: e["name"] for i, e in elements.items() if e["type"] in {"person", "software_system"}}
    for ident, run in runs.items():
        element = elements[run["element_id"]]
        if (element.get("cloud") or {}).get("service") in BROWSER_APP_HOSTS or ident in on_devices:
            callers[ident] = element["name"]
    return list(
        dict.fromkeys(
            (callers[r["source_id"]], elements[runs[r["destination_id"]]["element_id"]]["name"], network)
            for r in links
            if r["destination_id"] in runs and r["destination_id"] not in behind
            if r["source_id"] in callers
            if (network := _network_of(deployment, runs[r["destination_id"]]["node_id"]))
        )
    )


def _direct_callers(model: dict) -> list[tuple[str, str, str]]:
    """(caller, element, entry) names where a deployment draws a caller straight to an
    element that infrastructure also forwards to. The caller is outside the system, or
    another part of it when nobody outside uses that entry."""
    deployment = model.get("deployment") or {}
    names = {e["id"]: e["name"] for e in model["elements"]}
    outside = {e["id"] for e in model["elements"] if e["type"] in OUTSIDE_TYPES}
    entries = {
        i["id"]: i["name"]
        for i in deployment.get("infrastructure_nodes", [])
        if i["role"] not in NOT_ON_THE_PATH
    }
    doors = {i["id"] for i in deployment.get("infrastructure_nodes", []) if i["role"] in ENTRY_ROLES}
    runs = {i["id"]: i["element_id"] for i in deployment.get("instances", [])}
    links = deployment.get("relationships", [])
    public = reached_through(deployment, outside) if deployment else set()
    behind, inner = {}, {}
    for link in links:
        if link["source_id"] in entries and link["destination_id"] in runs:
            behind.setdefault(link["destination_id"], entries[link["source_id"]])
            if link["source_id"] in doors - public:
                inner.setdefault(link["destination_id"], entries[link["source_id"]])
    return list(
        dict.fromkeys(
            (names[runs.get(r["source_id"], r["source_id"])], names[runs[r["destination_id"]]], entry)
            for r in links
            if r.get("linked_relationship_id")
            if r["source_id"] in outside or r["source_id"] in runs
            if (entry := (behind if r["source_id"] in outside else inner).get(r["destination_id"]))
        )
    )


def _percent(part: int, whole: int) -> int | None:
    return round(100 * part / whole) if whole else None


def _finding(code, message, where="", level="plan", question="", severity=ADVISORY):
    return {
        "code": code,
        "message": message,
        "where": where,
        "severity": severity,
        "level": level,
        "question": question,
    }


def _lint_question(code: str, where: str, flows: list, message: str = "") -> str:
    if code == "placeholder":  # message: "<field> still holds template placeholder text"
        return f"What is the real {message.split(' ', 1)[0]} of {where!r}?"
    if code == "provider-not-stated":
        return "Which cloud runs this: AWS, Google Cloud, Azure, or none of them?"
    if code == "unevidenced-element":
        return f"What document, file or decision shows {where!r}, or is it only proposed?"
    if code == "unevidenced-placement":
        return (
            f"What shows where things run in {where}: Terraform or other infrastructure files, a "
            "console or CLI listing, a runbook, or the person who runs it? API and design "
            "documents do not."
        )
    if code == "unevidenced-observation":
        return f"Where can this be seen in {where}, or should it be inferred or proposed?"
    if code == "unevidenced-flow" and where.isdigit() and int(where) < len(flows):
        flow = flows[int(where)]
        if isinstance(flow, dict):
            return (
                f"What shows that {flow.get('from')!r} -> {flow.get('to')!r} happens, "
                "or is it proposed?"
            )
    return ""


def review_plan(
    plan: dict, gcp_icon_style: str | None = None, source_findings: list | None = None
) -> dict:
    """Return readiness per level, coverage, claim mix and review findings for a plan.

    `source_findings` are lint findings about the plan's Markdown, such as fence advisories.
    """
    lint = lint_plan(plan, gcp_icon_style) + list(source_findings or [])
    items = (
        [(i, t) for i, t, _ in _entries(plan) if isinstance(i, dict)]
        if isinstance(plan, dict)
        else []
    )
    level_of = {
        i["name"]: ELEMENT_LEVELS[t] for i, t in items if isinstance(i.get("name"), str)
    }
    flows = plan.get("flows") if isinstance(plan, dict) else None
    flows = flows if isinstance(flows, list) else []
    findings = [
        _finding(
            f.code,
            f.message,
            f.where,
            level_of.get(f.where, "plan"),
            _lint_question(f.code, f.where, flows, f.message),
            f.severity,
        )
        for f in lint
    ]
    review = {
        "operation": "plan-review",
        "ok": not errors(lint),
        "levels": {},
        "ready_levels": [],
        "max_level": None,
        "coverage": {},
        "claim_status": {},
        "findings": findings,
        "gaps": [],
        "assumptions": [],
    }
    if errors(lint):
        reason = f"{len(errors(lint))} plan-lint error(s); fix them first"
        review["levels"] = {lvl: {"status": "blocked", "reasons": [reason]} for lvl in LEVELS}
        review["finding_count"] = len(findings)
        return review
    model, fidelity = compile_plan(plan, gcp_icon_style)  # lint is clean, so this compiles

    # Readiness: the same projection and validation `plan-render --level <level>` applies.
    for lvl in LEVELS:
        problems = validate_model(project_model(model, PROFILES[lvl]), PROFILES[lvl])
        review["levels"][lvl] = {
            "status": "blocked" if problems else "ready",
            "reasons": [p["message"] for p in problems[:5]],
        }
    if "deployment" in model:
        problem = deployment_placement_problem(model["deployment"])
        reasons = (
            [problem]
            if problem
            else [
                f"environment {e['name']!r} has no instances, so its view is not drawn"
                for e in empty_environments(model["deployment"])
            ]
        )
        blocked = bool(problem)
        if review["levels"]["container"]["status"] != "ready":
            reasons.append("the container level must be ready first")
            blocked = True
        if not problem:
            reasons += [f.message for f in lint if f.code in {"unevidenced-placement", "unevidenced-observation"}]
        review["levels"]["deployment"] = {
            "status": "blocked" if blocked else "ready",
            "reasons": reasons,
        }
    review["ready_levels"] = [k for k, v in review["levels"].items() if v["status"] == "ready"]
    for lvl in LEVELS:
        if review["levels"][lvl]["status"] != "ready":
            break
        review["max_level"] = lvl

    elements = [e for e in model["elements"] if e["type"] != "software_system" or e.get("external")]
    owned = [e for e in elements if e["type"] in {"container", "component"}]
    review["coverage"] = {
        "elements": len(elements),
        "elements_with_evidence_percent": _percent(
            sum(bool(e["evidence_ids"]) for e in elements), len(elements)
        ),
        "flows": len(flows),
        "flows_with_evidence_percent": _percent(
            sum(bool(f.get("evidence")) for f in flows), len(flows)
        ),
        "containers_and_components_with_technology_percent": _percent(
            sum(bool(e.get("technology")) for e in owned), len(owned)
        ),
    }
    if "deployment" in model:
        placed = [n for n in model["deployment"]["nodes"] if n["type"] != "cloud"]
        placed += model["deployment"]["infrastructure_nodes"] + model["deployment"]["instances"]
        review["coverage"]["placements_with_evidence_percent"] = _percent(
            sum(bool(p.get("evidence_ids")) for p in placed), len(placed)
        )
    claims = list(elements) + [{"status": claim_status(f)} if claim_status(f) else {} for f in flows]
    review["claim_status"] = {
        status: sum(c.get("status") == status for c in claims) for status in CLAIM_STATUSES
    } | {"unstated": sum("status" not in c for c in claims)}
    review["gaps"] = list(plan.get("gaps") or [])
    review["assumptions"] = list(plan.get("assumptions") or [])

    add = findings.append
    if not plan.get("people"):
        add(
            _finding(
                "no-people",
                "No people: the system context shows no users or operators",
                "people",
                "system",
                "Who uses, operates or administers this system?",
            )
        )
    if not plan.get("external_systems"):
        add(
            _finding(
                "no-external-systems",
                "No external systems: confirm the system depends on nothing outside your ownership",
                "external_systems",
                "system",
                "Which systems outside your ownership does it call, or receive data from?",
            )
        )
    parents = {e["id"]: e.get("parent_id") for e in model["elements"]}
    # A flow end is an element's name or its explicit id.
    ends = {**{i: i for i in parents}, **{e["name"]: e["id"] for e in model["elements"]}}
    touched = set()
    for flow in flows:
        for end in (flow["from"], flow["to"]):
            node = ends.get(end, slugify(end))
            while node and node not in touched:  # a flow on a part touches its parents
                touched.add(node)
                node = parents.get(node)
    for e in elements:
        if e["type"] != "code" and e["id"] not in touched:
            add(
                _finding(
                    "isolated-element",
                    "No flow reaches this element or its parts, so it floats unconnected",
                    e["name"],
                    ELEMENT_LEVELS[e["type"]],
                    f"Who or what does {e['name']!r} talk to, and why?",
                )
            )
    for e in model["elements"]:
        if e.get("unstarted"):
            add(
                _finding(
                    "no-starter",
                    "Nothing starts this: no person, trigger or outside system leads to it, "
                    "so its card says 'Caller not confirmed'",
                    e["name"],
                    ELEMENT_LEVELS[e["type"]] if e["type"] != "software_system" else "system",
                    f"Who or what starts {e['name']!r}: a person, another system, a schedule or an event?",
                )
            )
    for caller, element, entry in _direct_callers(model):
        add(
            _finding(
                "caller-ingress",
                f"Drawn as a direct call, but {element} is behind {entry}",
                caller,
                "deployment",
                f"Does {caller!r} reach {element!r} through {entry!r}? "
                "If so, link the caller to the entry point.",
            )
        )
    if "deployment" in model:
        for name, network in _misplaced(model):
            add(
                _finding(
                    "placement-scope",
                    f"Drawn inside {network}, but this service runs outside customer networks",
                    name,
                    "deployment",
                    f"Is {name!r} a regional or global service, or is only a private endpoint in "
                    f"{network!r}? Place the service on its region, project or account.",
                )
            )
        for caller, element, network in _no_entry(model):
            add(
                _finding(
                    "no-entry-point",
                    f"Calls {element} inside {network}, and nothing in the deployment lets the call in",
                    caller,
                    "deployment",
                    f"How does {caller!r} reach {element!r}: a load balancer, an API gateway, a VPN "
                    "or a public address? Add it as infrastructure and link it.",
                )
            )
    for e in owned:
        if not e.get("technology"):
            add(
                _finding(
                    "missing-technology",
                    "No technology label",
                    e["name"],
                    ELEMENT_LEVELS[e["type"]],
                    f"What is {e['name']!r} built with or run on (language, framework, product)?",
                )
            )
    for e in elements:
        if e.get("status") == "observed" and not e["evidence_ids"]:
            add(
                _finding(
                    "observed-without-evidence",
                    "Marked observed but cites no evidence; the claim is stronger than its support",
                    e["name"],
                    ELEMENT_LEVELS[e["type"]],
                    f"Where can {e['name']!r} be seen, or should it be inferred or proposed?",
                )
            )
    for i, flow in enumerate(flows):
        if flow.get("status") == "observed" and not flow.get("evidence"):
            add(
                _finding(
                    "observed-without-evidence",
                    "Flow marked observed but cites no evidence",
                    str(i),
                    "plan",
                    f"What shows that {flow['from']!r} -> {flow['to']!r} happens?",
                )
            )
    for item, typ in items:
        description = item.get("description")
        if typ in {"system", "code"} or not isinstance(description, str):
            continue
        if len(description.split()) < 3 or description.strip().lower() == item["name"].lower():
            add(
                _finding(
                    "thin-description",
                    "Description is too short to say what the element is responsible for",
                    item["name"],
                    ELEMENT_LEVELS[typ],
                    f"In one sentence, what does {item['name']!r} do?",
                )
            )
    if "deployment" in model:
        deployment = model["deployment"]
        runs_in = {}
        for instance in deployment["instances"]:
            runs_in.setdefault(instance["element_id"], set()).add(instance["environment"])
        empty = empty_environments(deployment)
        populated = [e for e in deployment["environments"] if e not in empty]
        for e in model["elements"]:
            if e["type"] != "container":
                continue
            envs = runs_in.get(e["id"], set())
            missing = [env["name"] for env in populated if env["id"] not in envs]
            if not envs:
                add(
                    _finding(
                        "unplaced-container",
                        "Container has no deployment instance",
                        e["name"],
                        "deployment",
                        f"Where does {e['name']!r} run (account or project, region, network)?",
                    )
                )
            elif missing:
                names = ", ".join(missing)
                add(
                    _finding(
                        "unplaced-container",
                        f"Container has no instance in: {names}",
                        e["name"],
                        "deployment",
                        f"Where does {e['name']!r} run in {names}, or does it not run there?",
                    )
                )
    for view in model["views"]:
        if len(view["element_ids"]) > CROWDED_VIEW:
            add(
                _finding(
                    "crowded-view",
                    f"{len(view['element_ids'])} boxes in one view; split it or use groups",
                    view["id"],
                    VIEW_LEVELS.get(view["type"], "plan"),
                )
            )
    steps = sorted({f["order"] for f in flows if "order" in f})
    if len(flows) >= 4 and not steps:
        add(
            _finding(
                "no-main-path",
                "No flow has an `order`, so no diagram shows a main path",
                "flows",
                "container",
                "What are the 3 to 9 main steps, from who starts it to the result?",
            )
        )
    elif steps != list(range(1, len(steps) + 1)):
        add(
            _finding(
                "main-path-gap",
                f"The steps {', '.join(map(str, steps))} have a gap, so diagrams leave the numbers out",
                "flows",
                "container",
                "Which step is missing, or should the rest be numbered again?",
            )
        )
    containers = [e for e in model["elements"] if e["type"] == "container"]
    capabilities = {e.get("group") or e["name"] for e in containers}
    if len(capabilities) > MOST_CAPABILITIES:
        add(
            _finding(
                "no-capabilities",
                f"{len(capabilities)} parts are too many for the executive overview, which then "
                "shows only the system context",
                "containers",
                "container",
                f"Which 3 to {MOST_CAPABILITIES} things does the system do? Give each container that `group`.",
            )
        )
    for code, texts, most, where in (
        ("long-arrow-labels", [f["description"] for f in flows], ARROW_WORDS, "flows"),
        ("long-names", [e["name"] for e in elements if e["type"] != "code"], NAME_WORDS, "elements"),
    ):
        long = [t for t in dict.fromkeys(texts) if len(t.split()) > most]
        if long:
            add(
                _finding(
                    code,
                    f"{len(long)} longer than {most} words: " + "; ".join(long[:5])
                    + (f"; and {len(long) - 5} more" if len(long) > 5 else ""),
                    where,
                    "plan",
                    "What is the shortest text that still says it? Details go in the description.",
                )
            )
    for dropped in fidelity.dropped:
        add(_finding("dropped-flow", dropped, dropped.split(":")[0]))
    review["finding_count"] = len(findings)
    return review


def review_exit_code(review: dict, strict: bool = False) -> int:
    """1 when the plan has lint errors, or under --strict when anything was found."""
    return 1 if not review["ok"] or (strict and review["findings"]) else 0


def render_review_markdown(review: dict) -> str:
    lines = ["# Plan review", "", "| Level | Status | Why |", "| --- | --- | --- |"]
    for level, state in review["levels"].items():
        why = "; ".join(state["reasons"]) or "-"
        lines.append(f"| {level} | {state['status']} | {why} |")
    lines += ["", f"Deepest ready C4 level: {review['max_level'] or 'none'}", ""]
    if review["coverage"]:
        lines += ["## Coverage", ""]
        lines += [
            f"- {k.replace('_', ' ')}: {v if v is not None else '-'}"
            for k, v in review["coverage"].items()
        ]
        lines += ["", "## Claim status", ""]
        lines += [f"- {k}: {v}" for k, v in review["claim_status"].items()]
        lines.append("")
    lines += ["## Findings", ""]
    if not review["findings"]:
        lines += ["None.", ""]
    for level in (*LEVELS, "deployment", "plan"):
        group = [f for f in review["findings"] if f["level"] == level]
        if group:
            lines += [f"### {level}", ""]
            for f in group:
                where = f" ({f['where']})" if f["where"] else ""
                lines.append(f"- **{f['severity']}: {f['code']}**{where}: {f['message']}")
                if f["question"]:
                    lines.append(f"  - Ask: {f['question']}")
            lines.append("")
    for title, key in (("Open gaps", "gaps"), ("Assumptions", "assumptions")):
        if review[key]:
            lines += [f"## {title}", ""] + [f"- {x}" for x in review[key]] + [""]
    return "\n".join(lines)
