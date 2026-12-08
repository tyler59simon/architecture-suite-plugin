"""Evidence and uncertainty accompany the diagram package."""

import json
from .model import deployment_providers, deployment_view_id
from .safety import safe_text


def render_architecture_report(model: dict, *, verification: dict | None = None) -> str:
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
            clouds = ", ".join(deployment_providers(model, env["id"])) or "no cloud"
            lines.append(f"- `06-{view}/`: {safe_text(env['name'])} ({clouds})")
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
