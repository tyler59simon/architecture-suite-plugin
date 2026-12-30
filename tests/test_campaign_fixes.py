"""Regressions found by rendering a campaign of fictional systems (plans, IaC, scenarios)."""

import io
import json
import time
import xml.etree.ElementTree as ET
from copy import deepcopy

import pytest
from PIL import Image, ImageFont

from drawio_cells import drawio_cells, label_text
from architecture_suite import cli
from architecture_suite.emit import render_scene_drawio, render_scene_svg
from architecture_suite.infrastructure import import_infrastructure
from architecture_suite.model import SLUG_MAX, slugify, validate_model
from architecture_suite.overview_layout import build_overview_scene
from architecture_suite.plan import compile_plan, errors, lint_plan
from architecture_suite.renderers import (
    MAX_PNG_PIXELS,
    MAX_PNG_WIDTH,
    _quoted,
    _built,
    _scene,
    directed_model,
    layout_measurements,
    render_mermaid,
    render_plantuml,
    container_direction,
    render_svg_png,
)
from architecture_suite.report import render_architecture_report
from architecture_suite.safety import SafetyError
from architecture_suite.scenarios import scenario_mermaid, scenario_scene
from architecture_suite.style import _font


def _codes(findings):
    return {f.code for f in findings}


def test_text_measurement_uses_one_layout_engine_on_every_host():
    # Raqm (picked automatically where libraqm is installed, e.g. Linux) wraps differently.
    assert _font(13).layout_engine == ImageFont.Layout.BASIC


def test_mermaid_escapes_hash_and_scenario_semicolons(model):
    # User text that looks like an entity code stays literal.
    assert _quoted("C# #10; done") == '"C#35; #35;10; done"'
    api = next(e for e in model["elements"] if e["type"] == "container")
    person = next(e for e in model["elements"] if e["type"] == "person")
    scenario = {
        "schema_version": "architecture-scenario/v1",
        "name": "Semicolons",
        "participants": [person["id"], api["id"]],
        "steps": [
            {"from": person["id"], "to": api["id"], "description": "a; b & <c>"},
            {
                "type": "opt",
                "condition": "x; y",
                "steps": [{"from": api["id"], "to": person["id"], "description": "ok"}],
            },
        ],
    }
    source = scenario_mermaid(scenario, model)
    assert ": a#59; b #38; #60;c#62;" in source
    assert "opt x#59; y" in source
    # No bare semicolon may end a statement early; entity codes keep their own.
    for line in source.splitlines()[1:]:
        assert ";" not in line.replace("#59;", "").replace("#38;", "").replace(
            "#60;", ""
        ).replace("#62;", "")


def test_scenario_mermaid_redacts_like_every_other_format(model):
    """Messages and conditions pass through safe_text, as in the PlantUML scenario."""
    api = next(e for e in model["elements"] if e["type"] == "container")
    person = next(e for e in model["elements"] if e["type"] == "person")
    probe = "postgres://app:hunter2@db/orders and token=abcd1234\x0b\x08"
    scenario = {
        "schema_version": "architecture-scenario/v1",
        "name": "Credentials",
        "participants": [person["id"], api["id"]],
        "steps": [
            {"from": person["id"], "to": api["id"], "description": probe},
            {
                "type": "alt",
                "condition": probe,
                "steps": [{"from": api["id"], "to": person["id"], "description": "ok"}],
            },
        ],
    }
    source = scenario_mermaid(scenario, model)
    assert "hunter2" not in source and "abcd1234" not in source
    assert source.count("#91;REDACTED#93;") == 4
    assert "\x0b" not in source and "\x08" not in source


def test_json_output_survives_a_non_utf8_console(monkeypatch):
    raw = io.BytesIO()
    stream = io.TextIOWrapper(raw, encoding="cp1252")
    monkeypatch.setattr("sys.stdout", stream)
    cli._json_print({"name": "東京 Gateway"})
    stream.flush()
    assert json.loads(raw.getvalue().decode("cp1252")) == {"name": "東京 Gateway"}


def test_cloudformation_yaml_short_tags_and_documents(tmp_path):
    template = """# rendered by a tool
---
Resources:
  Topic:
    Type: AWS::SNS::Topic
  Queue:
    Type: AWS::SQS::Queue
    Properties:
      Tags: [!Ref Topic]   # flow sequence with a comment
      Body: !Base64 hello
      Script: !Sub |
        echo ${AWS::Region}
      Same: !Equals [a, b]
  Alarm:
    Type: AWS::CloudWatch::Alarm
    Properties:
      AlarmActions:
        - !Ref Topic
--- # trailing empty document
"""
    path = tmp_path / "stack.yaml"
    path.write_text(template, encoding="utf-8")
    topology = import_infrastructure([path])
    edges = {(e["source_id"], e["destination_id"]) for e in topology["relationships"]}
    assert edges == {
        ("input-0-queue", "input-0-topic"),
        ("input-0-alarm", "input-0-topic"),
    }
    path.write_text("a: &x 1\nb: *x\n", encoding="utf-8")
    try:
        import_infrastructure([path])
    except ValueError:
        pass
    else:
        raise AssertionError("aliases must stay unsupported")


def test_terraform_placeholders_are_not_identities(tmp_path):
    def resource(address, kind, values, sensitive=None):
        item = {"address": address, "type": kind, "values": values}
        if sensitive:
            item["sensitive_values"] = sensitive
        return item

    doc = {
        "planned_values": {
            "root_module": {
                "resources": [
                    resource("aws_s3_bucket.a", "aws_s3_bucket", {"bucket": "a"}),
                    resource("aws_sqs_queue.b", "aws_sqs_queue", {"name": "b"}),
                    resource(
                        "aws_db_instance.c",
                        "aws_db_instance",
                        {"password": "AUDIT-SYNTHETIC", "name": "c"},
                        {"password": True},
                    ),
                ]
            }
        },
        "resource_changes": [
            {"address": a, "change": {"after_unknown": {"id": True, "arn": True}}}
            for a in ("aws_s3_bucket.a", "aws_sqs_queue.b", "aws_db_instance.c")
        ],
    }
    path = tmp_path / "plan.json"
    path.write_text(json.dumps(doc))
    topology = import_infrastructure([path])
    assert topology["relationships"] == []
    messages = [f["message"] for f in topology["findings"]]
    assert "Sensitive values masked: password" in messages
    assert "AUDIT-SYNTHETIC" not in json.dumps(topology)


def test_azurerm_secrets_are_masked_without_sensitive_flags(tmp_path):
    """A plan without sensitive_values (hand-written or trimmed) still loses its Azure keys."""
    secrets = {
        "primary_access_key": "KEY-ONE-SYNTHETIC",
        "secondary_access_key": "KEY-TWO-SYNTHETIC",
        "primary_connection_string": "CONN-SYNTHETIC",
        "primary_key": "COSMOS-SYNTHETIC",
        "secondary_readonly_key": "COSMOS-RO-SYNTHETIC",
        "sas_token": "SAS-SYNTHETIC",
    }
    doc = {
        "planned_values": {
            "root_module": {
                "resources": [
                    {
                        "address": "azurerm_storage_account.orders",
                        "type": "azurerm_storage_account",
                        "values": {"name": "orders", **secrets},
                    }
                ]
            }
        }
    }
    path = tmp_path / "plan.json"
    path.write_text(json.dumps(doc))
    (resource,) = import_infrastructure([path])["resources"]
    assert resource["properties"]["name"] == "orders"
    assert all(resource["properties"][key] == "[REDACTED]" for key in secrets)
    assert "SYNTHETIC" not in json.dumps(resource)


def test_resource_and_service_names_are_never_masked(tmp_path):
    """A resource or service named like a secret keeps its name and its body is scrubbed
    (AZR-5: `UserAccessKey` was masked whole and crashed the import)."""
    stack = tmp_path / "stack.yaml"
    stack.write_text(
        "Resources:\n"
        "  UserAccessKey:\n    Type: AWS::IAM::AccessKey\n    Properties:\n      UserName: bob\n"
        "  DbSecret:\n    Type: AWS::SecretsManager::Secret\n"
        "    Properties:\n      SecretString: HUNTER-SYNTHETIC\n",
        encoding="utf-8",
    )
    topology = import_infrastructure([stack])
    types = {r["id"]: r["type"] for r in topology["resources"]}
    assert types == {
        "input-0-useraccesskey": "AWS::IAM::AccessKey",
        "input-0-dbsecret": "AWS::SecretsManager::Secret",
    }
    assert "HUNTER-SYNTHETIC" not in json.dumps(topology)
    compose = tmp_path / "compose.yaml"
    compose.write_text(
        "services:\n  token-service:\n    environment:\n      - API_TOKEN=x\n  api:\n"
        "    depends_on: [token-service]\n",
        encoding="utf-8",
    )
    topology = import_infrastructure([compose])
    assert {(e["source_id"], e["destination_id"]) for e in topology["relationships"]} == {
        ("input-0-api", "input-0-token-service")
    }


def test_aks_kube_config_keys_are_masked_without_sensitive_flags(tmp_path):
    values = {
        "name": "aks",
        "kube_config": [{"host": "https://aks.example", "client_key": "CLIENT-KEY-SYNTHETIC"}],
        "kube_config_raw": "RAW-CONFIG-SYNTHETIC",
    }
    doc = {
        "planned_values": {
            "root_module": {
                "resources": [
                    {"address": "azurerm_kubernetes_cluster.aks", "type": "azurerm_kubernetes_cluster", "values": values}
                ]
            }
        }
    }
    path = tmp_path / "plan.json"
    path.write_text(json.dumps(doc))
    (resource,) = import_infrastructure([path])["resources"]
    assert resource["properties"]["kube_config"][0]["host"] == "https://aks.example"
    assert "SYNTHETIC" not in json.dumps(resource)


def test_a_long_key_name_does_not_stall_the_import(tmp_path):
    """AZR-7: the key-name pattern's gap before `key` is bounded. The YAML loader refuses
    keys of 1,024 characters or more, so this is the longest key an input can hold."""
    doc = {
        "planned_values": {
            "root_module": {
                "resources": [
                    {"address": "aws_s3_bucket.a", "type": "aws_s3_bucket", "values": {"primary_" * 127: "x"}}
                ]
            }
        }
    }
    path = tmp_path / "plan.json"
    path.write_text(json.dumps(doc))
    start = time.monotonic()
    import_infrastructure([path])
    assert time.monotonic() - start < 1.0


def test_compose_and_kubernetes_import_details(tmp_path):
    path = tmp_path / "compose.yaml"
    path.write_text(
        "services:\n"
        "  api:\n    depends_on: [db, ghost]\n    networks: [private, nowhere]\n"
        "  web:\n    depends_on:\n      api:\n        condition: service_started\n"
        "  db: {}\n"
        "networks:\n  private: {}\n",
        encoding="utf-8",
    )
    topology = import_infrastructure([path])
    edges = sorted(
        (e["source_id"][8:], e["destination_id"][8:], e["kind"])
        for e in topology["relationships"]
    )
    assert edges == [
        ("api", "db", "depends-on"),
        ("api", "networks-private", "network-membership"),
        ("web", "api", "depends-on"),
    ]
    assert any(
        f["message"] == "Refers to undeclared services or networks: ghost, networks/nowhere"
        for f in topology["findings"]
    )
    path = tmp_path / "k8s.yaml"
    config = "apiVersion: v1\nkind: ConfigMap\nmetadata:\n  name: {}\n"
    path.write_text(
        config.format("app.config") + "---\n" + config.format("app-config"),
        encoding="utf-8",
    )
    ids = [r["id"] for r in import_infrastructure([path])["resources"]]
    assert ids == ["input-0-default-configmap-app-config", "input-0-default-configmap-app-config-2"]
    path.write_text(config.format("same") + "---\n" + config.format("same"), encoding="utf-8")
    try:
        import_infrastructure([path])
    except ValueError as exc:
        assert "Duplicate infrastructure resource" in str(exc)
    else:
        raise AssertionError("a repeated declaration must stay an error")


def test_slugify_keeps_non_latin_and_long_names_distinct():
    assert slugify("Zürich Ops") == "z-rich-ops"  # Latin text maps exactly as before
    tokyo, osaka = slugify("東京 Gateway"), slugify("大阪 Gateway")
    assert tokyo != osaka and tokyo.startswith("gateway-")
    assert slugify("東京") != slugify("大阪") and slugify("🚀") != slugify("🛰")
    long = slugify("Very long component name " * 12)
    assert len(long) <= SLUG_MAX + 9 and long != slugify("Very long component name " * 13)


def test_lint_names_offending_keys_and_endpoints(plan):
    bad = deepcopy(plan)
    bad["extra"] = {}
    bad["flows"][0]["weight"] = 3
    bad["flows"][0]["to"] = "RequestHandlr"
    messages = {f.code: f.message for f in lint_plan(bad)}
    assert messages["unknown-section"] == "Unknown plan section: extra"
    assert messages["unknown-field"] == "Unknown flow field: weight"
    assert messages["unknown-endpoint"] == (
        "Unknown flow to: 'RequestHandlr' (did you mean 'RequestHandler'?)"
    )


def test_deployment_node_types_follow_the_provider(plan):
    gcp_nodes = deepcopy(plan)
    gcp_nodes["deployment"]["provider"] = "aws"
    gcp_nodes["deployment"]["nodes"][0]["children"].append(
        {"name": "Shop Project", "type": "project"}
    )
    findings = lint_plan(gcp_nodes)
    assert any(
        f.code == "deployment-node" and "project nodes are not part of an AWS deployment" in f.message
        for f in findings
    )
    mixed = deepcopy(plan)
    mixed["deployment"]["provider"] = "aws"
    # The icon follows aws_service when both are set, so drop it to draw a GCP icon.
    mixed["containers"][0].pop("aws_service", None)
    mixed["containers"][0]["gcp_service"] = "Cloud Run"
    assert "provider-service" in _codes(lint_plan(mixed))
    duplicated = deepcopy(plan)
    duplicated["deployment"]["placements"].append({"element": "API", "node": "us-east-1"})
    duplicated["deployment"]["placements"].append({"element": "Customer", "node": "us-east-1"})
    # A second API placement is a second instance; a person cannot be deployed.
    where = {(f.code, f.where) for f in lint_plan(duplicated) if f.blocking}
    assert where == {("deployment-instance", "default-customer-1")}
    model = compile_plan(plan)[0]
    model["deployment"]["nodes"].append(dict(model["deployment"]["nodes"][1]))
    assert any(
        f["code"] == "deployment-id" and f["path"] == model["deployment"]["nodes"][1]["id"]
        for f in validate_model(model)
    )


def test_flow_order_numbers_the_arrow(plan):
    ordered = deepcopy(plan)
    ordered["flows"][0]["order"] = 2
    model = compile_plan(ordered)[0]
    assert any(r["description"].startswith("2. Submits request") for r in model["relationships"])


def test_frame_titles_draw_over_edges_and_mermaid_keeps_direction(model):
    view = next(v for v in model["views"] if v["type"] == "container")
    scene = _scene(model, view)
    svg = render_scene_svg(scene)
    frame = next(b for b in scene.boxes if b.role == "frame")
    title = svg.index(f">{frame.label.lines[0].text}</text>", svg.index('<path id="edge-'))
    assert svg.rindex('<path id="edge-') < title
    assert 'paint-order="stroke"' in svg
    assert "flowchart LR" in render_mermaid(model, {**view, "direction": "right"})
    down = deepcopy(model)
    for v in down["views"]:
        v["direction"] = "down"
    assert "flowchart TB" in render_mermaid(down, next(v for v in down["views"] if v["type"] == "container"))


def test_scene_records_its_direction_and_text_formats_follow_it(model):
    view = next(v for v in model["views"] if v["type"] == "container")
    for direction, mermaid, plantuml in (
        ("down", "flowchart TB", "LAYOUT_TOP_DOWN()"),
        ("right", "flowchart LR", "LAYOUT_LEFT_RIGHT()"),
    ):
        scene = _scene(model, {**view, "direction": direction})
        assert scene.direction == direction
        # On auto the text formats say what ELK picked, not a fixed default.
        auto = {**view, "direction": "auto"}
        assert mermaid in render_mermaid(model, auto, scene=scene)
        assert plantuml in render_plantuml(model, auto, scene=scene)
    for spec in (
        {"type": "overview", "style": "executive"},
        {"type": "deployment"},
    ):
        for direction in ("down", "right"):
            assert _scene(model, {**spec, "direction": direction}).direction == direction


def test_overview_and_deployment_follow_the_direction_every_view_shares(model):
    # A model written with --direction reproduces its overview and deployment layouts.
    down = directed_model(model, "down")
    built = {base: scene for base, _, scene in _built(down, ["executive", "small-multiples"])}
    assert all(scene.direction == "down" for scene in built.values()), built.keys()
    small = next(b for b in built if b.endswith("small-multiples"))
    view = {"type": "overview", "style": "small-multiples", "direction": "down"}
    assert "flowchart TB" in render_mermaid(down, view, scene=built[small])
    mixed = deepcopy(down)
    code = next(v for v in mixed["views"] if v["type"] == "code")
    code["direction"] = "right"
    (_, small_view, small_scene), = _built(mixed, ["small-multiples"], "overview")
    assert small_scene.direction == ""
    # Mixed panels: the text keeps the left-to-right fallback, not the containers view's.
    assert "flowchart LR" in render_mermaid(mixed, small_view, scene=small_scene)
    assert "LAYOUT_LEFT_RIGHT()" in render_plantuml(mixed, small_view, scene=small_scene)
    # The containers view decides, so projecting to a level keeps the same direction.
    for level in ("all", "deployment", "overview"):
        for base, view, _ in _built(mixed, ["executive"], level):
            if view["type"] in {"overview", "deployment"}:
                assert view["direction"] == "down", (level, base)
    assert container_direction({"views": []}) == "auto"


def test_explicit_direction_gives_one_small_multiples_layout_at_every_level(model):
    right = directed_model(model, "right")
    sizes = [
        layout_measurements(right, ["small-multiples"], level, direction="auto")[
            "05-overview/overview-small-multiples"
        ]
        for level in ("all", "overview")
    ]
    assert sizes[0] == sizes[1]


def test_drawio_frames_are_containers_that_hold_their_title_and_contents(model):
    """Moving a frame in draw.io moves its title and everything inside it (the user chose
    this on 2026-12-07 over page-level titles drawn above the arrows)."""
    view = next(v for v in model["views"] if v["type"] == "container")
    scene = _scene(model, view)
    cells = drawio_cells(render_scene_drawio(scene))
    frame = next(b for b in scene.boxes if b.role == "frame")
    data, cell = cells[frame.id]
    assert "container=1;collapsible=0;" in cell.get("style")
    assert label_text(data) == " ".join(ln.text for ln in frame.label.lines)
    assert (data["c4Type"], data["c4Id"]) == ("SystemScopeBoundary", frame.id)
    children = [b for b in scene.boxes if b.parent_id == frame.id]
    assert children and all(cells[b.id][1].get("parent") == frame.id for b in children)
    assert not any("-text-" in ident for ident in cells)


def _container_only(plan):
    plan = deepcopy(plan)
    for container in plan["containers"]:
        container.pop("components", None)
    names = {c["name"] for c in plan["containers"]} | {
        e["name"] for key in ("people", "external_systems") for e in plan.get(key, [])
    }
    plan["flows"] = [f for f in plan["flows"] if f["from"] in names and f["to"] in names]
    plan.pop("deployment", None)
    return plan


def test_level_all_renders_a_container_only_plan(plan):
    assert not errors(lint_plan(_container_only(plan)))
    model = compile_plan(_container_only(plan))[0]
    assert {v["type"] for v in model["views"]} <= {"context", "container"}
    selected = cli._selected_model(model, "all", ("progressive",))
    assert {v["type"] for v in selected["views"]} == {"context", "container"}
    for views in ([None], None, {"a": 1}):
        with pytest.raises(SafetyError, match="Invalid architecture model"):
            cli._selected_model({**model, "views": views}, "all", ("progressive",))


@pytest.mark.parametrize(
    "styles",
    [("executive",), ("executive", "hierarchy"), ("complete",), ("progressive",)],
)
def test_level_overview_renders_a_container_only_plan(plan, styles):
    model = compile_plan(_container_only(plan))[0]
    selected = cli._selected_model(model, "overview", styles)
    assert {v["type"] for v in selected["views"]} == {"context", "container"}


def test_overview_dry_run_accepts_a_container_only_plan(plan, tmp_path, capsys):
    from architecture_suite.plan import render_plan

    source = tmp_path / "plan.md"
    source.write_text(render_plan(_container_only(plan)), encoding="utf-8")
    argv = ["plan-render", "--plan", str(source), "--output", str(tmp_path / "out")]
    argv += ["--level", "overview", "--overview-style", "executive,hierarchy", "--dry-run"]
    assert cli.main(argv) == 0
    assert json.loads(capsys.readouterr().out)["overview_styles"] == ["executive", "hierarchy"]


def test_self_call_labels_stay_inside_nested_frames(model):
    first = next(e["id"] for e in model["elements"] if e["type"] == "person")
    last = next(e["id"] for e in model["elements"] if e["type"] == "container")
    steps = [
        {"from": first, "to": first, "description": "checks itself"},
        {"from": last, "to": last, "description": "retries locally"},
    ]
    for depth in range(4):
        steps = [{"type": "loop", "condition": f"level {depth}", "steps": steps}]
    scenario = {
        "schema_version": "architecture-scenario/v1",
        "name": "Deep loops",
        "participants": [first, last],
        "steps": steps,
    }
    scene = scenario_scene(scenario, model)
    inner = max((b for b in scene.boxes if b.role == "frame"), key=lambda b: b.x)
    labels = [e.label for e in scene.edges if e.label]
    assert len(labels) == 2
    for label in labels:
        assert inner.x < label.x and label.x + label.width < inner.x + inner.width


def test_png_cap_hint_does_not_suggest_the_failing_style(tmp_path):
    with pytest.raises(SafetyError) as error:
        render_svg_png("<svg/>", tmp_path / "huge.png", 30000, 30000)
    assert "small-multiples" not in str(error.value)


@pytest.mark.browser
def test_oversized_png_is_downscaled_to_fit(tmp_path):
    width, height = 9000, 4000
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}"><rect width="{width}" height="{height}" '
        'fill="white"/><rect x="100" y="100" width="8800" height="3800" fill="#526580"/></svg>'
    )
    path = tmp_path / "big.png"
    render_svg_png(svg, path, width, height)
    with Image.open(path) as image:
        assert image.width <= MAX_PNG_WIDTH and image.width * image.height <= MAX_PNG_PIXELS
        assert abs(image.width / image.height - width / height) < 0.01


@pytest.mark.browser
def test_small_multiples_pack_panels_into_rows(model):
    scene = build_overview_scene(model, "small-multiples")
    panels = [b for b in scene.boxes if b.role == "panel-title"]
    assert len({b.y for b in panels}) < len(panels)  # several panels share a row
    assert scene.width <= max(5600, max(b.x + b.width + 96 for b in panels))



@pytest.mark.slow
def test_small_multiples_reuses_view_scenes_without_changing_them(model):
    from architecture_suite.scene import build_view_scene_elk

    view_scenes = {v["id"]: build_view_scene_elk(model, v) for v in model["views"]}
    before = {k: [b.id for b in s.boxes] for k, s in view_scenes.items()}
    reused = build_overview_scene(model, "small-multiples", view_scenes)
    assert render_scene_svg(reused) == render_scene_svg(
        build_overview_scene(model, "small-multiples")
    )
    assert {k: [b.id for b in s.boxes] for k, s in view_scenes.items()} == before

def test_report_evidence_lines_omit_empty_parts(model):
    report = render_architecture_report(
        {**model, "evidence": [{"id": "ev-1", "reference": "brief"}]}
    )
    assert "- ev-1: brief\n" in report + "\n"


def test_credentialed_urls_keep_scheme_and_host_but_hide_the_password_in_every_output(model):
    probe = "reads redis://svc:cachepw77@cache:6379/0"
    model = deepcopy(model)
    container = next(e for e in model["elements"] if e["type"] == "container")
    container["description"] = probe
    model["evidence"] = [{"id": "ev-1", "reference": "a.py", "line": 1, "excerpt": probe}]
    view = next(v for v in model["views"] if v["type"] == "container")
    scenario = {
        "schema_version": "architecture-scenario/v1",
        "name": "Probe",
        "participants": [container["id"]],
        "steps": [{"from": container["id"], "to": container["id"], "description": probe}],
    }
    outputs = (
        render_mermaid(model, view),
        render_architecture_report(model),
        scenario_mermaid(scenario, model),
    )
    for text in outputs:
        assert "cachepw77" not in text and "svc:" not in text
    assert "redis://[REDACTED]@cache:6379/0" in outputs[1]


def test_drawio_title_wraps_like_the_svg_and_clears_the_content(model):
    view = next(v for v in model["views"] if v["type"] == "container")
    view = {**view, "title": "A very long container view title that has to wrap over several lines " * 3}
    scenario = {
        "schema_version": "architecture-scenario/v1",
        "name": "A long scenario title that wraps over three lines " * 4,
        "participants": [e["id"] for e in model["elements"][:2]],
        "steps": [{"from": model["elements"][0]["id"], "to": model["elements"][1]["id"], "description": "Go"}],
    }
    scenes = [_scene(model, view), scenario_scene(scenario, model)]
    for scene in scenes:
        assert len(scene.title_lines) >= 2
        cells = ET.fromstring(render_scene_drawio(scene)).find(".//root")
        title = next(c for c in cells if c.get("id") == "_title")
        assert all(line in title.get("value") for line in scene.title_lines)
        assert "verticalAlign=top" in title.get("style")
        geometry = title.find("mxGeometry")
        bottom = float(geometry.get("y")) + float(geometry.get("height"))
        assert bottom <= min(b.y for b in scene.boxes if b.parent_id is None and b.role != "frame") + 0.01
        assert bottom <= scene.content_top
