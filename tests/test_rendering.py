import json
from copy import deepcopy
from pathlib import Path
import re
import xml.etree.ElementTree as ET
import pytest
from PIL import Image
from architecture_suite import renderers
from architecture_suite.scene import build_view_scene_elk
from architecture_suite import emit
from drawio_cells import drawio_cells, label_text, unresolved
from architecture_suite.emit import render_scene_drawio, render_scene_svg
from architecture_suite.aws import service_label
from architecture_suite.layout_host import layout_graph
from architecture_suite.overview_layout import (
    build_cloud_scene,
    build_overview_scene,
    normalize_overview_styles,
)
from architecture_suite.readability import (
    DETOUR_EXCESS_PX,
    LABEL_REACH_PX,
    layout_warnings,
    readability_findings,
    score_scene,
)
from architecture_suite.safety import SafetyError
from architecture_suite.scene import Box, Edge, Scene, build_scene, scene_collisions, text_top
from architecture_suite.style import (
    Label,
    TextLine,
    box_style,
    element_label,
    line_height,
    service_caption,
    text_width,
    wrap_to_width,
)

ROOT = Path(__file__).resolve().parents[1]


def test_measured_labels_and_unicode():
    text = (
        "Long \u0627\u0644\u0639\u0631\u0628\u064a\u0629 Unicode caf\u00e9 \u6771\u4eac label with many words and "
        + "verylongidentifier" * 10
    )
    lines = wrap_to_width(text, 180)
    assert len(lines) > 3
    assert all(text_width(line) <= 180 for line in lines)
    assert "".join(lines).replace(" ", "") == text.replace(" ", "")
    assert line_height(12) >= 12
    label = Label([TextLine("text", 12)], icon="AWS-Lambda")
    # The icon sits beside the text, 10 px away.
    assert label.height == label.icon_size and label.width == label.icon_size + 10 + label.lines[0].width
    assert label.plain() == "text"
    with pytest.raises(ValueError):
        wrap_to_width("tiny", 1)
    code = element_label(
        {
            "id": "x",
            "name": "Type",
            "description": "A class",
            "type": "code",
            "members": ["+run(): Result"],
        }
    )
    assert code.icon is None and any("run()" in ln.text for ln in code.lines)


def test_all_views_geometry_and_determinism(model):
    assert normalize_overview_styles("all") == normalize_overview_styles(
        ["complete,executive", "progressive,hierarchy,small-multiples"]
    )
    with pytest.raises(ValueError):
        normalize_overview_styles([])
    with pytest.raises(ValueError):
        normalize_overview_styles("made-up")
    report = renderers.layout_report(model, ["all"])
    assert report["ok"], report
    dimensions = renderers.layout_measurements(model, ["all"])
    assert len(dimensions) == 13
    assert all(v["width"] > 400 and v["height"] > 200 for v in dimensions.values())
    for view in model["views"]:
        first = build_view_scene_elk(model, view)
        assert first.as_dict() == build_view_scene_elk(model, view).as_dict()
    hierarchy = build_overview_scene(model, "hierarchy")
    assert not hierarchy.edges
    complete = build_overview_scene(model, "complete")
    assert all(e["name"] in render_scene_svg(complete) for e in model["elements"])
    executive = build_overview_scene(model, "executive")
    assert "RequestHandler" not in render_scene_svg(executive)
    assert "Drill-down" not in render_scene_svg(executive)
    aws = build_cloud_scene(model)
    assert any(b.element.get("type") == "subnet" for b in aws.boxes if b.element)


@pytest.mark.browser
def test_empty_cycles_disconnected_long_labels_and_groups(model):
    elements = [
        {
            "id": f"n{i}",
            "name": f"Module {i}",
            "type": "code",
            "description": "Shared module",
            "members": ["+run(): Result"],
        }
        for i in range(5)
    ]
    elements[0]["name"] = "Unicode cafÃ©: " + "a long name " * 20
    relationships = [
        {
            "id": f"r{i}",
            "source_id": f"n{i}",
            "destination_id": f"n{(i + 1) % 4}",
            "description": "Calls " + "with a measured long purpose " * 3,
        }
        for i in range(4)
    ]
    scene = build_scene(
        "Cycles and disconnected modules", elements, relationships, direction="right"
    )
    assert not scene_collisions(scene)
    assert len(scene.boxes) == 5 and len(scene.edges) == 4
    empty = build_scene("Empty evidence", [], [])
    assert not scene_collisions(empty)
    assert "Empty evidence" in render_scene_svg(empty)
    for e in model["elements"]:
        if e["id"] in {"order-queue", "order-store"}:
            e["group"] = "Data"
    drop_steps(model)  # a numbered path has no group frames
    view = next(v for v in model["views"] if v["type"] == "container")
    scene = build_view_scene_elk(model, view)
    assert any(b.element.get("type") == "group" for b in scene.boxes if b.element)
    assert not scene_collisions(scene)


def drop_steps(model):
    for r in model["relationships"]:
        for item in (r, *r.get("flows", [])):
            item["description"] = item["description"].split(". ", 1)[-1]


@pytest.mark.browser
def test_group_frame_ids_stay_out_of_the_element_id_namespace(model):
    """An element whose ID matches a synthetic group ID keeps its own box and label."""
    model["elements"].append(
        {"id": "group-1", "name": "Group 1", "type": "container", "parent_id": "order-platform"}
    )
    for e in model["elements"]:
        if e["id"] in {"order-queue", "order-store"}:
            e["group"] = "Data"
    drop_steps(model)  # a numbered path has no group frames
    view = next(v for v in model["views"] if v["type"] == "container")
    view["element_ids"].append("group-1")
    scene = build_view_scene_elk(model, view)
    ids = [b.id for b in scene.boxes]
    assert len(ids) == len(set(ids))
    by_id = {b.id: b for b in scene.boxes}
    assert by_id["group-1"].label.lines[0].text == "Group 1"
    frame = next(b for b in scene.boxes if b.element and b.element.get("type") == "group")
    assert frame.label.plain() == "Data" and frame.id != "group-1"
    assert by_id["order-queue"].parent_id == frame.id


def test_collision_detection_identifies_actual_failures():
    lab = Label([TextLine("some content")])
    parent = Box("p", "frame", 40, 100, 300, 240, lab)
    a = Box("a", "card", 60, 150, 140, 80, lab, "p")
    b = Box("b", "card", 130, 170, 140, 80, lab, "p")
    outside = Box("o", "card", 690, 40, 60, 10, lab, "p")
    label = Box("l", "edge-label", 130, 170, 40, 10, lab)
    edges = [
        Edge("e", "a", "o", [(50, 200), (400, 200)], label),
        Edge("f", "o", "a", [(150, 120), (150, 300)], deepcopy(label)),
    ]
    scene = Scene("Bad", 700, 500, [parent, a, b, outside], edges, ["Bad"], content_top=100, key_y=450)
    codes = {f["code"] for f in scene_collisions(scene)}
    assert {
        "page-bounds",
        "label-bounds",
        "containment",
        "box-overlap",
        "edge-label-bounds",
        "edge-label-overlap",
        "edge-through-card",
    } <= codes
    assert score_scene(scene)["crossings"] == 1
    scene.boxes *= 10
    scene.width = 5000
    assert len(score_scene(scene)["advisories"]) == 2


def test_shared_tracks_and_readability_gates():
    label = Label([TextLine("edge")])
    a = Box("a", "card", 0, 100, 100, 100, label)
    b = Box("b", "card", 300, 100, 100, 100, label)
    middle = Box("label", "edge-label", 150, 120, 50, 20, label)
    edges = [
        Edge("first", "a", "b", [(100, 130), (300, 130)], middle),
        Edge("second", "a", "b", [(100, 130), (300, 130)]),
    ]
    scene = Scene("tracks", 500, 400, [a, b], edges, ["tracks"], content_top=100, key_y=350)
    codes = {f["code"] for f in scene_collisions(scene)}
    assert {"edge-shared-track", "edge-through-label"} <= codes
    assert not readability_findings(scene)
    # A deliberately wandering route with seven bends and little direct progress.
    points = [
        (100, 130),
        (2000, 130),
        (2000, 600),
        (0, 600),
        (0, 700),
        (2000, 700),
        (2000, 140),
        (200, 140),
        (200, 130),
    ]
    scene.edges = [Edge("wander", "a", "b", points)]
    scene.height = 10000
    codes = {f["code"] for f in readability_findings(scene)}
    assert {"readability-bends", "readability-aspect", "readability-detour"} <= codes
    scene.width = scene.height = 1000
    scene.edges = [
        Edge(f"v{i}", "a", "b", [(i * 10, 0), (i * 10, 500)]) for i in range(5)
    ] + [
        Edge(f"h{i}", "a", "b", [(-5, i * 10 + 5), (100, i * 10 + 5)]) for i in range(5)
    ]
    assert any(
        f["code"] == "readability-crossings" for f in readability_findings(scene)
    )


def _warning_codes(scene):
    return {(w["code"], w["elements"][0]) for w in layout_warnings(scene)}


def test_layout_warnings_for_long_detours_and_far_labels():
    label = Label([TextLine("edge")])
    a = Box("a", "card", 0, 0, 100, 100, label)
    b = Box("b", "card", 300, 0, 100, 100, label)
    scene = Scene("warn", 3000, 3000, [a, b], [], ["warn"], content_top=100, key_y=2900)

    def u_turn(depth):
        # Down from a, across, up into b: the route exceeds the direct 200 px by 2 * depth.
        return [(50, 100), (50, 100 + depth), (350, 100 + depth), (350, 100)]

    over = DETOUR_EXCESS_PX // 2 + 1
    scene.edges = [Edge("over", "a", "b", u_turn(over))]
    assert _warning_codes(scene) == {("readability-long-detour", "over")}
    assert score_scene(scene)["detour_excess_max"] == 2 * over
    scene.edges = [Edge("under", "a", "b", u_turn(DETOUR_EXCESS_PX // 2 - 1))]
    assert not layout_warnings(scene)
    scene.edges = [Edge("loop", "a", "a", u_turn(2000))]
    assert not layout_warnings(scene)

    def labelled(ident, y):
        # A label centred y px straight below the gap between a and b.
        return Edge(ident, "a", "b", u_turn(10), Box(ident, "edge-label", 190, y - 10, 20, 20, label))

    scene.edges = [labelled("far", 100 + LABEL_REACH_PX + 100)]
    assert _warning_codes(scene) == {("readability-label-reach", "far")}
    scene.edges = [labelled("near", 100 + LABEL_REACH_PX - 200)]
    assert not layout_warnings(scene)
    # Warnings never make the layout report fail: a scene with no findings, whose one arrow
    # dips 900 px below its boxes with the label on the bottom segment, warns and stays ok.
    a = Box("a", "card", 100, 200, 100, 100, label)
    # 1,050 px apart, so the 2,850 px route stays under the blocking 6x readability-detour.
    b = Box("b", "card", 1200, 200, 100, 100, label)
    dip = Edge(
        "dip",
        "a",
        "b",
        [(150, 300), (150, 1200), (1250, 1200), (1250, 300)],
        Box("dip-label", "edge-label", 680, 1190, 40, 20, label),
    )
    clean = Scene("warn", 1400, 1400, [a, b], [dip], ["warn"], content_top=100, key_y=1350)
    report = renderers._layout_report([("view", {}, clean)])
    diagram = report["diagrams"]["view"]
    assert diagram["findings"] == [] and report["ok"]
    assert {w["code"] for w in diagram["warnings"]} == {
        "readability-long-detour",
        "readability-label-reach",
    }


def test_payments_containers_view_has_no_layout_warnings():
    from architecture_suite.cli import _selected_model
    from architecture_suite.plan import compile_plan, parse_plan_document

    plan = parse_plan_document(
        (ROOT / "examples/payments/plans/aws-architecture-plan.md").read_text(encoding="utf-8")
    )
    model = _selected_model(compile_plan(plan)[0], "container", ())
    report = renderers.layout_report(model, (), "container")
    assert report["ok"]
    warnings = report["diagrams"]["02-containers/containers"]["warnings"]
    # Callers and called systems have lanes of their own, so no arrow goes around the page.
    assert warnings == []


@pytest.mark.browser
def test_dense_relationships_remain_in_scene():
    elements = [
        {
            "id": f"n{i}",
            "name": f"Node {i}",
            "type": "container",
            "description": "Dense fixture",
        }
        for i in range(8)
    ]
    relationships = [
        {
            "id": f"r{i}-{j}",
            "source_id": f"n{i}",
            "destination_id": f"n{j}",
            "description": f"Depends {i} to {j}",
        }
        for i in range(8)
        for j in range(i + 1, 8)
    ]
    scene = build_scene("Dense", elements, relationships)
    assert len(scene.boxes) == 8 and len(scene.edges) == 28
    assert all(edge.label and len(edge.points) >= 2 for edge in scene.edges)
    assert (
        len(ET.fromstring(render_scene_drawio(scene)).findall(".//mxCell[@edge='1']"))
        == 28
    )


def test_all_generated_formats_are_valid():
    samples = ROOT / "examples/starter-systems"
    assert len(list(samples.rglob("*.png"))) == 29
    for path in samples.rglob("*"):
        if path.suffix in {".svg", ".drawio"}:
            root = ET.fromstring(path.read_text(encoding="utf-8"))
            assert root.tag.endswith("svg") or root.tag == "mxfile"
            for element in root.iter():
                for key, value in element.attrib.items():
                    if key.endswith("href"):
                        assert value.startswith(("data:", "#"))
        if path.suffix == ".png":
            assert renderers.validate_png(path)


def test_export_xml_and_shared_geometry(model):
    view = model["views"][1]
    scene = build_view_scene_elk(model, view)
    svg = renderers.render_svg(model, view)
    svg_root = ET.fromstring(svg)
    drawio = render_scene_drawio(scene)
    drawio_root = ET.fromstring(drawio)
    assert svg == render_scene_svg(scene)
    cells = drawio_cells(drawio)
    for box in scene.boxes:
        xml = next(e for e in svg_root.iter() if e.get("id") == "box-" + box.id)
        assert float(xml.get("x")) == box.x and float(xml.get("height")) == box.height
        # Cells keep the scene's ids, which are the model's element ids.
        cell = cells[box.id][1].find("mxGeometry")
        parent = next((b for b in scene.boxes if b.id == box.parent_id), None)
        assert float(cell.get("x")) == box.x - (parent.x if parent else 0)
    # Every referenced SVG resource is internal, and every AWS image is embedded.
    for e in svg_root.iter():
        for key, value in e.attrib.items():
            if key.endswith("href"):
                assert value.startswith("data:") or value.startswith("#")
    assert "data:image/svg+xml;base64," in svg
    assert not re.search(r'(?:src|href)="https?://', svg)
    assert "image=data:image/svg+xml," in drawio
    assert drawio_root.find(".//mxCell[@id='_layer']").get("parent") == "_root"
    for edge in scene.edges:
        cell = cells[edge.id][1]
        assert (cell.get("source"), cell.get("target")) == (edge.source_id, edge.destination_id)
    source = renderers.render_mermaid(model, view)
    # Front matter carries the view title, then the schema header.
    header = f"---\ntitle: {json.dumps(scene.title, ensure_ascii=False)}\n---\n%% Architecture Suite"
    assert source.startswith(header) and "«" not in source


def test_drawio_labels_belong_to_their_boxes_and_edges(model):
    """Moving a box in draw.io moves its text and the labels of its arrows."""
    view = next(v for v in model["views"] if v["type"] == "container")
    scene = build_view_scene_elk(model, view)
    assert any(edge.label for edge in scene.edges)
    cells = drawio_cells(render_scene_drawio(scene))
    for box in scene.boxes:
        data, cell = cells[box.id]
        # The label shows the same words as the SVG; draw.io wraps them in the box.
        assert label_text(data) == " ".join(ln.text for ln in box.label.lines)
        assert unresolved(data) == set()
        assert "html=1;" in cell.get("style")
    # The only page-level text is the title and the legend: frames hold their own titles.
    loose = {
        i for i, (_, c) in cells.items() if c.get("parent") == "_layer" and c.get("vertex") == "1"
    } - {b.id for b in scene.boxes}
    assert "_title" in loose and loose == {"_title", "_key"}
    for edge in scene.edges:
        data, cell = cells[edge.id]
        if not edge.label:
            assert data["label"] == ""
            continue
        assert label_text(data) == " ".join(ln.text for ln in edge.label.label.lines)
        assert f"labelBackgroundColor={emit._backdrop(scene, edge.label)};" in cell.get("style")
        offset = cell.find("mxGeometry/mxPoint[@as='offset']")
        mx, my = emit._midpoint(edge.points)
        b = edge.label
        cx, cy = mx + float(offset.get("x")), my + float(offset.get("y"))
        assert cx == pytest.approx(b.x + b.width / 2) and cy == pytest.approx(b.y + b.height / 2)


def test_drawio_label_insets_and_blank_lines(model):
    """Cylinder text starts at the SVG inset, and a blank line keeps its height."""
    view = next(v for v in model["views"] if v["type"] == "container")
    scene = build_view_scene_elk(model, view)
    cells = drawio_cells(render_scene_drawio(scene))
    cylinders = [b for b in scene.boxes if box_style(b)[0] == "cylinder"]
    assert cylinders
    for box in cylinders:
        style = cells[box.id][1].get("style")
        # boundedLbl would add twice the cap height on top of spacingTop.
        assert "boundedLbl" not in style
        assert f"spacingTop={text_top(box)};" in style
    blank = TextLine("", 13)
    assert f"min-height:{blank.height}px" in emit._html_lines([blank])


def test_drawio_midpoint_is_halfway_along_the_path():
    assert emit._midpoint([(0, 0), (10, 0), (10, 30)]) == (10, 10)
    assert emit._midpoint([(0, 0), (0, 0), (8, 0)]) == (4, 0)
    assert emit._midpoint([(5, 5)]) == (5, 5)


@pytest.mark.browser
def test_unicode_visual_text_bounds():
    element = {
        "id": "unicode",
        "name": "caf\u00e9 \u6771\u4eac \u0627\u0644\u0639\u0631\u0628\u064a\u0629 "
        * 4,
        "type": "container",
        "description": "Unicode responsibilities \u03b1\u03b2\u03b3",
    }
    scene = build_scene("Unicode", [element], [])
    box = scene.boxes[0]
    with renderers.browser_page() as page:
        page.set_content(render_scene_svg(scene))
        page.evaluate("document.fonts.ready")
        widths = page.locator("svg text").evaluate_all(
            "nodes => nodes.map(n => n.getBBox().width)"
        )
        assert all(width <= box.width - 20 for width in widths[1:-4])


@pytest.mark.browser
def test_missing_chromium_failure(tmp_path, monkeypatch):
    monkeypatch.setenv("PLAYWRIGHT_BROWSERS_PATH", str(tmp_path / "missing-browser"))
    monkeypatch.setenv("ARCHITECTURE_SUITE_BROWSER", "playwright")  # no installed-Chrome fallback
    assert renderers.find_browser() is None
    with pytest.raises(SafetyError, match="Chromium"):
        with renderers.browser_page():
            pass


@pytest.mark.browser
def test_png_offline_and_blank_detection(tmp_path, model):
    view = model["views"][0]
    scene = build_view_scene_elk(model, view)
    output = tmp_path / "context.png"
    renderers.render_svg_png(render_scene_svg(scene), output, scene.width, scene.height)
    assert renderers.validate_png(output) == (int(scene.width), int(scene.height))
    Image.new("RGB", (100, 100), "white").save(tmp_path / "blank.png")
    with pytest.raises(SafetyError, match="blank"):
        renderers.validate_png(tmp_path / "blank.png")
    Image.new("RGB", (2, 2), "black").save(tmp_path / "tiny.png")
    with pytest.raises(SafetyError):
        renderers.validate_png(tmp_path / "tiny.png")
    with pytest.raises(SafetyError):
        renderers.render_svg_png("<svg/>", output, 6001, 100)


@pytest.mark.browser
@pytest.mark.slow
def test_export_write_and_failure_gate(model, tmp_path, monkeypatch):
    assert renderers.normalize_artifact_level() == "all"
    with pytest.raises(ValueError):
        renderers.normalize_artifact_level("dynamic")
    with pytest.raises(ValueError):
        renderers.expected_artifact_paths(model, {"pdf"})
    for level in renderers.ARTIFACT_LEVELS:
        assert renderers.expected_artifact_paths(
            model, {"mermaid"}, ["executive"], level
        )
    result = renderers.write_rendered_artifacts(
        model, tmp_path, {"mermaid", "svg", "drawio", "png"}, ["executive"], "system"
    )
    assert not result
    assert len(list(tmp_path.rglob("*.*"))) == 4
    monkeypatch.setattr(
        renderers, "_layout_report", lambda *a, **kw: {"ok": False, "diagrams": {}}
    )
    with pytest.raises(SafetyError):
        renderers.write_rendered_artifacts(
            model, tmp_path, {"mermaid"}, level="container"
        )
    renderers.write_rendered_artifacts(
        model, tmp_path, {"mermaid"}, level="container", allow_layout_findings=True
    )


def test_elk_missing_dependency_and_corruption(monkeypatch, tmp_path):
    from architecture_suite import layout_host

    monkeypatch.setattr(layout_host.shutil, "which", lambda n: None)
    monkeypatch.setenv("ARCHITECTURE_SUITE_LAYOUT_HOST", "node")
    with pytest.raises(SafetyError, match="Node"):
        layout_graph({"id": "root"})
    monkeypatch.setattr(layout_host, "ASSETS", tmp_path)
    (tmp_path / "elk.bundled.js").write_text("corrupt")
    with pytest.raises(SafetyError, match="checksum"):
        layout_graph({"id": "root"})


@pytest.mark.browser
@pytest.mark.slow
def test_parse_and_render_every_mermaid_example_offline(tmp_path):
    files = sorted((ROOT / "examples").rglob("*.mmd"))
    assert len(files) >= 40
    # Pinned primary Mermaid implementation, in the same local Chromium used for PNGs.
    script = ROOT / "node_modules/mermaid/dist/mermaid.min.js"
    with renderers.browser_page() as page:
        requests = []
        page.on("request", lambda request: requests.append(request.url))
        page.set_content("<html><body></body></html>")
        page.add_script_tag(path=str(script))
        page.evaluate(
            "mermaid.initialize({startOnLoad:false,securityLevel:'strict',fontFamily:'Arial'})"
        )
        for index, path in enumerate(files):
            source = path.read_text(encoding="utf-8")
            result = page.evaluate(
                "async ({source,id})=>{await mermaid.parse(source); const r=await mermaid.render(id,source); const el=document.createElement('div');el.innerHTML=r.svg;return new XMLSerializer().serializeToString(el.querySelector('svg'))}",
                {"source": source, "id": f"m{index}"},
            )
            assert ET.fromstring(result).tag.endswith("svg"), path
            (tmp_path / f"{index}.svg").write_text(result, encoding="utf-8")
        assert not [r for r in requests if r.startswith("http")]


@pytest.mark.browser
def test_reserved_renderer_names_do_not_collide():
    elements = [
        {
            "id": ident,
            "name": ident,
            "type": "container",
            "description": "Reserved-name regression",
        }
        for ident in ("root", "arrow", "title", "key", "0", "1")
    ]
    scene = build_scene("Reserved IDs", elements, [])
    assert len(scene.boxes) == 6
    for content in (render_scene_svg(scene), render_scene_drawio(scene)):
        ids = [e.get("id") for e in ET.fromstring(content).iter() if e.get("id")]
        assert len(ids) == len(set(ids))


@pytest.mark.browser
@pytest.mark.slow
def test_claim_status_cues_in_every_format(plan):
    from architecture_suite.overview_layout import build_cloud_scene
    from architecture_suite.plan import compile_plan
    from architecture_suite.report import render_architecture_report
    from architecture_suite.style import claim_cue

    assert claim_cue({}) == claim_cue({"status": "observed"}) == ""
    assert claim_cue({"status": "proposed"}) == "Planned"
    plain, _ = compile_plan(plan)
    container_view = next(v for v in plain["views"] if v["type"] == "container")
    baseline = {
        "svg": renderers.render_svg(plain, container_view),
        "drawio": render_scene_drawio(build_view_scene_elk(plain, container_view)),
        "mmd": renderers.render_mermaid(plain, container_view),
    }
    assert "## Claim status" not in render_architecture_report(plain)
    # Explicitly observed claims render exactly like unannotated ones.
    observed = deepcopy(plan)
    for item in observed["containers"] + observed["flows"]:
        item["status"] = "observed"
    model, _ = compile_plan(observed)
    assert renderers.render_svg(model, container_view) == baseline["svg"]
    assert renderers.render_mermaid(model, container_view) == baseline["mmd"]

    claimed = deepcopy(plan)
    claimed["containers"][2]["status"] = "proposed"
    target = claimed["containers"][2]["name"]
    index = next(
        i for i, f in enumerate(claimed["flows"]) if target in (f["from"], f["to"])
    )
    claimed["flows"][index]["status"] = "inferred"
    model, _ = compile_plan(claimed)
    ident = next(e["id"] for e in model["elements"] if e["name"] == target)
    svg = renderers.render_svg(model, container_view)
    assert ">Planned</text>" in svg
    assert re.search(rf'id="box-{ident}"[^>]*stroke-dasharray="4 4"', svg)
    assert re.search(r'<path id="edge-[^"]+"[^>]*stroke-dasharray="4 4"', svg)
    assert ">Not confirmed</text>" in svg  # the legend explains the dashed outline
    drawio = render_scene_drawio(build_view_scene_elk(model, container_view))
    assert drawio.count("dashPattern=4 4") >= 2 and "Not confirmed" in drawio
    mermaid = renderers.render_mermaid(model, container_view)
    assert "classDef claim stroke-dasharray:3 3" in mermaid
    assert re.search(r"^  class n\d+ claim$", mermaid, re.M)
    assert re.search(r"^  linkStyle \d+(,\d+)* stroke-dasharray:3 3$", mermaid, re.M)
    assert "Planned" in mermaid
    for scene in (
        build_overview_scene(model, "executive"),
        build_overview_scene(model, "small-multiples"),
        build_cloud_scene(model),
    ):
        assert ">Planned</text>" in render_scene_svg(scene)
    report = render_architecture_report(model)
    assert "## Claim status" in report and "- proposed: 1 elements" in report
    script = ROOT / "node_modules/mermaid/dist/mermaid.min.js"
    with renderers.browser_page() as page:
        page.set_content("<html><body></body></html>")
        page.add_script_tag(path=str(script))
        page.evaluate("mermaid.initialize({startOnLoad:false,securityLevel:'strict'})")
        assert page.evaluate("async s=>!!(await mermaid.parse(s))", mermaid)


def test_measurement_matches_embedded_font_coverage():
    import architecture_suite
    from architecture_suite.style import EMBEDDED_MAX, text_width
    from fontTools.ttLib import TTFont

    assets = Path(architecture_suite.__file__).parent / "assets"
    embedded = TTFont(assets / "font-embed.woff").getBestCmap()
    full = TTFont(assets / "font.ttf").getBestCmap()
    # Everything measured as Inter is in the embedded subset...
    assert not [hex(c) for c in full if 0x20 <= c <= EMBEDDED_MAX and c not in embedded]
    # ...and text outside it (here Cyrillic, which full Inter has) gets the fallback bound.
    assert 0x0416 in full and 0x0416 not in embedded
    assert text_width("ЖЖЖЖЖЖ", 13) >= 6 * 13 * 1.3


def test_embedded_font_covers_runtime_literals_and_stays_small(model):
    import base64
    import io
    import tokenize
    import architecture_suite
    from fontTools.ttLib import TTFont

    package = Path(architecture_suite.__file__).parent
    cmap = TTFont(package / "assets/font-embed.woff").getBestCmap()
    missing = {}
    for source in package.glob("*.py"):
        with tokenize.open(source) as handle:
            for token in tokenize.generate_tokens(handle.readline):
                if token.type == tokenize.STRING or token.type == getattr(
                    tokenize, "FSTRING_MIDDLE", -1
                ):
                    for char in token.string:
                        if ord(char) > 127 and ord(char) not in cmap:
                            missing[char] = source.name
    assert not missing
    scene = build_view_scene_elk(model, model["views"][1])
    svg = render_scene_svg(scene)
    match = re.search(r"data:font/woff;base64,([A-Za-z0-9+/=]+)", svg)
    assert match
    assert len(match.group(1)) < 80 * 1024
    assert TTFont(io.BytesIO(base64.b64decode(match.group(1))))


def test_overview_shows_each_flow_once_across_coarse_and_fine_arrows(plan):
    from architecture_suite.overview_layout import overview_data
    from architecture_suite.plan import compile_plan

    # "Submits request" also folds into Customer -> API; its finer arrow is drawn instead.
    plan["flows"].append(
        {"from": "Customer", "to": "API", "description": "Opens portal", "evidence": "x"}
    )
    model, _ = compile_plan(plan)
    for style in ("progressive", "complete"):
        relationships = overview_data(model, style)[1]
        flow_ids = [f for r in relationships for f in r["flow_ids"]]
        assert len(flow_ids) == len(set(flow_ids))
        descriptions = [
            d for r in relationships for d in r["description"].split("; ")
        ]
        assert descriptions.count("1. Submits request") == 1
        assert descriptions.count("Opens portal") == 1
        scene = build_overview_scene(model, style)
        labels = [
            " ".join(line.text for line in e.label.label.lines)
            for e in scene.edges
            if e.label
        ]
        assert sum("Submits request" in text for text in labels) == 1
        assert sum("Opens portal" in text for text in labels) == 1


def _small_multiples_model(model):
    # An element called `title` once collided with the panel title box (`panel-0-title`).
    return json.loads(json.dumps(model).replace('"api"', '"title"'))


def test_small_multiples_scene_ids_stay_unique(model):
    scene = build_overview_scene(_small_multiples_model(model), "small-multiples")
    ids = [b.id for b in scene.boxes]
    assert len(ids) == len(set(ids))


def test_small_multiples_mermaid_has_one_subgraph_per_panel(model):
    model = _small_multiples_model(model)
    view = {"type": "overview", "style": "small-multiples"}
    lines = renderers.render_mermaid(model, view).splitlines()
    panels = [i for i, line in enumerate(lines) if line.startswith("  subgraph panel_")]
    assert len(panels) == len(model["views"])
    inside, depth = set(), 0
    for index, line in enumerate(lines):
        text = line.strip()
        depth += text.startswith("subgraph ") - (text == "end")
        node = re.match(r"(n\d+)[\[(]", text)
        if node and depth:
            inside.add(node.group(1))
        elif node:
            pytest.fail("node outside its panel: " + text)
    scene = build_overview_scene(model, "small-multiples")
    assert len(inside) == len([b for b in scene.boxes if b.role not in {"panel-title", "frame"}])


def test_small_multiples_plantuml_has_one_container_per_panel(model):
    model = _small_multiples_model(model)
    view = {"type": "overview", "style": "small-multiples"}
    lines = renderers.render_plantuml(model, view).splitlines()
    panels = [line for line in lines if re.match(r'rectangle ".+" as panel_\d+ \{$', line)]
    assert len(panels) == len(model["views"])
    depth, outside = 0, []
    for line in lines:
        if re.match(r"\s*(Container|Component|Person|System)\w*\(n\d+,", line) and not depth:
            outside.append(line)
        depth += line.rstrip().endswith("{") - (line.strip() == "}")
    assert not outside


def test_overview_keeps_a_stored_arrow_whose_flow_details_are_incomplete(plan):
    from architecture_suite.overview_layout import overview_data
    from architecture_suite.plan import compile_plan

    # Two flows share Customer -> API; only one of them keeps its details.
    plan["flows"].append(
        {"from": "Customer", "to": "API", "description": "Opens portal", "evidence": "x"}
    )
    plan["flows"].append(
        {"from": "Customer", "to": "API", "description": "Views orders", "evidence": "x"}
    )
    model, _ = compile_plan(plan)
    for r in model["relationships"]:
        if len(r.get("flows") or []) > 1:
            r["flows"] = [f for f in r["flows"] if f["description"] == "Opens portal"]
    descriptions = [
        d for r in overview_data(model, "complete")[1] for d in r["description"].split("; ")
    ]
    assert "Opens portal" in descriptions and "Views orders" in descriptions


def test_feedback_routing_is_taken_when_it_removes_a_crossing():
    # LY-TUNE: the Event Bus return arrow crossed the Location Cache route until
    # choose_scene tried cycle-closing edges routed around the nodes.
    from architecture_suite.cli import _selected_model
    from architecture_suite.plan import compile_plan, parse_plan_document

    plan = parse_plan_document(
        (ROOT / "examples/ride-dispatch/plans/architecture-plan.md").read_text(encoding="utf-8")
    )
    model = _selected_model(compile_plan(plan)[0], "component", ())
    view = renderers.layout_report(model, (), "component")["diagrams"][
        "03-components/component-dispatch-service"
    ]
    assert (view["crossings"], view["warnings"], view["findings"]) == (0, [], [])


def _pick(baseline, *trials):
    """preferred_scene over stub layouts: (collisions, findings, warnings, crossings, score),
    and how far names are below the readable size when that is not 0."""
    from architecture_suite.scene import preferred_scene

    def measure(layout):
        keys = ("collisions", "findings", "warnings", "crossings", "score", "too_small")
        return dict(zip(keys, (*layout, 0)))

    return preferred_scene(baseline, list(trials), measure)


def test_a_trial_never_adds_crossings_to_the_baseline():
    # MS13-A1: a label retry with fewer warnings but more crossings than the old winner.
    assert _pick((0, 0, 1, 1, 220), (0, 0, 0, 2, 215)) == (0, 0, 1, 1, 220)


def test_a_trial_never_makes_names_unreadable():
    # A 5,400 px wide page without a detour is worse than one that fits the screen with one.
    assert _pick((0, 0, 1, 7, 800), (0, 0, 0, 7, 1400, 4)) == (0, 0, 1, 7, 800)


def test_a_trial_never_trades_a_finding_for_a_collision():
    # MS13-A2: the blocking total ties, but an arrow now runs through a card.
    assert _pick((0, 1, 2, 0, 10), (1, 0, 1, 0, 10)) == (0, 1, 2, 0, 10)


def test_eligible_trials_are_ranked_not_taken_in_order():
    # MS13-A3: fewer warnings win over the earlier trial, and TAIL does not shadow HEAD.
    assert _pick((0, 0, 3, 3, 10), (0, 0, 2, 0, 10), (0, 0, 0, 2, 10)) == (0, 0, 0, 2, 10)
    assert _pick((0, 0, 2, 4, 10), (0, 0, 1, 4, 10), (0, 0, 1, 3, 10)) == (0, 0, 1, 3, 10)


def test_a_trial_must_improve_something():
    assert _pick((0, 0, 1, 1, 50), (0, 0, 1, 1, 10)) == (0, 0, 1, 1, 50)


def test_service_caption_names_the_product_under_the_icon():
    """Every provider icon is captioned with its product name (Microsoft's icon terms ask
    for it on Azure; the suite does it for every cloud), once, under the element name."""
    def label(**extra):
        return element_label({"name": "Store", "type": "container", **extra})

    for service, caption in (
        ("Amazon-Aurora", "Amazon Aurora"),
        ("Res_Elastic-Load-Balancing_Application-Load-Balancer_48",
         "Elastic Load Balancing Application Load Balancer"),
        ("GCP-Cloud-SQL", "Cloud SQL"),
        ("Azure-Cosmos-DB", "Azure Cosmos DB"),
    ):
        assert service_label(service) == caption
        lines = label(cloud={"service": service}).lines
        assert lines[0].text == "Store" and " ".join(ln.text for ln in lines[1:]) == caption
        assert lines[0].font > lines[1].font and lines[0].bold
    assert service_label("Unknown-Service_32") == "Unknown Service"
    # No caption without a service, or when the name already says it. A technology that says
    # the same gives way to the product name.
    assert [ln.text for ln in label().lines] == ["Store"]
    assert service_caption({"name": "Amazon Aurora cluster", "cloud": {"service": "Amazon-Aurora"}}) == ""
    same = label(technology="amazon aurora", cloud={"service": "Amazon-Aurora"})
    assert [ln.text for ln in same.lines] == ["Store", "Amazon Aurora"]
    # A missing optional icon keeps its caption, beside the suite's own glyph.
    missing = label(cloud={"service": "GCP-Cloud-SQL", "icon": False})
    assert missing.icon.startswith("Suite-") and missing.lines[1].text == "Cloud SQL"


def test_service_name_reaches_systems_and_editable_data_when_the_caption_is_left_out(model):
    """PlantUML's Person and System macros take no technology, so the product leads the
    description; Draw.io and Visio keep the product as data too."""
    model = deepcopy(model)
    provider = next(e for e in model["elements"] if e["id"] == "payment-provider")
    provider["cloud"] = {"provider": "azure", "service": "Azure-Cosmos-DB"}
    context = next(v for v in model["views"] if v["type"] == "context")
    line = next(
        ln for ln in renderers.render_plantuml(model, context).splitlines()
        if ln.startswith("System_Ext(")
    )
    assert "Azure Cosmos DB" in line
    container = next(e for e in model["elements"] if e["type"] == "container")
    container["cloud"] = {"provider": "azure", "service": "Azure-Cosmos-DB"}
    container["technology"] = "Azure Cosmos DB for NoSQL"
    view = next(v for v in model["views"] if v["type"] == "container")
    scene = build_view_scene_elk(model, view)
    box = next(b for b in scene.boxes if b.id == container["id"])
    assert [ln.text for ln in box.label.lines].count("Azure Cosmos DB") == 1  # said once
    data, _ = drawio_cells(render_scene_drawio(scene))[box.id]
    assert data["c4Service"] == "Azure Cosmos DB" and "%c4Technology%" not in data["label"]
    from test_visio import _data, _page, _shapes

    rows = _data(_shapes(_page(emit.render_scene_vsdx(scene)))[box.id])
    assert rows["CloudService"] == "Azure Cosmos DB"
