"""Draw.io files use draw.io's C4 objects: data in attributes, labels as placeholder templates."""

from copy import deepcopy

from drawio_cells import drawio_cells, label_text, unresolved
from test_deployment_views import production

from architecture_suite.emit import render_scene_drawio
from architecture_suite.overview_layout import build_cloud_scene
from architecture_suite.renderers import _scene
from architecture_suite.scene import Box, Edge, Scene
from architecture_suite.style import Label, TextLine


def evidence_of(model):
    return {e["id"]: e["reference"] for e in model["evidence"]}


def test_elements_and_relationships_are_c4_objects(model):
    model = deepcopy(model)
    container = next(e for e in model["elements"] if e["type"] == "container")
    container["status"] = "inferred"
    view = next(v for v in model["views"] if v["type"] == "container")
    scene = _scene(model, view)
    cells = drawio_cells(render_scene_drawio(scene, evidence_of(model)))
    elements = {e["id"]: e for e in model["elements"]}
    for box in scene.boxes:
        data, _ = cells[box.id]
        element = elements[box.id]
        assert data["c4Name"] == element["name"] and data["c4Id"] == element["id"]
        assert data["c4Description"] == element.get("description", "")
        assert data["c4Type"] == {
            "person": "Person", "software_system": "Software System", "container": "Container"
        }[element["type"]] if box.role != "frame" else "SystemScopeBoundary"
        assert unresolved(data) == set()
        references = [evidence_of(model)[i] for i in element.get("evidence_ids", [])]
        assert data.get("c4Evidence", "") == "; ".join(references)
    claimed = cells[container["id"]][0]
    assert (claimed["c4Status"], claimed["tags"]) == ("inferred", "inferred")
    assert "«inferred»" in label_text(claimed)
    relationships = {r["id"]: r for r in model["relationships"]}
    for edge in scene.edges:
        data, _ = cells[edge.id]
        assert data["c4Type"] == "Relationship"
        assert data["c4Description"] == relationships[edge.id]["description"]


def test_deployment_cards_name_the_element_they_run_and_tag_infrastructure():
    model = production()
    scene = build_cloud_scene(model, environment="production")
    cells = drawio_cells(render_scene_drawio(scene))
    instances = {i["id"]: i for i in model["deployment"]["instances"]}
    infrastructure = {n["id"] for n in model["deployment"]["infrastructure_nodes"]}
    nodes = {n["id"] for n in model["deployment"]["nodes"]}
    assert instances and infrastructure
    for box in scene.boxes:
        data, _ = cells[box.id]
        if box.id in instances:
            assert data["c4Id"] == instances[box.id]["element_id"] != box.id
            assert data["c4Type"] == "Container"
        elif box.id in infrastructure:
            assert data["c4Type"] == "Infrastructure Node"
            assert "infrastructure" in data["tags"].split()
        else:
            assert box.id in nodes and data["c4Type"] == "Deployment Node"


def test_text_with_markup_characters_shows_as_typed():
    element = {"id": "api", "name": "A <b> & B", "type": "container",
               "description": "Reads List<Order>\nthen writes", "technology": "C#"}
    box = Box("api", "card", 0, 100, 300, 120, Label([TextLine("x")]), element=element)
    cells = drawio_cells(render_scene_drawio(Scene("t", 400, 300, [box])))
    data = cells["api"][0]
    # draw.io inserts attribute values into the label as HTML, so they are stored escaped.
    assert data["c4Name"] == "A &lt;b&gt; &amp; B"
    assert data["c4Description"] == "Reads List&lt;Order&gt;<br>then writes"
    assert label_text(data) == "A <b> & B «container» C# Reads List<Order> then writes"


def test_cell_ids_never_collide():
    boxes = [
        Box(ident, "card", 0, 100 + 100 * i, 200, 80, Label([TextLine(ident)]))
        for i, ident in enumerate(("a", "b"))
    ]
    # A relationship id equal to an element id still gets its own cell.
    edges = [Edge("a", "a", "b", [(100, 180), (100, 200)])]
    cells = drawio_cells(render_scene_drawio(Scene("t", 400, 400, boxes, edges)))
    assert list(cells) == ["_root", "_layer", "_title", "a", "b", "a_2", "_key"]
    edge = cells["a_2"][1]
    assert (edge.get("source"), edge.get("target")) == ("a", "b")
