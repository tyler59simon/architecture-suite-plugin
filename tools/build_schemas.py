"""Generate distributed machine-readable contracts; field semantics are checked by model.py."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "skills/architecture-suite-runtime/scripts/architecture_suite/assets"
STRING = {"type": "string"}
STRINGS = {"type": "array", "items": STRING}
STATUS = {"enum": ["observed", "inferred", "proposed", "unknown"]}


def obj(properties, required=()):
    return {"type": "object", "properties": properties, "required": list(required)}


def array(item):
    return {"type": "array", "items": item}


def main():
    evidence = obj(
        {
            "id": STRING,
            "reference": STRING,
            "excerpt": STRING,
            "line": {"type": "integer", "minimum": 1},
            "confidence": {"type": "number", "minimum": 0, "maximum": 1},
        },
        ("id",),
    )
    element = obj(
        {
            "id": STRING,
            "name": STRING,
            "type": STRING,
            "description": STRING,
            "technology": STRING,
            "icon": STRING,
            "unstarted": {"type": "boolean"},
            "parent_id": STRING,
            "members": STRINGS,
            "evidence_ids": STRINGS,
            "confidence": {"type": "number", "minimum": 0, "maximum": 1},
            "tags": STRINGS,
            "status": STATUS,
            "cloud": obj(
                {"provider": STRING, "service": STRING, "icon": {"type": "boolean"}},
                ("provider", "service"),
            ),
        },
        ("id", "name", "description", "type"),
    )
    relation = obj(
        {
            "id": STRING,
            "source_id": STRING,
            "destination_id": STRING,
            "description": STRING,
            "technology": STRING,
            "evidence_ids": STRINGS,
            "flow_ids": STRINGS,
            "flows": array(
                obj(
                    {
                        "id": STRING,
                        "description": STRING,
                        "technology": STRING,
                        "evidence_ids": STRINGS,
                        "status": STATUS,
                    },
                    ("id", "description"),
                )
            ),
            "status": STATUS,
        },
        ("id", "source_id", "destination_id", "description"),
    )
    view = obj(
        {
            "id": STRING,
            "type": STRING,
            "title": STRING,
            "boundary_id": STRING,
            "element_ids": STRINGS,
            "relationship_ids": STRINGS,
            "direction": STRING,
        },
        ("id", "type", "title", "element_ids", "relationship_ids"),
    )
    provider = {"enum": ["aws", "gcp", "azure"]}
    cloud = obj({"provider": STRING, "service": STRING}, ("provider", "service"))
    # Structurizr-shaped deployment: every item names its environment.
    tracked = {"environment": STRING, "status": STATUS, "evidence_ids": STRINGS}
    deployment = obj(
        {
            "environments": array(
                obj(
                    {"id": STRING, "name": STRING, "deployment_groups": STRINGS},
                    ("id", "name"),
                )
            ),
            "nodes": array(
                obj(
                    {
                        "id": STRING,
                        "type": STRING,
                        "name": STRING,
                        "parent_id": STRING,
                        "provider": provider,
                        "technology": STRING,
                        "instances": STRING,
                        **tracked,
                    },
                    ("id", "environment", "type", "name"),
                )
            ),
            "infrastructure_nodes": array(
                obj(
                    {
                        "id": STRING,
                        "parent_id": STRING,
                        "name": STRING,
                        "role": STRING,
                        "technology": STRING,
                        "cloud": cloud,
                        **tracked,
                    },
                    ("id", "environment", "parent_id", "name", "role"),
                )
            ),
            "instances": array(
                obj(
                    {
                        "id": STRING,
                        "element_id": STRING,
                        "node_id": STRING,
                        "instance_id": {"type": "integer", "minimum": 1},
                        "deployment_groups": STRINGS,
                        **tracked,
                    },
                    ("id", "environment", "element_id", "node_id", "instance_id"),
                )
            ),
            "relationships": array(
                obj(
                    {
                        "id": STRING,
                        "source_id": STRING,
                        "destination_id": STRING,
                        "description": STRING,
                        "technology": STRING,
                        "linked_relationship_id": STRING,
                        **tracked,
                    },
                    ("id", "environment", "source_id", "destination_id"),
                )
            ),
        },
        ("environments", "nodes", "infrastructure_nodes", "instances", "relationships"),
    )
    model = obj(
        {
            "schema_version": {"enum": ["3.0", "3.1"]},
            "system": obj(
                {k: STRING for k in ("name", "description", "classification", "scope")},
                ("name", "description", "classification", "scope"),
            ),
            "elements": array(element),
            "relationships": array(relation),
            "views": array(view),
            "evidence": array(evidence),
            "assumptions": STRINGS,
            "gaps": STRINGS,
            "deployment": deployment,
        },
        ("schema_version", "system", "elements", "relationships", "views", "evidence"),
    )
    model["$schema"] = "https://json-schema.org/draft/2020-12/schema"
    (ASSETS / "architecture-model.schema.json").write_text(
        json.dumps(model, indent=2), encoding="utf-8", newline="\r\n"
    )
    refs = {"oneOf": [STRING, STRINGS]}
    # An explicit id pins an element's identity across renames; it defaults to the name's slug.
    plan_id = {"type": "string", "pattern": "^[a-z0-9]+(?:-[a-z0-9]+)*$"}
    base = {
        "id": plan_id,
        "name": STRING,
        "description": STRING,
        "technology": STRING,
        "group": STRING,
        "icon": STRING,
        "evidence": refs,
        "tags": STRINGS,
        "status": STATUS,
    }
    code = obj(
        {
            **base,
            "kind": {"enum": ["class", "interface", "module", "function"]},
            "members": STRINGS,
        },
        ("name", "members"),
    )
    component = obj(
        {**base, "aws_service": STRING, "gcp_service": STRING, "azure_service": STRING, "code": array(code)}, ("name", "description")
    )
    container = obj(
        {**base, "aws_service": STRING, "gcp_service": STRING, "azure_service": STRING, "components": array(component)},
        ("name", "description"),
    )
    for item in (code, component, container):
        item["additionalProperties"] = False
    # Deployment objects stay open: plan-lint reports unknown keys as findings.
    plan_node = obj(
        {
            "id": plan_id,
            "name": STRING,
            "type": STRING,
            "provider": provider,
            "instances": {"oneOf": [{"type": "integer", "minimum": 1}, STRING]},
            "technology": STRING,
            "evidence": refs,
            "status": STATUS,
            "infrastructure": array(
                obj(
                    {
                        "id": plan_id,
                        "name": STRING,
                        "role": STRING,
                        "technology": STRING,
                        "aws_service": STRING,
                        "gcp_service": STRING,
                        "azure_service": STRING,
                        "evidence": refs,
                        "status": STATUS,
                    },
                    ("name", "role"),
                )
            ),
            "children": array({"$ref": "#/$defs/deployment_node"}),
            "nodes": array({"$ref": "#/$defs/deployment_node"}),
        },
        ("name",),
    )
    placement = obj(
        {
            "element": STRING,
            "element_id": STRING,
            "container": STRING,
            "node": STRING,
            "node_id": STRING,
            "groups": STRINGS,
            "deployment_groups": STRINGS,
            "evidence": refs,
            "status": STATUS,
        }
    )
    # One spelling of each endpoint is required.
    placement["allOf"] = [
        {"anyOf": [{"required": [key]} for key in ("element", "element_id", "container")]},
        {"anyOf": [{"required": [key]} for key in ("node", "node_id")]},
    ]
    plan_deployment = {
        "nodes": array({"$ref": "#/$defs/deployment_node"}),
        "placements": array(placement),
        "links": array(
            obj(
                {
                    "from": STRING,
                    "to": STRING,
                    "description": STRING,
                    "technology": STRING,
                    "evidence": refs,
                    "status": STATUS,
                },
                ("from", "to"),
            )
        ),
        # The default for every node, placement and link that states neither itself.
        "evidence": refs,
        "status": STATUS,
    }
    plan = obj(
        {
            "schema_version": {"const": "architecture-plan/v1"},
            "title": STRING,
            "gcp_icon_style": {"enum": ["auto", "modern", "legacy"]},
            "system": {
                **model["properties"]["system"],
                "properties": {**model["properties"]["system"]["properties"], "id": plan_id},
            },
            "people": array(obj(base, ("name", "description"))),
            "triggers": array(
                obj({**base, "kind": {"enum": ["schedule", "event", "webhook", "manual", "device"]}}, ("name", "kind", "description"))
            ),
            "external_systems": array(
                obj({**base, "kind": {"enum": ["vendor", "partner", "internal"]}}, ("name", "description"))
            ),
            "containers": array(container),
            "flows": array(
                obj(
                    {
                        "from": STRING,
                        "to": STRING,
                        "description": STRING,
                        "technology": STRING,
                        "order": {"type": "integer", "minimum": 1},
                        "evidence": refs,
                        "status": STATUS,
                    },
                    ("from", "to", "description"),
                )
            ),
            "layout": obj(
                {
                    "direction": {"enum": ["auto", "down", "right"]},
                    "views": {
                        "type": "object",
                        "additionalProperties": {"enum": ["auto", "down", "right"]},
                    },
                }
            ),
            "deployment": obj(
                {
                    "provider": provider,
                    **plan_deployment,
                    "environments": array(
                        obj(
                            {"id": STRING, "name": STRING, "provider": provider, **plan_deployment},
                            ("name",),
                        )
                    ),
                }
            ),
            "evidence": {"type": "array"},
            "assumptions": STRINGS,
            "gaps": STRINGS,
        },
        ("system", "containers", "flows"),
    )
    plan.update(
        {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "additionalProperties": False,
            "$defs": {"deployment_node": plan_node},
        }
    )
    (ASSETS / "architecture-plan.schema.json").write_text(
        json.dumps(plan, indent=2), encoding="utf-8", newline="\r\n"
    )
    manifest = json.loads((ASSETS / "manifest.json").read_text())
    import hashlib

    for path in ASSETS.glob("*.schema.json"):
        manifest[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    # Bytes, not text: the manifest is LF in the repository on every OS (as in build_manifest.py).
    (ASSETS / "manifest.json").write_bytes(json.dumps(manifest, indent=2).encode())


if __name__ == "__main__":
    main()
