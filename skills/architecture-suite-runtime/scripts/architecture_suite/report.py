"""Evidence and uncertainty accompany the diagram package."""

import json
import re
from .model import ELEMENT_TYPE_DEPTH, deployment_providers, deployment_view_id
from .safety import safe_text
from .aws import LOGOS, catalog
from .style import element_logo, service_name


def _table(headings: tuple[str, ...], rows: list[tuple]) -> list[str]:
    def cell(value):
        return " ".join(safe_text(value or "").split()).replace("|", "\\|")

    lines = ["| " + " | ".join(headings) + " |", "|" + " --- |" * len(headings)]
    return lines + ["| " + " | ".join(map(cell, row)) + " |" for row in rows]


def markdown_text(value: object) -> str:
    """One line of text that Markdown shows as it is: no markup, HTML or table cell breaks."""
    text = " ".join(safe_text(value or "").split())
    return re.sub(r"([\\`*_~\[\]<>&])", r"\\\1", text).replace("|", "&#124;")


def markdown_diagram(title: str, mermaid: str, *text: str) -> list[str]:
    """The opening of a Markdown export: a title, the text below it and the diagram."""
    lines = ["# " + markdown_text(title), ""]
    for paragraph in filter(None, text):
        lines += [markdown_text(paragraph), ""]
    return [*lines, "```mermaid", mermaid.rstrip("\n"), "```"]


def type_text(element: dict) -> str:
    """An element's type in a table: "external software system (vendor)"."""
    text = element["type"].replace("_", " ")
    if not element.get("external"):
        return text
    return f"external {text}" + (f" ({element['kind']})" if element.get("kind") else "")


def _facts(model: dict) -> list[str]:
    """Every element and flow in full. The diagrams show a name and one line."""
    by_id = {e["id"]: e for e in model["elements"]}
    lines = ["", "## Elements", ""]
    lines += _table(
        ("Name", "Type", "Technology", "Cloud service", "Description", "Status", "Evidence"),
        [
            (
                e["name"],
                type_text(e),
                e.get("technology"),
                service_name(e),
                e.get("description"),
                e.get("status"),
                ", ".join(e.get("evidence_ids", [])),
            )
            for e in model["elements"]
        ],
    )
    # A flow is drawn in several views; it is listed once, between its finest ends.
    flows = {}
    for r in model.get("relationships", []):
        ends = [by_id.get(r[k]) for k in ("source_id", "destination_id")]
        if None in ends:
            continue
        depth = sum(ELEMENT_TYPE_DEPTH[e["type"]] for e in ends)
        for flow in r.get("flows") or [{**r, "id": (r.get("flow_ids") or [r["id"]])[0]}]:
            if flow["id"] not in flows or depth > flows[flow["id"]][0]:
                flows[flow["id"]] = (depth, ends, flow)
    if flows:
        lines += ["", "## Flows", ""]
        lines += _table(
            ("From", "To", "Description", "Technology", "Status", "Evidence"),
            [
                (
                    source["name"],
                    destination["name"],
                    flow.get("description"),
                    flow.get("technology"),
                    flow.get("status"),
                    ", ".join(flow.get("evidence_ids", [])),
                )
                for _, (source, destination), flow in flows.values()
            ],
        )
    return lines


def _placements(model: dict, environments: set[str]) -> list[str]:
    """Each placement with its own source, so a reader can see which are only assumed."""
    deployment = model["deployment"]
    names = {e["id"]: e["name"] for e in model["elements"]}
    envs = {e["id"]: e["name"] for e in deployment["environments"]}
    nodes = {n["id"]: n for n in deployment["nodes"]}
    sources = {e["id"]: e.get("reference", "") for e in model["evidence"]}

    def path(ident):
        found = []
        while ident in nodes:
            found.insert(0, nodes[ident]["name"])
            ident = nodes[ident].get("parent_id")
        return " > ".join(found)

    return _table(
        ("Environment", "Part", "Runs in", "Status", "Source"),
        [
            (
                envs[i["environment"]],
                names[i["element_id"]] if "element_id" in i else i["name"],
                path(i.get("node_id", i.get("parent_id"))),
                i.get("status") or ("" if i.get("evidence_ids") else "not stated"),
                "; ".join(sources.get(e, e) for e in i.get("evidence_ids", [])),
            )
            for i in (*deployment["instances"], *deployment["infrastructure_nodes"])
            if i["environment"] in environments
        ],
    )


def render_architecture_report(
    model: dict, *, verification: dict | None = None, logos: bool = True
) -> str:
    lines = [
        "# " + safe_text(model["system"]["name"]),
        "",
        safe_text(model["system"]["classification"]),
        "",
        safe_text(model["system"]["scope"]),
        "",
        "## Evidence",
        "",
    ]
    for e in model["evidence"]:
        line = f":{e['line']}" if e.get("line") not in (None, "") else ""
        excerpt = f" — {safe_text(e['excerpt'])}" if e.get("excerpt") else ""
        lines.append(f"- {safe_text(e['id'])}: {safe_text(e.get('reference', ''))}{line}{excerpt}")
    for heading, key in (("Assumptions", "assumptions"), ("Gaps", "gaps")):
        lines.extend(["", "## " + heading, ""])
        lines.extend("- " + safe_text(v) for v in model.get(key, []))
    lines += _facts(model)
    drawn_logos = {element_logo(e) for e in model["elements"]} - {None} if logos else ()
    if drawn_logos:  # CC BY asks for these credits; the other owners ask for a notice
        lines += ["", "## Product logos", ""]
        lines += ["- " + catalog(LOGOS)[key]["notice"] for key in sorted(drawn_logos)]
    elements, relationships = model["elements"], model.get("relationships", [])
    if any("status" in item for item in elements + relationships):
        lines.extend(["", "## Claim status", ""])
        for status in ("observed", "inferred", "proposed", "unknown", None):
            counts = [
                sum(item.get("status") == status for item in items)
                for items in (elements, relationships)
            ]
            if any(counts):
                lines.append(
                    f"- {status or 'not stated'}: {counts[0]} elements, "
                    f"{counts[1]} relationships (counted per view; a flow can appear at several levels)"
                )
    deployment = model.get("deployment") or {}
    placed = {i["environment"] for i in deployment.get("instances", [])}
    drawn = set((verification or {}).get("diagrams", {}))
    views = [
        (deployment_view_id(env["id"]), env)
        for env in deployment.get("environments", [])
        if env["id"] in placed
    ]
    # Only the deployment views this publication drew (all of them without a layout report).
    views = [(v, env) for v, env in views if verification is None or f"06-{v}/{v}" in drawn]
    if views:
        lines.extend(["", "## Deployment views", ""])
        for view, env in views:
            cloud = any(n["type"] == "cloud" and n["environment"] == env["id"] for n in deployment["nodes"])
            clouds = ", ".join(deployment_providers(model, env["id"])) or (
                "cloud not stated" if cloud else "no cloud"
            )
            lines.append(f"- `06-{view}/`: {safe_text(env['name'])} ({clouds})")
        lines += ["", "## Where each part runs", ""] + _placements(model, {env["id"] for _, env in views})
    if verification is not None:
        lines.extend(
            [
                "",
                "## Layout verification",
                "",
                "```json",
                json.dumps(verification, indent=2),
                "```",
            ]
        )
    return "\n".join(lines) + "\n"
