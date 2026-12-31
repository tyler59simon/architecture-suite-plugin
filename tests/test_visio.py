import io
import json
import math
import zipfile
import xml.etree.ElementTree as ET
from copy import deepcopy

import pytest
from PIL import Image

from architecture_suite import emit, renderers
from architecture_suite.cli import main
from architecture_suite.emit import render_scene_vsdx
from architecture_suite.plan import compile_plan
from architecture_suite.style import box_style, service_name

NS = {"v": "http://schemas.microsoft.com/office/visio/2012/main"}


def _package(data: bytes) -> dict:
    with zipfile.ZipFile(io.BytesIO(data)) as package:
        return {name: package.read(name) for name in package.namelist()}


def _page(data: bytes) -> ET.Element:
    return ET.fromstring(_package(data)["visio/pages/page1.xml"])


def _cells(shape) -> dict:
    return {c.get("N"): c.get("V") for c in shape.findall("v:Cell", NS)}


def _shapes(page) -> dict:
    """Shapes by name: a shape is named by its scene id (the model id)."""
    return {s.get("NameU"): s for s in page.findall("v:Shapes/v:Shape", NS) if s.get("NameU")}


def _container_scene(model):
    view = next(v for v in model["views"] if v["type"] == "container")
    return renderers._scene(model, view)


@pytest.mark.browser
def test_vsdx_package_shapes_geometry_and_glue(model):
    scene = _container_scene(model)
    data = renderers.scene_vsdx(scene)
    assert data == renderers.scene_vsdx(scene)  # byte-identical across runs
    parts = _package(data)
    for name in (
        "[Content_Types].xml",
        "_rels/.rels",
        "docProps/core.xml",
        "docProps/app.xml",
        "visio/document.xml",
        "visio/_rels/document.xml.rels",
        "visio/pages/pages.xml",
        "visio/pages/_rels/pages.xml.rels",
        "visio/pages/page1.xml",
    ):
        assert name in parts
    for name, value in parts.items():
        if name.endswith((".xml", ".rels")):
            ET.fromstring(value)
    types = parts["[Content_Types].xml"].decode()
    assert "application/vnd.ms-visio.drawing.main+xml" in types
    assert "application/vnd.ms-visio.page+xml" in types

    page = _page(data)
    boxes = edges = _shapes(page)
    assert set(boxes) == {b.id for b in scene.boxes} | {
        e.id for e in scene.edges if e.points
    } | {f"{e.id}-step" for e in scene.edges if e.steps} | {
        n for n in boxes if n in {"Title", "Subtitle"} or n.startswith("Legend: ")
    }
    assert "Title" in boxes and any(n.startswith("Legend: ") for n in boxes)
    ids = {s.get("NameU"): s.get("ID") for s in page.findall("v:Shapes/v:Shape", NS)}
    connects = {
        (c.get("FromSheet"), c.get("FromCell")): c.get("ToSheet")
        for c in page.findall("v:Connects/v:Connect", NS)
    }
    for edge in scene.edges:
        sheet = ids[edge.id]
        assert connects[(sheet, "BeginX")] == ids[edge.source_id]
        assert connects[(sheet, "EndX")] == ids[edge.destination_id]
        cells = _cells(edges[edge.id])
        assert float(cells["BeginX"]) == pytest.approx(edge.points[0][0] / 96, abs=1e-5)
        assert float(cells["EndY"]) == pytest.approx(
            (scene.height - edge.points[-1][1]) / 96, abs=1e-5
        )

    box = next(b for b in scene.boxes if b.role != "frame")
    cells = _cells(boxes[box.id])
    # Visio's y axis points up from the bottom of the page.
    assert float(cells["PinX"]) == pytest.approx((box.x + box.width / 2) / 96, abs=1e-5)
    assert float(cells["PinY"]) == pytest.approx(
        (scene.height - box.y - box.height / 2) / 96, abs=1e-5
    )
    assert float(cells["Width"]) == pytest.approx(box.width / 96, abs=1e-5)
    assert boxes[box.id].find("v:Text", NS) is not None
    text = "".join(boxes[box.id].find("v:Text", NS).itertext())
    assert text == box.label.plain()

    frames = [b for b in scene.boxes if b.role == "frame"]
    assert frames and all(_cells(boxes[f.id])["LinePattern"] == "1" for f in frames)
    cylinder = next(b for b in scene.boxes if box_style(b)[0] == "cylinder")
    rows = {r.get("T") for r in boxes[cylinder.id].iter(f"{{{NS['v']}}}Row")}
    assert {"EllipticalArcTo", "Ellipse"} <= rows

    pngs = [v for k, v in parts.items() if k.startswith("visio/media/")]
    icons = {b.label.icon for b in scene.boxes if b.label.icon}
    icons |= {item.icon for item in scene.legend if item.icon}
    assert icons and len(pngs) == len(icons)
    for png in pngs:
        with Image.open(io.BytesIO(png)) as image:
            assert image.format == "PNG" and min(image.size) >= 40
    assert len(page.findall(".//v:ForeignData", NS)) == sum(
        1 for b in scene.boxes if b.label.icon
    ) + sum(1 for item in scene.legend if item.icon)


def test_vsdx_arrow_labels_are_connector_text(model):
    """Moving a box in Visio moves the labels of its connectors with them."""
    scene = _container_scene(model)
    labelled = [e for e in scene.edges if e.points and e.label]
    assert labelled
    page = _page(render_scene_vsdx(scene))
    edges = _shapes(page)
    for edge in labelled:
        shape = edges[edge.id]
        assert "".join(shape.find("v:Text", NS).itertext()) == edge.label.label.plain()
        cells = _cells(shape)
        assert cells["TextBkgnd"] == emit._backdrop(scene, edge.label) and cells["TextBkgndTrans"] == "0"
        # Map the local text pin back to the page: rotate by the connector angle
        # and add its begin point.
        angle = float(cells["Angle"])
        u, v = float(cells["TxtPinX"]), float(cells["TxtPinY"])
        x = float(cells["BeginX"]) + u * math.cos(angle) - v * math.sin(angle)
        y = float(cells["BeginY"]) + u * math.sin(angle) + v * math.cos(angle)
        b = edge.label
        assert x == pytest.approx((b.x + b.width / 2) / 96, abs=1e-5)
        assert y == pytest.approx((scene.height - b.y - b.height / 2) / 96, abs=1e-5)
        assert float(cells["TxtAngle"]) == pytest.approx(-angle, abs=1e-5)
        # The formula keeps the text horizontal after a drag turns the connector.
        assert shape.find("v:Cell[@N='TxtAngle']", NS).get("F") == "-Angle"
    # No other shape carries an arrow label.
    others = [
        "".join(t.itertext())
        for s in page.findall("v:Shapes/v:Shape", NS)
        if s.get("NameU") not in {e.id for e in scene.edges}
        for t in s.findall("v:Text", NS)
    ]
    assert not {e.label.label.plain() for e in labelled} & set(others)


@pytest.mark.browser
def test_vsdx_claim_cues(plan):
    claimed = deepcopy(plan)
    claimed["containers"][2]["status"] = "proposed"
    target = claimed["containers"][2]["name"]
    index = next(
        i for i, f in enumerate(claimed["flows"]) if target in (f["from"], f["to"])
    )
    claimed["flows"][index]["status"] = "inferred"
    model, _ = compile_plan(claimed)
    ident = next(e["id"] for e in model["elements"] if e["name"] == target)
    scene = _container_scene(model)
    page = _page(renderers.scene_vsdx(scene))
    boxes = _shapes(page)
    claimed_box = next(b for b in scene.boxes if (b.element or {}).get("id") == ident)
    assert _cells(boxes[claimed_box.id])["LinePattern"] == "3"
    edges = {e.id for e in scene.edges}
    assert any(_cells(s)["LinePattern"] == "3" for n, s in _shapes(page).items() if n in edges)
    text = "".join(page.itertext())
    assert "Planned" in text and "Not confirmed" in text  # the card, and the arrow in the legend


def test_vsdx_without_icons_needs_no_browser(model, monkeypatch):
    scene = _container_scene(model)
    for box in scene.boxes:
        box.label.icon = None
    scene.legend = [item for item in scene.legend if not item.icon]
    monkeypatch.setattr(renderers, "browser_page", None)  # any browser use would fail
    parts = _package(renderers.scene_vsdx(scene))
    assert not any(name.startswith("visio/media/") for name in parts)
    assert "visio/pages/_rels/page1.xml.rels" not in parts
    assert render_scene_vsdx(scene) == renderers.scene_vsdx(scene)


def _no_browser(monkeypatch):
    def unavailable():
        raise AssertionError("an icon-free Visio export must not open a browser")

    monkeypatch.setattr(renderers, "browser_page", unavailable)


def test_cli_publishes_icon_free_visio_without_a_browser(model, tmp_path, monkeypatch, capsys):
    for element in model["elements"]:
        element.pop("cloud", None)
    source = tmp_path / "model.json"
    source.write_text(json.dumps(model), encoding="utf-8")
    _no_browser(monkeypatch)
    output = tmp_path / "out"
    argv = ["render", "--model", str(source), "--output", str(output)]
    argv += ["--format", "visio", "--level", "container", "--confirm-write"]
    assert main(argv) == 0
    capsys.readouterr()
    drawing = (output / "02-containers/containers.vsdx").read_bytes()
    shapes = _shapes(_page(drawing))
    # render passes the model's evidence references into the shape data.
    element = next(e for e in model["elements"] if e["id"] in shapes and e["evidence_ids"])
    reference = next(v["reference"] for v in model["evidence"] if v["id"] == element["evidence_ids"][0])
    assert _data(shapes[element["id"]])["Evidence"].startswith(reference)


@pytest.mark.browser
@pytest.mark.slow
def test_cli_publishes_visio_on_request(inputs, tmp_path, capsys):
    output = tmp_path / "out"
    argv = ["render", "--model", str(inputs[0]), "--output", str(output)]
    argv += ["--format", "visio", "--level", "container", "--confirm-write"]
    assert main(argv) == 0
    capsys.readouterr()
    diagrams = sorted(p.name for p in output.glob("0*/*") if p.is_file())
    assert diagrams == ["containers.vsdx"]
    drawing = (output / "02-containers/containers.vsdx").read_bytes()
    assert "visio/pages/page1.xml" in _package(drawing)
    default = ["render", "--model", str(inputs[0]), "--output", str(tmp_path / "default")]
    assert main(default + ["--level", "container", "--dry-run"]) == 0
    files = json.loads(capsys.readouterr().out)["files"]
    assert not any(f.endswith((".vsdx", ".drawio")) for f in files)


def test_scenario_render_visio(inputs, tmp_path, capsys):
    scenario = tmp_path / "scenario.json"
    scenario.write_text(
        json.dumps(
            {
                "schema_version": "architecture-scenario/v1",
                "name": "Order submission",
                "participants": ["customer", "api"],
                "steps": [{"from": "customer", "to": "api", "description": "Submit order"}],
            }
        ),
        encoding="utf-8",
    )
    output = tmp_path / "scenario"
    argv = ["scenario-render", "--model", str(inputs[0]), "--scenario", str(scenario)]
    assert main(argv + ["--output", str(output), "--format", "visio", "--confirm-write"]) == 0
    assert json.loads(capsys.readouterr().out)["files"] == [
        ".architecture-suite-manifest.json",
        "scenario.vsdx",
    ]
    assert "Submit order" in "".join(_page((output / "scenario.vsdx").read_bytes()).itertext())


def _data(shape) -> dict:
    """Shape data rows: name -> value."""
    return {
        row.get("N"): row.find("v:Cell[@N='Value']", NS).get("V")
        for row in shape.findall("v:Section[@N='Property']/v:Row", NS)
    }


def _layer_member(shape) -> str:
    return _cells(shape).get("LayerMember", "")


def test_vsdx_shapes_carry_c4_data_and_claim_layers(plan):
    claimed = deepcopy(plan)
    claimed["containers"][2]["status"] = "proposed"
    claimed["flows"][0]["status"] = "inferred"
    model, _ = compile_plan(claimed)
    scene = _container_scene(model)
    evidence = renderers.evidence_references(model)
    data = render_scene_vsdx(scene, evidence=evidence)
    assert data == render_scene_vsdx(scene, evidence=evidence)  # byte-identical across runs
    package = _package(data)
    page = ET.fromstring(package["visio/pages/page1.xml"])
    shapes = _shapes(page)
    elements = {e["id"]: e for e in model["elements"]}
    for box in scene.boxes:
        element = elements[box.id]
        rows = _data(shapes[box.id])
        assert rows["C4Name"] == element["name"] and rows["ElementId"] == element["id"]
        assert rows["Evidence"] == "; ".join(evidence[i] for i in element["evidence_ids"])
        layers = set(_layer_member(shapes[box.id]).split(";")) - {""}
        status = element.get("status")
        assert ("1" in layers) == (status == "proposed")
        assert ("3" in layers) == (box.role == "frame")
    proposed = next(e["id"] for e in model["elements"] if e.get("status") == "proposed")
    assert _data(shapes[proposed])["Status"] == "proposed"
    for edge in scene.edges:
        rows = _data(shapes[edge.id])
        assert (rows["C4Type"], rows["ElementId"]) == ("Relationship", edge.element["id"])
        assert set(rows) == {"C4Name", "C4Type", "C4Technology", "C4Description", "Status",
                             "Evidence", "ElementId"}
    assert any(_layer_member(shapes[e.id]) == "1" for e in scene.edges)
    # Visio expects a shape's cells before its sections and its text after them.
    order = {"Cell": 0, "Section": 2, "Text": 3}
    for shape in shapes.values():
        ranks = [order.get(part.tag.split("}")[1], 4) for part in shape]
        assert ranks == sorted(ranks)
    pages = ET.fromstring(package["visio/pages/pages.xml"])
    names = [c.get("V") for c in pages.findall(".//v:Section[@N='Layer']/v:Row/v:Cell[@N='Name']", NS)]
    assert names == ["Observed", "Not observed", "Infrastructure", "Frames"]


def test_vsdx_deployment_cards_name_their_element_and_infrastructure_layer():
    from test_deployment_views import production

    from architecture_suite.overview_layout import build_cloud_scene

    model = production()
    scene = build_cloud_scene(model, environment="production")
    shapes = _shapes(_page(render_scene_vsdx(scene)))
    instances = {i["id"]: i for i in model["deployment"]["instances"]}
    infrastructure = {n["id"] for n in model["deployment"]["infrastructure_nodes"]}
    for box in scene.boxes:
        rows = _data(shapes[box.id])
        if box.id in instances:
            assert rows["ElementId"] == instances[box.id]["element_id"]
        # The product of the box's service is a Shape Data row, whether or not it is printed.
        expected = "" if box.role == "frame" else service_name(box.element)
        assert rows["CloudService"] == expected
        if box.id in infrastructure:
            assert rows["C4Type"] == "Infrastructure Node"
            assert "2" in _layer_member(shapes[box.id]).split(";")


def test_vsdx_names_stay_unique():
    from architecture_suite.scene import Box, Edge, Scene
    from architecture_suite.style import Label, TextLine

    boxes = [Box(i, "card", 0, 100 + 100 * n, 200, 80, Label([TextLine(i)])) for n, i in enumerate("ab")]
    edges = [Edge("a", "a", "b", [(100, 180), (100, 200)])]
    page = _page(render_scene_vsdx(Scene("t", 400, 400, boxes, edges)))
    names = [s.get("NameU") for s in page.findall("v:Shapes/v:Shape", NS)]
    assert names == ["Title", "a", "b", "a_2"]
    # Visio compares names without case: an element called `title` is not the title.
    boxes = [Box("title", "card", 0, 100, 200, 80, Label([TextLine("t")]))]
    page = _page(render_scene_vsdx(Scene("t", 400, 400, boxes)))
    assert [s.get("NameU") for s in page.findall("v:Shapes/v:Shape", NS)] == [
        "Title", "title_2"]


def test_vsdx_icons_share_their_box_layers():
    from test_deployment_views import production

    from architecture_suite.overview_layout import build_cloud_scene

    scene = build_cloud_scene(production(), environment="production")
    iconic = [b for b in scene.boxes if b.label.icon]
    assert iconic
    icons = {b.label.icon: b"png" for b in iconic}
    page = _page(render_scene_vsdx(scene, icons))
    shapes = page.findall("v:Shapes/v:Shape", NS)
    named = {s.get("NameU"): i for i, s in enumerate(shapes)}
    members = []
    for box in iconic:
        index = named[box.id]
        icon = next(s for s in shapes[index + 1 :] if s.get("Type") == "Foreign")
        assert _layer_member(icon) == _layer_member(shapes[index])
        members.append(_layer_member(icon))
    assert "2" in members  # infrastructure icons


# The attributes that Microsoft's schema declares for each element the export writes
# (complex types under https://learn.microsoft.com/en-us/openspecs/sharepoint_protocols/ms-vsdx/fa5ffa69-44f1-425a-8cb0-79dcc5d0343b).
# The types allow no other attribute, and Visio calls a file with one corrupt. LibreOffice does not check.
STYLES = {"LineStyle", "FillStyle", "TextStyle"}
SCHEMA_ATTRIBUTES = {
    "VisioDocument": set(),
    "FaceNames": set(),
    "FaceName": {"NameU", "UnicodeRanges", "CharSets", "Panos", "Panose", "Flags"},
    "StyleSheets": set(),
    "StyleSheet": {"ID", "Name", "NameU", "IsCustomName", "IsCustomNameU"} | STYLES,
    "Pages": set(),
    "Page": {"ID", "Name", "NameU", "IsCustomName", "IsCustomNameU", "Background", "BackPage",
             "ViewScale", "ViewCenterX", "ViewCenterY", "ReviewerID", "AssociatedPage"},
    "PageSheet": {"UniqueID"} | STYLES,
    "PageContents": set(),
    "Shapes": set(),
    "Shape": {"ID", "Type", "Name", "NameU", "IsCustomName", "IsCustomNameU", "Master",
              "MasterShape", "UniqueID", "OriginalID", "Del"} | STYLES,
    "Section": {"N", "IX", "Del"},
    "Row": {"N", "LocalName", "IX", "T", "Del"},
    "Cell": {"N", "V", "U", "E", "F"},
    "Text": set(),
    "cp": {"IX"},
    "pp": {"IX"},
    "ForeignData": {"ForeignType", "ObjectType", "ShowAsIcon", "ObjectWidth", "ObjectHeight",
                    "MappingMode", "ExtentX", "ExtentY", "CompressionType", "CompressionLevel"},
    "Rel": {"{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"},
    "Connects": set(),
    "Connect": {"FromSheet", "FromCell", "FromPart", "ToSheet", "ToCell", "ToPart"},
}


def test_vsdx_writes_only_attributes_the_schema_declares(model):
    scene = _container_scene(model)
    icons = {box.label.icon: b"png" for box in scene.boxes if box.label.icon}
    seen = set()
    for name, data in _package(render_scene_vsdx(scene, icons)).items():
        if not name.startswith("visio/") or not name.endswith(".xml"):
            continue
        for part in ET.fromstring(data).iter():
            tag = part.tag.removeprefix(f"{{{NS['v']}}}")
            assert set(part.attrib) <= SCHEMA_ATTRIBUTES[tag], (name, tag)
            seen.add(tag)
    assert seen == set(SCHEMA_ATTRIBUTES)  # the drawing exercises every element
