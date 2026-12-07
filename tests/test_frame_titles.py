"""Frame titles move off the centre line when an edge crosses them (MS3-LAYOUT)."""

import io
import xml.etree.ElementTree as ET
import zipfile

import json
from pathlib import Path

from architecture_suite import scene as scene_module
from architecture_suite.emit import render_scene_drawio, render_scene_svg, render_scene_vsdx
from architecture_suite.overview_layout import build_cloud_scene
from architecture_suite.readability import layout_warnings
from architecture_suite.scenarios import scenario_scene
from architecture_suite.scene import (
    Box,
    Edge,
    Scene,
    build_scene,
    frame_title_crossings,
    place_frame_titles,
)
from architecture_suite.style import Label, TextLine
from test_deployment_views import production


def frame_scene(*edge_xs):
    """A 400 px frame titled "payments-vpc" with a vertical edge at each x."""
    frame = Box("vpc", "frame", 100, 100, 400, 300, Label([TextLine("payments-vpc", 15)]))
    card = Box("api", "card", 220, 200, 160, 80, Label([TextLine("API", 13)]))
    lb = Box("lb", "card", 100, 0, 400, 50, Label([TextLine("LB", 13)]))
    edges = [
        Edge(f"e{i}", "lb", "api", [(x, 60), (x, 200)]) for i, x in enumerate(edge_xs)
    ]
    return Scene("t", 600, 500, [lb, frame, card], edges), frame


def test_an_uncrossed_title_stays_centred():
    scene, frame = frame_scene(110)
    place_frame_titles(scene)
    assert frame.title_dx == 0


def test_a_crossed_title_moves_left_then_right():
    scene, frame = frame_scene(300)  # through the centred title
    assert frame_title_crossings(scene, frame, 0) == ["e0"]
    place_frame_titles(scene)
    assert frame.title_dx < 0 and frame_title_crossings(scene, frame) == []
    scene, frame = frame_scene(300, 140)  # the left place is taken too
    place_frame_titles(scene)
    assert frame.title_dx > 0 and frame_title_crossings(scene, frame) == []
    assert not [w for w in layout_warnings(scene) if w["code"] == "readability-title-crossed"]


def test_a_title_with_no_clear_place_is_a_layout_warning():
    scene, frame = frame_scene(140, 300, 460)
    place_frame_titles(scene)
    assert frame.title_dx == 0  # fewest crossings: ties keep the centre
    warning = [w for w in layout_warnings(scene) if w["code"] == "readability-title-crossed"]
    assert warning == [{"code": "readability-title-crossed", "elements": ["vpc", "e1"]}]


def test_every_format_draws_the_moved_title_where_the_scene_puts_it():
    scene, frame = frame_scene(300)
    place_frame_titles(scene)
    centre = frame.x + frame.width / 2 + frame.title_dx
    svg = ET.fromstring(render_scene_svg(scene))
    texts = [t for t in svg.iter("{http://www.w3.org/2000/svg}text") if t.text == "payments-vpc"]
    assert [float(t.get("x")) for t in texts] == [centre]
    drawio = ET.fromstring(render_scene_drawio(scene))
    cell = next(c for c in drawio.iter("mxCell") if c.get("value") == "payments-vpc")
    geometry = cell.find("mxGeometry")
    left, width = float(geometry.get("x")), float(geometry.get("width"))
    assert left + width / 2 == centre and frame.x <= left < left + width <= frame.x + frame.width
    with zipfile.ZipFile(io.BytesIO(render_scene_vsdx(scene))) as package:
        page = package.read("visio/pages/page1.xml").decode()
    shape = page.split('Name="box-vpc"', 1)[1].split("</Shape>", 1)[0]
    pin = float(shape.split('N="TxtPinX" V="', 1)[1].split('"', 1)[0])
    assert round(pin * 96, 3) == round(frame.width / 2 + frame.title_dx, 3)


def test_the_worked_example_has_no_crossed_frame_title():
    scene = build_cloud_scene(production(), "auto", "production")
    frames = [b for b in scene.boxes if b.role == "frame"]
    assert {b.id: frame_title_crossings(scene, b) for b in frames} == {b.id: [] for b in frames}
    # The data subnets were too narrow for a title beside the entering edge: widened.
    assert any(b.title_dx for b in frames)


def test_the_widening_pass_makes_room_for_a_blocked_title(monkeypatch):
    calls = []

    def recording(graph):
        calls.append(json.loads(json.dumps(graph)))
        return layout_graph(graph)

    layout_graph = scene_module.layout_graph
    monkeypatch.setattr(scene_module, "layout_graph", recording)
    scene = build_cloud_scene(production(), "auto", "production")

    def padding(graph, ident):
        nodes = [graph]
        while nodes:
            node = nodes.pop()
            if node.get("id") == ident:
                return node["layoutOptions"]["elk.padding"]
            nodes += node.get("children", [])

    # The narrow data subnet first leaves its title no clear place; the retry gives it
    # wider sides, and the title then sits clear of the entering edge.
    first, last = calls[-2], calls[-1]
    assert "left=28," in padding(first, "data-subnet-a")
    assert "left=28," not in padding(last, "data-subnet-a")
    subnet = next(b for b in scene.boxes if b.id == "data-subnet-a")
    assert subnet.title_dx and frame_title_crossings(scene, subnet) == []


def test_a_frame_is_never_narrower_than_its_title():
    title = "A frame with a long title that ELK would otherwise leave too narrow"
    card = {"id": "api", "type": "container", "name": "API", "description": "Serves"}
    # ELK drops the minimum width of a nested frame in a top-to-bottom layout.
    frames = {"outer": {"id": "outer", "name": "Outer"}, "frame": {"id": "frame", "name": title}}
    scene = build_scene("t", [card], [], parents={"api": "frame", "frame": "outer"},
                        frames=frames, direction="down")
    frame = next(b for b in scene.boxes if b.id == "frame")
    assert frame.width >= frame.label.width + 2 * scene_module.FRAME_TITLE_INSET


def test_scenario_group_titles_stay_off_lifelines():
    root = Path(__file__).resolve().parents[1]
    scenario = json.loads((root / "examples/cli-features/scenario.json").read_text("utf-8"))
    model = json.loads((root / "examples/cli-features/model.json").read_text("utf-8"))
    scene = scenario_scene(scenario, model)
    # Group titles (frames) and branch conditions (panel titles inside a group).
    groups = [b for b in scene.boxes if b.role in {"frame", "panel-title"}]
    assert {b.role for b in groups} == {"frame", "panel-title"}
    assert all(frame_title_crossings(scene, b) == [] for b in groups)
    branch = next(b for b in groups if b.role == "panel-title")
    assert branch.title_dx  # "else: invalid" was centred on the API lifeline
    drawio = ET.fromstring(render_scene_drawio(scene))
    cell = next(c for c in drawio.iter("mxCell") if "else: invalid" in (c.get("value") or ""))
    side = "spacingLeft" if branch.title_dx > 0 else "spacingRight"
    assert f"{side}={abs(2 * branch.title_dx)};" in cell.get("style")
