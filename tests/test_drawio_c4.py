"""Draw.io files use draw.io's C4 objects: data in attributes, labels as placeholder templates."""

from copy import deepcopy

from drawio_cells import drawio_cells, label_text, unresolved
from test_deployment_views import production

from architecture_suite.emit import render_scene_drawio
from architecture_suite.overview_layout import build_cloud_scene
from architecture_suite.renderers import _scene, evidence_references
from architecture_suite.scene import Box, Edge, Scene
from architecture_suite.style import Label, Look, TextLine, edge_label, element_label, frame_label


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
        expected = {
            "person": "Person", "software_system": "Software System", "container": "Container"
        }[element["type"]] if box.role != "frame" else "SystemScopeBoundary"
        assert data["c4Type"] == expected
        assert unresolved(data) == set()
        references = [evidence_of(model)[i] for i in element.get("evidence_ids", [])]
        assert data.get("c4Evidence", "") == "; ".join(references)
    claimed = cells[container["id"]][0]
    assert (claimed["c4Status"], claimed["tags"]) == ("inferred", "inferred")
    assert "Not confirmed" in label_text(claimed)
    relationships = {r["id"]: r for r in model["relationships"]}
    for edge in scene.edges:
        data, _ = cells[edge.id]
        assert (data["c4Type"], data["c4Id"]) == ("Relationship", edge.id)
        # A merged arrow shows one line for each flow.
        shown = relationships[edge.id]["description"]
        assert data["c4Description"].replace("<br>", "; ") == shown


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
    box = Box("api", "card", 0, 100, 300, 120, element_label(element, Look("full")), element=element)
    cells = drawio_cells(render_scene_drawio(Scene("t", 400, 300, [box])))
    data = cells["api"][0]
    # draw.io inserts attribute values into the label as HTML, so they are stored escaped.
    assert data["c4Name"] == "A &lt;b&gt; &amp; B"
    assert data["c4Description"] == "Reads List&lt;Order&gt;<br>then writes"
    assert label_text(data) == "A <b> & B C# Reads List<Order> then writes"


def test_cell_ids_never_collide():
    boxes = [
        Box(ident, "card", 0, 100 + 100 * i, 200, 80, Label([TextLine(ident)]))
        for i, ident in enumerate(("a", "b"))
    ]
    # A relationship id equal to an element id still gets its own cell.
    edges = [Edge("a", "a", "b", [(100, 180), (100, 200)], element={"id": "a"})]
    cells = drawio_cells(render_scene_drawio(Scene("t", 400, 400, boxes, edges)))
    assert list(cells) == ["_root", "_layer", "_title", "a", "b", "a_2"]
    data, edge = cells["a_2"]
    assert (edge.get("source"), edge.get("target")) == ("a", "b")
    assert data["c4Id"] == "a"  # the model's id, not the cell's


def test_evidence_without_a_reference_shows_its_id():
    model = {"evidence": [{"id": "ev-1", "reference": "brief.md"}, {"id": "ev-2"}]}
    assert evidence_references(model) == {"ev-1": "brief.md", "ev-2": "ev-2"}


def test_control_characters_are_dropped_so_the_file_parses():
    element = {"id": "api", "name": "API", "type": "container", "description": "Bad\x00byte"}
    box = Box("api", "card", 0, 100, 300, 120, Label([TextLine("x")]), element=element)
    data = drawio_cells(render_scene_drawio(Scene("t", 400, 300, [box])))["api"][0]
    assert data["c4Description"] == "Badbyte"


def test_long_words_break_inside_the_label_as_layout_breaks_them():
    element = {"id": "api", "name": "API", "type": "container"}
    box = Box("api", "card", 0, 100, 300, 120, element_label(element), element=element)
    relationship = {"id": "r", "description": "a"}
    edge = Edge("r", "api", "api", [(0, 0), (10, 0)],
                Box("r-label", "edge-label", 0, 0, 60, 20, edge_label(relationship)),
                element=relationship)
    cells = drawio_cells(render_scene_drawio(Scene("t", 400, 300, [box], [edge])))
    for ident in ("api", "r"):
        assert "overflow-wrap:anywhere" in cells[ident][0]["label"]


def test_a_frame_without_a_type_is_a_named_container():
    frame = Box("f", "frame", 0, 100, 300, 200, frame_label({"name": "Zone"}), element={"name": "Zone"})
    data, cell = drawio_cells(render_scene_drawio(Scene("t", 400, 400, [frame])))["f"]
    assert "c4Type" not in data and label_text(data) == "Zone"
    assert "container=1;" in cell.get("style")


def test_deployment_cards_carry_their_own_evidence():
    model = production()
    deployment = model["deployment"]
    instance = deployment["instances"][0]
    infra = deployment["infrastructure_nodes"][0]
    instance["evidence_ids"] = ["placement-ev"]
    infra["evidence_ids"] = ["lb-ev"]
    scene = build_cloud_scene(model, environment=instance["environment"])
    cells = drawio_cells(render_scene_drawio(scene, {"placement-ev": "terraform/ecs.tf",
                                                     "lb-ev": "terraform/alb.tf"}))
    assert cells[instance["id"]][0]["c4Evidence"] == "terraform/ecs.tf"
    assert cells[infra["id"]][0]["c4Evidence"] == "terraform/alb.tf"


def test_label_midpoint_does_not_depend_on_the_python_version():
    # Python 3.12 made sum() of floats compensated, so 3.11 placed an arrow label in the
    # payments deployment view one last digit apart (seen in the 2.0.0 release run).
    import functools
    import math
    import operator

    from architecture_suite.emit import _midpoint

    points = [(0.1 * (i % 2), 0.0) for i in range(11)]  # ten segments of exactly 0.1
    lengths = [0.1] * 10
    assert functools.reduce(operator.add, lengths) != math.fsum(lengths)  # the fixture bites
    remaining = math.fsum(lengths) / 2
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        if remaining <= 0.1:
            expected = (ax + (bx - ax) * (remaining / 0.1), ay)
            break
        remaining -= 0.1
    assert _midpoint(points) == expected
