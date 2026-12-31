"""Markdown output: the Mermaid diagram with tables of what it draws."""

import json
from copy import deepcopy

from architecture_suite import renderers
from architecture_suite.cli import main
from architecture_suite.plan import compile_plan
from architecture_suite.report import markdown_text
from architecture_suite.scenarios import scenario_markdown, scenario_mermaid
from architecture_suite.style import Look


def _view(model, kind):
    return next(v for v in model["views"] if v["type"] == kind)


def _table(text, heading) -> list[list[str]]:
    """The cells of the table under a heading, without its header rows."""
    section = text.split(f"## {heading}\n\n", 1)[1].split("\n## ", 1)[0]
    return [row[2:-2].split(" | ") for row in section.strip().splitlines()[2:]]


def test_container_markdown_holds_the_diagram_and_its_facts(model):
    view = _view(model, "container")
    scene = renderers._scene(model, view)
    text = renderers.render_markdown(model, view, scene=scene)
    assert text == renderers.render_markdown(model, view)  # byte-identical across runs
    assert text.startswith(f"# {scene.title}\n")
    mermaid = renderers.render_mermaid(model, view, scene=scene)
    assert f"```mermaid\n{mermaid}```\n" in text
    rows = {row[0]: row for row in _table(text, "Elements")}
    assert set(rows) == {b.element["name"] for b in scene.boxes if b.element}
    api = next(e for e in model["elements"] if e["id"] == "api")
    row = rows[api["name"]]
    assert row[1:4] == ["container", model["system"]["name"], api["technology"]]
    # The source itself, not its id in the model.
    assert row[-1] == next(e["reference"] for e in model["evidence"] if e["id"] == api["evidence_ids"][0])
    names = {b.id: b.element["name"] for b in scene.boxes if b.element}
    assert {tuple(row[:2]) for row in _table(text, "Flows")} == {
        (names[e.source_id], names[e.destination_id]) for e in scene.edges
    }


def test_repeated_cards_are_one_row(model):
    view = {"type": "overview", "style": "small-multiples"}
    scene = renderers._scene(model, view)
    ids = [b.element["id"] for b in scene.boxes if b.element]
    assert len(set(ids)) < len(ids)  # panels repeat elements
    text = renderers.render_markdown(model, view, scene=scene)
    assert len(_table(text, "Elements")) == len(set(ids))
    twice = deepcopy(scene)
    card = next(b for b in twice.boxes if b.element and b.role != "frame")
    copy = deepcopy(card)
    copy.id += "--called"
    copy.element |= {"id": card.element["id"] + "--called", "element_id": card.element["id"], "shown_twice": True}
    twice.boxes.append(copy)
    assert len(_table(renderers.render_markdown(model, view, scene=twice), "Elements")) == len(set(ids))


def test_merged_arrows_list_each_flow_with_its_own_claim(plan):
    plan = deepcopy(plan)
    flow = plan["flows"][0]
    plan["flows"].append({**flow, "description": "Asks again", "status": "inferred"})
    model, _ = compile_plan(plan)
    rows = _table(renderers.render_markdown(model, _view(model, "container")), "Flows")
    status = {row[2].removeprefix("1. "): row[4] for row in rows}
    assert status["Asks again"] == "inferred"
    assert status[flow["description"]] == flow.get("status", "")


def test_deployment_markdown_says_where_each_part_runs():
    from test_deployment_views import production

    model = production()
    view = {"type": "deployment", "environment": "production"}
    scene = renderers._scene(model, view)
    rows = _table(renderers.render_markdown(model, view, scene=scene), "Elements")
    boxes = {b.id: b for b in scene.boxes}
    assert [(row[0], row[2]) for row in rows] == [
        (b.element["name"], boxes[b.parent_id].element["name"] if b.parent_id else "") for b in scene.boxes
    ]


def test_markdown_shows_names_as_text_and_redacts(model):
    assert markdown_text("~~~a|b `c` <img src=x> [d](e) __f__\n# g") == (
        "\\~\\~\\~a&#124;b \\`c\\` \\<img src=x\\> \\[d\\](e) \\_\\_f\\_\\_ # g"
    )
    assert markdown_text(None) == ""
    element = next(e for e in model["elements"] if e["id"] == "api")
    element["name"] = "API | <b>"
    element["description"] = "Uses postgres://admin:hunter2@db/orders"
    text = renderers.render_markdown(model, _view(model, "container"))
    assert "hunter2" not in text
    assert "| API &#124; \\<b\\> | container |" in text
    assert all(len(row) == 8 for row in _table(text, "Elements"))


def test_view_without_flows_has_no_flow_table(model):
    view = _view(model, "container")
    scene = renderers._scene(model, view)
    scene.edges = []
    assert "## Flows" not in renderers.render_markdown(model, view, scene=scene)


def test_cli_publishes_markdown_on_request(inputs, tmp_path, capsys):
    output = tmp_path / "out"
    argv = ["render", "--model", str(inputs[0]), "--level", "container"]
    assert main(argv + ["--output", str(output), "--format", "markdown", "--confirm-write"]) == 0
    capsys.readouterr()
    assert [p.name for p in output.glob("0*/*")] == ["containers.md"]
    data = (output / "02-containers/containers.md").read_bytes()
    assert data.startswith(b"# ") and b"\r\n" not in data
    assert main(argv + ["--output", str(tmp_path / "default"), "--dry-run"]) == 0
    assert "02-containers/containers.md" not in json.loads(capsys.readouterr().out)["files"]


def test_scenario_markdown(model, inputs, tmp_path, capsys):
    scenario = {
        "schema_version": "architecture-scenario/v1",
        "name": "Order submission",
        "participants": ["customer", "api"],
        "steps": [
            {"from": "customer", "to": "api", "description": "Submit order"},
            {
                "type": "alt",
                "condition": "valid",
                "steps": [{"from": "api", "to": "customer", "type": "response", "description": "Accepted"}],
                "branches": [{"condition": "invalid", "steps": [
                    {"type": "loop", "condition": "each error", "steps": [
                        {"from": "api", "to": "customer", "type": "response", "description": "Rejected"}]}]}],
            },
        ],
    }
    text = scenario_markdown(scenario, model)
    assert text.startswith("# Order submission\n")
    assert f"```mermaid\n{scenario_mermaid(scenario, model)}```\n" in text
    customer, api = (next(e["name"] for e in model["elements"] if e["id"] == i) for i in ("customer", "api"))
    assert _table(text, "Messages") == [
        ["1", customer, api, "Submit order", "message", ""],
        ["2", api, customer, "Accepted", "response", "alt: valid"],
        ["3", api, customer, "Rejected", "response", "alt: invalid; loop: each error"],
    ]
    path = tmp_path / "scenario.json"
    path.write_text(json.dumps(scenario), encoding="utf-8")
    output = tmp_path / "scenario"
    argv = ["scenario-render", "--model", str(inputs[0]), "--scenario", str(path), "--output", str(output)]
    assert main(argv + ["--format", "markdown", "--confirm-write"]) == 0
    capsys.readouterr()
    assert (output / "scenario.md").read_text(encoding="utf-8") == text


def _zones(model):
    view = {"type": "deployment", "environment": "production"}
    scene = renderers._scene(model, view, look=Look(expand_zones=True))
    return view, scene


def test_parts_with_one_name_say_where_they_run():
    """Two instances of one element, each in the same-named subnet of its own zone."""
    from test_deployment_views import production

    model = production()
    view, scene = _zones(model)
    boxes = {b.id: b for b in scene.boxes}
    cards = {}
    for box in scene.boxes:
        if box.role != "frame":
            cards.setdefault(box.element["name"], []).append(box)
    twins = next(found for found in cards.values() if len(found) > 1)
    for box in twins:  # the subnets share a name, so only the zones differ
        boxes[box.parent_id].element["name"] = "private"
    text = renderers.render_markdown(model, view, scene=scene)
    rows = [row for row in _table(text, "Elements") if row[0] == twins[0].element["name"]]
    assert len(rows) == len({row[2] for row in rows}) == len(twins)
    flows = [tuple(row) for row in _table(text, "Flows")]
    assert len(set(flows)) == len(flows)


def test_implied_deployment_links_cite_the_flow_they_draw():
    from test_deployment_views import production

    model = production()
    view, scene = _zones(model)
    linked = {r["id"]: r for r in model["relationships"]}
    implied = [e for e in scene.edges if e.element.get("linked_relationship_id") and not e.element.get("evidence_ids")]
    assert implied
    edge = implied[0]
    model["evidence"].append({"id": "evidence-flow", "type": "document", "reference": "flow source"})
    linked[edge.element["linked_relationship_id"]]["evidence_ids"] = ["evidence-flow"]
    scene.edges = [edge]
    assert _table(renderers.render_markdown(model, view, scene=scene), "Flows")[0][-1] == "flow source"
    edge.element["status"] = "proposed"  # a claim of its own does not borrow evidence
    assert _table(renderers.render_markdown(model, view, scene=scene), "Flows")[0][-1] == ""


def test_groups_of_different_panels_keep_their_rows(model):
    """Each view numbers its groups from 1, so two panels can both have a `group-1`."""
    view = {"type": "overview", "style": "small-multiples"}
    scene = renderers._scene(model, view)
    frames = [b for b in scene.boxes if b.role == "frame"][:2]
    for box, name in zip(frames, ("Services", "Handlers"), strict=True):
        box.element = {"id": "group-1", "name": name, "type": "group"}
    names = [row[0] for row in _table(renderers.render_markdown(model, view, scene=scene), "Elements")]
    assert {"Services", "Handlers"} <= set(names)


def test_subtitle_is_the_text_of_the_plan(plan):
    url = "https://portal.example.com/" + "accounts/registration." * 12
    plan["system"]["description"] = "See " + url
    model, _ = compile_plan(plan)
    for view in (_view(model, "context"), {"type": "overview", "style": "small-multiples"}):
        assert f"\n\nSee {url}\n\n```mermaid" in renderers.render_markdown(model, view)
