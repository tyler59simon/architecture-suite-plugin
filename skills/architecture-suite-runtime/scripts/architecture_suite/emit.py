"""Scene exporters. Geometry and pre-wrapped label positions are shared."""

from __future__ import annotations
import base64
import html
import io
import math
from urllib.parse import quote
import xml.etree.ElementTree as ET
import zipfile
from .aws import ASSETS, icon_bytes
from .safety import safe_text
from .scene import Scene, text_top
from .style import (
    CYLINDER_CAP,
    INK,
    TextLine,
    box_style,
    claim_cue,
    instances_text,
    service_caption,
    service_name,
)

KEY = (
    "Notation key",
    "Service under its icon · name · «type» · technology · responsibility",
    "Enclosing frame = named scope or deployment boundary",
    "Arrow = directed dependency; label states its purpose",
)
SEQUENCE_ARROW = "Arrow = message, in time order from top to bottom"
CLAIM_KEY = "Dotted outline or arrow, «inferred»/«proposed»/«unknown» = claim not observed"


def _claimed(item) -> bool:
    """A box or edge whose stated status is inferred, proposed or unknown."""
    element = getattr(item, "element", None)
    status = element.get("status") if isinstance(element, dict) else getattr(item, "status", None)
    return bool(claim_cue(status))


def _key(scene) -> tuple:
    claims = any(_claimed(b) for b in scene.boxes) or any(_claimed(e) for e in scene.edges)
    key = KEY[:3] + (SEQUENCE_ARROW,) if scene.sequence else KEY
    return key + ((CLAIM_KEY,) if claims else ())


_text_top = text_top  # shared with the title placement in scene.py


def _placements(box):
    y = box.y + _text_top(box)
    for line in box.label.lines:
        y += line.height
        yield box.x + box.width / 2 + box.title_dx, y - 4, line


def _cylinder(box, stroke, fill, dash="") -> str:
    x, y, w, h, ry = box.x, box.y, box.width, box.height, CYLINDER_CAP
    rx = w / 2
    body = (
        f"M {x},{y + ry} L {x},{y + h - ry} A {rx},{ry} 0 0 0 {x + w},{y + h - ry} "
        f"L {x + w},{y + ry} Z"
    )
    return (
        f'<path d="{body}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"{dash}/>'
        f'<ellipse cx="{x + rx}" cy="{y + ry}" rx="{rx}" ry="{ry}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"{dash}/>'
    )


def render_scene_svg(scene: Scene) -> str:
    font = base64.b64encode((ASSETS / "font-embed.woff").read_bytes()).decode()
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{scene.width}" height="{scene.height}" viewBox="0 0 {scene.width} {scene.height}" role="img">',
        f"<title>{html.escape(scene.title)}</title>",
        f'<defs><style>@font-face{{font-family:Suite;src:url(data:font/woff;base64,{font})}}text{{font-family:Suite,Arial,sans-serif;fill:#172b4d}}</style><marker id="__suite_arrow__" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="#526580"/></marker></defs>',
        f'<rect width="{scene.width}" height="{scene.height}" fill="white"/>',
    ]
    for i, line in enumerate(scene.title_lines):
        parts.append(
            f'<text x="48" y="{65 + i * 33}" font-size="22">{html.escape(line)}</text>'
        )
    titles = []
    # Parent frames precede children in the scene's preorder.
    for box in scene.boxes:
        shape, stroke, fill = box_style(box)
        if box.role != "panel-title":
            dash = (
                ' stroke-dasharray="6 4"'
                if box.role == "frame"
                else ' stroke-dasharray="2 3"'
                if _claimed(box)
                else ""
            )
            if shape == "cylinder":
                # Invisible bounding rect keeps a stable id and exact geometry hook.
                parts.append(
                    f'<rect id="box-{box.id}" x="{box.x}" y="{box.y}" width="{box.width}" height="{box.height}" fill="none" stroke="none"/>'
                )
                parts.append(_cylinder(box, stroke, fill, dash))
            else:
                radius = 28 if shape == "pill" else 6
                parts.append(
                    f'<rect id="box-{box.id}" x="{box.x}" y="{box.y}" width="{box.width}" height="{box.height}" rx="{radius}" stroke="{stroke}" fill="{fill}" stroke-width="1.5"{dash}/>'
                )
        if box.label.icon:
            uri = base64.b64encode(icon_bytes(box.label.icon)).decode()
            parts.append(
                f'<image x="{box.x + (box.width - box.label.icon_size) / 2}" y="{box.y + 14 + box.label.top_pad}" width="{box.label.icon_size}" height="{box.label.icon_size}" preserveAspectRatio="xMidYMid meet" href="data:image/svg+xml;base64,{uri}"/>'
            )
        for x, y, line in _placements(box):
            text = f'<text x="{x}" y="{y}" text-anchor="middle" font-size="{line.font}">{html.escape(line.text)}</text>'
            if box.role == "frame":
                # Edges enter frames across their titles: draw titles last, with a halo.
                titles.append(
                    text.replace(
                        "<text ",
                        '<text stroke="white" stroke-width="4" stroke-linejoin="round" '
                        'paint-order="stroke" ',
                        1,
                    )
                )
            else:
                parts.append(text)
    for edge in scene.edges:
        points = " ".join(f"{x},{y}" for x, y in edge.points)
        marker = (
            ' marker-end="url(#__suite_arrow__)"' if edge.kind != "lifeline" else ""
        )
        dashed = (
            ' stroke-dasharray="5 4"'
            if edge.kind in {"lifeline", "response"}
            else ' stroke-dasharray="2 3"'
            if _claimed(edge)
            else ""
        )
        parts.append(
            f'<polyline id="edge-{edge.id}" points="{points}" fill="none" stroke="#526580" stroke-width="1.5"{marker}{dashed}/>'
        )
        if edge.label:
            b = edge.label
            parts.append(
                f'<rect x="{b.x}" y="{b.y}" width="{b.width}" height="{b.height}" fill="white" rx="3"/>'
            )
            # Edge labels use the same top inset as the dimensions ELK reserved.
            y = b.y + 5
            for line in b.label.lines:
                y += line.height
                parts.append(
                    f'<text x="{b.x + b.width / 2}" y="{y - 4}" font-size="{line.font}" text-anchor="middle">{html.escape(line.text)}</text>'
                )
    parts.extend(titles)
    for i, line in enumerate(_key(scene)):
        parts.append(
            f'<text x="48" y="{scene.key_y + i * 22}" font-size="12">{html.escape(line)}</text>'
        )
    parts.append("</svg>")
    return "\n".join(parts)


def _html_lines(lines) -> str:
    """Pre-wrapped label lines as one draw.io HTML label, each at its own size."""
    return "".join(
        f'<div style="font-size:{ln.font}px;line-height:{ln.height}px;min-height:{ln.height}px">{html.escape(ln.text)}</div>'
        for ln in lines
    )


def _midpoint(points) -> tuple[float, float]:
    """The point halfway along a polyline by length, where draw.io anchors an edge label."""
    segments = list(zip(points, points[1:]))
    lengths = [math.hypot(bx - ax, by - ay) for (ax, ay), (bx, by) in segments]
    remaining = math.fsum(lengths) / 2  # correctly rounded: sum() changed in Python 3.12
    for ((ax, ay), (bx, by)), length in zip(segments, lengths):
        if length and remaining <= length:
            t = remaining / length
            return ax + (bx - ax) * t, ay + (by - ay) * t
        remaining -= length
    return points[0]


# draw.io's C4 vocabulary (Sidebar-C4.js), plus the kinds that library has no shape for.
C4_TYPES = {
    "person": "Person",
    "software_system": "Software System",
    "container": "Container",
    "component": "Component",
    "code": "Code",
    "infrastructure_node": "Infrastructure Node",
}
BOUNDARY_TYPES = {
    "software_system": "SystemScopeBoundary",
    "container": "ContainerScopeBoundary",
    "component": "ComponentScopeBoundary",
}
# Fixed cells. Scene ids are model ids (lower case, digits and hyphens), so these and the
# `_icon` and `_<n>` suffixes never meet one.
ROOT_CELL, LAYER_CELL, TITLE_CELL, KEY_CELL = "_root", "_layer", "_title", "_key"


def _c4_type(box) -> str | None:
    kind = (box.element or {}).get("type")
    if not kind:
        return None
    if box.role != "frame":
        return C4_TYPES.get(kind)
    if kind in BOUNDARY_TYPES:
        return BOUNDARY_TYPES[kind]
    return "Group" if kind == "group" else "Deployment Node"


def _data(text) -> str:
    # draw.io puts attribute values into an HTML label as HTML, so they are stored
    # escaped, with line breaks as <br>. Control characters, which XML cannot hold, are
    # dropped as the scene's labels drop them.
    return html.escape(safe_text(text), quote=False).replace("\n", "<br>")


def _div(content: str, font: int) -> str:
    height = TextLine("", font).height
    # Layout splits a word too long for the line; overflow-wrap does the same in draw.io.
    return (
        f'<div style="font-size:{font}px;line-height:{height}px;overflow-wrap:anywhere">'
        f"{content}</div>"
    )


def _box_object(box, evidence) -> tuple[dict, str]:
    """(attributes, label template) for a box that shows a model element or node."""
    element = box.element
    ident = element.get("element_id", element.get("id"))
    attributes = {
        "c4Name": _data(element.get("name", "")),
        # A frame with no type (only a name) has no C4 kind.
        **({"c4Type": c4_type} if (c4_type := _c4_type(box)) else {}),
        "c4Technology": _data(element.get("technology", "")),
        "c4Description": _data(element.get("description", "")),
    }
    # The product stays in c4Service even when the name or technology already says it,
    # so the visible line is the only thing the repetition rule removes.
    service = service_name(element) if box.role != "frame" else ""
    caption = service_caption(element) if service else ""
    if service:
        attributes["c4Service"] = _data(service)
    if ident and element.get("type") != "group":
        attributes["c4Id"] = ident
    attributes |= _claim_attributes(element, evidence)
    if element.get("type") == "infrastructure_node":
        attributes["tags"] = " ".join(filter(None, (attributes.get("tags"), "infrastructure")))
    cue = claim_cue(element.get("status"))
    if box.role == "frame":
        extra = [instances_text(element), cue]
        template = _div("%c4Name%", 15) + "".join(_div(html.escape(t), 12) for t in extra if t)
    else:
        stereotype = f"«{element.get('kind', element['type'])}»" + (" " + cue if cue else "")
        members = element.get("members", [])
        template = (
            (_div("%c4Service%", 12) if caption else "")
            + _div("%c4Name%", 15)
            + _div(html.escape(stereotype), 12)
            + _div("%c4Technology%", 12)
            + _div("%c4Description%", 13)
            + "".join(_div(html.escape(m), 12) for m in members)
        )
    return attributes, template


def _claim_attributes(item: dict, evidence) -> dict:
    result = {}
    if item.get("status"):
        result["c4Status"] = item["status"]
        result["tags"] = item["status"]
    references = [evidence.get(i, i) for i in item.get("evidence_ids", [])]
    if references:
        result["c4Evidence"] = _data("; ".join(references))
    return result


def render_scene_drawio(scene: Scene, evidence: dict[str, str] | None = None) -> str:
    """A draw.io file. Boxes and arrows that show model elements are draw.io C4 objects:
    their text lives in c4Name, c4Technology and c4Description attributes that the label
    template shows, so Edit Data changes it. Frames are containers holding their title
    and contents. `evidence` maps evidence ids to the references shown in c4Evidence."""
    evidence = evidence or {}
    mxfile = ET.Element("mxfile", host="Architecture Suite", version="2.0")
    diagram = ET.SubElement(mxfile, "diagram", id="architecture", name=scene.title)
    graph = ET.SubElement(
        diagram,
        "mxGraphModel",
        page="1",
        pageWidth=str(scene.width),
        pageHeight=str(scene.height),
    )
    root = ET.SubElement(graph, "root")
    ET.SubElement(root, "mxCell", id=ROOT_CELL)
    ET.SubElement(root, "mxCell", id=LAYER_CELL, parent=ROOT_CELL)
    used = {ROOT_CELL, LAYER_CELL, TITLE_CELL, KEY_CELL}

    def unique(ident: str) -> str:
        candidate, n = ident, 2
        while candidate in used:
            candidate, n = f"{ident}_{n}", n + 1
        used.add(candidate)
        return candidate

    by_id = {b.id: b for b in scene.boxes}
    cell_ids = {b.id: unique(b.id) for b in scene.boxes}

    def cell(ident, value, style, parent, attributes=None, **kind):
        """An mxCell, wrapped in an <object> carrying `attributes` when there are some."""
        if attributes is None:
            return ET.SubElement(
                root, "mxCell", id=ident, value=value, style=style, parent=parent, **kind
            )
        wrapper = ET.SubElement(
            root, "object", id=ident, label=value, placeholders="1", **attributes
        )
        return ET.SubElement(wrapper, "mxCell", style=style, parent=parent, **kind)

    def vertex(ident, value, x, y, w, h, style, parent=LAYER_CELL, attributes=None):
        ET.SubElement(
            cell(ident, value, style, parent, attributes, vertex="1"),
            "mxGeometry",
            x=str(x),
            y=str(y),
            width=str(w),
            height=str(h),
            attrib={"as": "geometry"},
        )

    title_lines = scene.title_lines or [scene.title]
    vertex(
        TITLE_CELL,
        "<br>".join(html.escape(line) for line in title_lines),
        48,
        35,
        scene.width - 96,
        max(55, 33 * len(title_lines) + 10),
        "text;html=1;fontSize=22;align=left;verticalAlign=top;fontFamily=Roboto;",
    )
    for box in scene.boxes:
        parent = by_id.get(box.parent_id)
        x, y = box.x - (parent.x if parent else 0), box.y - (parent.y if parent else 0)
        shape, stroke, fill = box_style(box)
        geometry_style = {
            "cylinder": f"shape=cylinder3;backgroundOutline=1;size={CYLINDER_CAP};",
            "pill": "rounded=1;arcSize=25;",
        }.get(shape, "rounded=1;")
        frame = box.role == "frame"
        attributes, value = (
            _box_object(box, evidence) if box.element else (None, _html_lines(box.label.lines))
        )
        vertex(
            cell_ids[box.id],
            value,
            x,
            y,
            box.width,
            box.height,
            f"{geometry_style}fillColor={fill};strokeColor={stroke};"
            + (
                "dashed=1;dashPattern=2 3;"
                if not frame and _claimed(box)
                else f"dashed={int(frame)};"
            )
            # A frame holds its title and its contents, so they move with it.
            + ("container=1;collapsible=0;" if frame else "")
            # The text starts at the same top inset as in the SVG. Element text wraps in
            # the box, which is at least as wide as the widest measured line; draw.io
            # must not wrap pre-wrapped text again.
            + "html=1;align=center;verticalAlign=top;spacing=0;"
            + f"spacingTop={_text_top(box)};fontFamily=Roboto;"
            + ("whiteSpace=wrap;" if attributes else "")
            # Text moved off the centre line (scene.place_frame_titles): spacing on
            # one side shifts the centred text by half of it.
            + (
                f"spacingLeft={2 * box.title_dx};"
                if box.title_dx > 0
                else f"spacingRight={-2 * box.title_dx};"
                if box.title_dx < 0
                else ""
            ),
            cell_ids.get(box.parent_id, LAYER_CELL),
            attributes,
        )
        if box.label.icon:
            uri = "data:image/svg+xml," + quote(
                icon_bytes(box.label.icon).decode(), safe=""
            )
            vertex(
                unique(cell_ids[box.id] + "_icon"),
                "",
                (box.width - box.label.icon_size) / 2,
                14 + box.label.top_pad,
                box.label.icon_size,
                box.label.icon_size,
                f"shape=image;imageAspect=1;image={uri};",
                cell_ids[box.id],
            )
    for edge in scene.edges:
        source = by_id.get(edge.source_id)
        destination = by_id.get(edge.destination_id)
        connection_style = ""
        if edge.points and source and destination:
            sx, sy = edge.points[0]
            dx, dy = edge.points[-1]
            connection_style = (
                f"exitX={(sx - source.x) / source.width};exitY={(sy - source.y) / source.height};exitPerimeter=0;"
                f"entryX={(dx - destination.x) / destination.width};entryY={(dy - destination.y) / destination.height};entryPerimeter=0;noEdgeStyle=1;"
            )
        label = edge.label
        attributes, value = None, _html_lines(label.label.lines) if label else ""
        if edge.element is not None:
            relationship = edge.element
            attributes = {
                "c4Type": "Relationship",
                # The cell id may carry a panel prefix or a suffix; this is the model's.
                "c4Id": relationship["id"],
                "c4Description": _data(relationship.get("description", "")),
                "c4Technology": _data(relationship.get("technology", "")),
            } | _claim_attributes(relationship, evidence)
            if label:
                cue = claim_cue(relationship.get("status"))
                text = (
                    "%c4Description%"
                    + (" [%c4Technology%]" if relationship.get("technology") else "")
                    + (" " + html.escape(cue) if cue else "")
                )
                # An edge label has no box to wrap in; this div is as wide as the
                # measured label, plus slack for font differences.
                font = label.label.lines[0].font
                value = (
                    f'<div style="width:{label.label.width + 8}px;white-space:normal;overflow-wrap:anywhere;'
                    f'font-size:{font}px;line-height:{TextLine("", font).height}px">{text}</div>'
                )
        edge_cell = cell(
            unique(edge.id),
            value,
            f"endArrow={'none' if edge.kind == 'lifeline' else 'block'};"
            + (
                "dashed=1;dashPattern=2 3;"
                if _claimed(edge) and edge.kind not in {"lifeline", "response"}
                else f"dashed={int(edge.kind in {'lifeline', 'response'})};"
            )
            + "rounded=0;strokeColor=#526580;"
            + (
                "html=1;labelBackgroundColor=#ffffff;fontFamily=Roboto;spacing=0;"
                if label
                else ""
            )
            + connection_style,
            LAYER_CELL,
            attributes,
            edge="1",
            source=cell_ids[edge.source_id],
            target=cell_ids[edge.destination_id],
        )
        geometry = ET.SubElement(
            edge_cell, "mxGeometry", relative="1", attrib={"as": "geometry"}
        )
        if label and edge.points:
            # The label is the edge's own text: draw.io places it at the path midpoint
            # plus this offset, so it follows the arrow when either end moves.
            mx, my = _midpoint(edge.points)
            ET.SubElement(
                geometry,
                "mxPoint",
                x=str(label.x + label.width / 2 - mx),
                y=str(label.y + label.height / 2 - my),
                attrib={"as": "offset"},
            )
        if edge.points:
            for (x, y), name in (
                (edge.points[0], "sourcePoint"),
                (edge.points[-1], "targetPoint"),
            ):
                ET.SubElement(
                    geometry, "mxPoint", x=str(x), y=str(y), attrib={"as": name}
                )
            array = ET.SubElement(geometry, "Array", attrib={"as": "points"})
            for x, y in edge.points[1:-1]:
                ET.SubElement(array, "mxPoint", x=str(x), y=str(y))
    vertex(
        KEY_CELL,
        "<br>".join(html.escape(ln) for ln in _key(scene)),
        48,
        scene.key_y - 15,
        560,
        100,
        "text;html=1;align=left;fontSize=12;fontFamily=Roboto;",
    )
    return ET.tostring(mxfile, encoding="unicode")


# Visio (.vsdx): an OPC package of Visio 2013+ XML parts. Scene pixels are 1/96 inch.
VISIO_NS = "http://schemas.microsoft.com/office/visio/2012/main"
OFFICE_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
VISIO_REL = "http://schemas.microsoft.com/visio/2010/relationships"
PACKAGE_REL = "http://schemas.openxmlformats.org/package/2006/relationships"
EDGE_COLOR = "#526580"
VISIO_FONT = "Roboto"
LINE = 1.5 / 96
SOLID, DASHED, DOTTED, NO_LINE = 1, 2, 3, 0
FILLED_ARROW = 13


def _n(value: float) -> str:
    return f"{round(value, 6) + 0.0:.10g}"


def _xml(root: ET.Element) -> bytes:
    return b'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n' + ET.tostring(
        root, encoding="utf-8", xml_declaration=False
    )


def _rels(*items: tuple[str, str, str]) -> bytes:
    root = ET.Element("Relationships", xmlns=PACKAGE_REL)
    for ident, kind, target in items:
        ET.SubElement(root, "Relationship", Id=ident, Type=kind, Target=target)
    return _xml(root)


def _cell(parent, name: str, value, unit: str | None = None, formula: str | None = None) -> None:
    attrs = {"N": name, "V": value if isinstance(value, str) else _n(value)}
    if unit:
        attrs["U"] = unit
    if formula:
        attrs["F"] = formula
    ET.SubElement(parent, "Cell", attrs)


def _row(section, kind: str, index: int, **cells) -> None:
    row = ET.SubElement(section, "Row", T=kind, IX=str(index))
    for name, value in cells.items():
        _cell(row, name, value)


def _rectangle(geometry) -> None:
    for index, (x, y) in enumerate(((0, 0), (1, 0), (1, 1), (0, 1), (0, 0))):
        _row(geometry, "RelMoveTo" if index == 0 else "RelLineTo", index + 1, X=x, Y=y)


def _cells(parent, values) -> None:
    for name, value in values:
        _cell(parent, name, value)


def _text(
    shape,
    lines,
    width: float,
    height: float,
    *,
    top: float,
    align: int = 1,
    pin: tuple[float, float] | None = None,
    angle: float = 0,
    angle_formula: str | None = None,
) -> None:
    """One editable text block; each pre-wrapped (text, font, height) line is a paragraph.

    The block is centred in the shape unless `pin` gives its centre in the shape's local
    inches, and `angle` turns it against the shape's own rotation; `angle_formula` lets
    Visio recompute that angle when the shape is edited.
    """
    if not lines:
        return
    # Lines are already wrapped to the scene's font metrics. A wider text block keeps a
    # substituted font (Roboto not installed) from wrapping them again.
    w, h = width / 96, height / 96
    block = w * 1.25 + 0.5
    px, py = pin or (w / 2, h / 2)
    _cells(
        shape,
        (
            ("TxtPinX", px),
            ("TxtPinY", py),
            ("TxtWidth", block),
            ("TxtHeight", h),
            ("TxtLocPinX", w / 2 if align == 0 else block / 2),
            ("TxtLocPinY", h / 2),
        ),
    )
    _cell(shape, "TxtAngle", angle, formula=angle_formula)
    _cells(
        shape,
        (
            ("TopMargin", top / 96),
            ("BottomMargin", 0),
            ("LeftMargin", 0),
            ("RightMargin", 0),
            ("VerticalAlign", 0),
        ),
    )
    # One character and one paragraph row per line, in text order, as Visio writes them.
    character = ET.SubElement(shape, "Section", N="Character")
    paragraph = ET.SubElement(shape, "Section", N="Paragraph")
    for index, (_, font, height) in enumerate(lines):
        row = ET.SubElement(character, "Row", IX=str(index))
        _cells(row, (("Font", VISIO_FONT), ("Color", INK)))
        _cell(row, "Size", font / 96, "PT")
        row = ET.SubElement(paragraph, "Row", IX=str(index))
        _cells(row, (("HorzAlign", align), ("SpBefore", 0), ("SpAfter", 0)))
        _cell(row, "SpLine", height / 96, "PT")
    text = ET.SubElement(shape, "Text")
    for index, (value, _, _) in enumerate(lines):
        ET.SubElement(text, "cp", IX=str(index))
        ET.SubElement(text, "pp", IX=str(index)).tail = value + (
            "\n" if index < len(lines) - 1 else ""
        )


def _vsdx_document() -> ET.Element:
    document = ET.Element("VisioDocument", {"xmlns": VISIO_NS, "xmlns:r": OFFICE_REL})
    faces = ET.SubElement(document, "FaceNames")
    ET.SubElement(faces, "FaceName", NameU=VISIO_FONT, Name=VISIO_FONT)
    sheets = ET.SubElement(document, "StyleSheets")
    style = ET.SubElement(sheets, "StyleSheet", ID="0", NameU="No Style", Name="No Style")
    _cells(
        style,
        (
            ("EnableLineProps", 1),
            ("EnableFillProps", 1),
            ("EnableTextProps", 1),
            ("HideForApply", 0),
            ("LineWeight", LINE),
            ("LineColor", INK),
            ("LinePattern", SOLID),
            ("Rounding", 0),
            ("BeginArrow", 0),
            ("EndArrow", 0),
            ("BeginArrowSize", 1),
            ("EndArrowSize", 1),
            ("LineCap", 0),
            ("FillForegnd", "#ffffff"),
            ("FillBkgnd", "#ffffff"),
            ("FillPattern", 1),
            ("ShdwPattern", 0),
            ("LeftMargin", 0),
            ("RightMargin", 0),
            ("TopMargin", 0),
            ("BottomMargin", 0),
            ("VerticalAlign", 1),
            ("TextBkgnd", 0),
        ),
    )
    return document


def _vsdx_package(scene: Scene, page_xml: ET.Element, media: dict, icons: dict) -> bytes:
    pages = ET.Element("Pages", {"xmlns": VISIO_NS, "xmlns:r": OFFICE_REL})
    page = ET.SubElement(pages, "Page", ID="0", NameU="Page-1", Name=scene.title[:31] or "Page-1")
    sheet = ET.SubElement(page, "PageSheet")
    _cell(sheet, "PageWidth", scene.width / 96, "IN")
    _cell(sheet, "PageHeight", scene.height / 96, "IN")
    _cell(sheet, "PageScale", 1, "IN")
    _cell(sheet, "DrawingScale", 1, "IN")
    _cells(sheet, (("DrawingSizeType", 3), ("DrawingScaleType", 0)))
    # Layers let Visio show, hide or lock observed and unobserved claims, infrastructure
    # and frames; Color 255 keeps each shape's own colour.
    layers = ET.SubElement(sheet, "Section", N="Layer")
    for index, name in enumerate(VISIO_LAYERS):
        row = ET.SubElement(layers, "Row", IX=str(index))
        _cells(row, (("Name", name), ("NameUniv", name)))
        _cells(
            row,
            (
                ("Color", 255),
                ("Status", 0),
                ("Visible", 1),
                ("Print", 1),
                ("Active", 0),
                ("Lock", 0),
                ("Snap", 1),
                ("Glue", 1),
                ("ColorTrans", 0),
            ),
        )
    ET.SubElement(page, "Rel", {"r:id": "rId1"})

    core = ET.Element(
        "cp:coreProperties",
        {
            "xmlns:cp": "http://schemas.openxmlformats.org/package/2006/metadata/core-properties",
            "xmlns:dc": "http://purl.org/dc/elements/1.1/",
        },
    )
    ET.SubElement(core, "dc:title").text = scene.title
    ET.SubElement(core, "dc:creator").text = "Architecture Suite"
    app = ET.Element(
        "Properties",
        xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties",
    )
    ET.SubElement(app, "Application").text = "Architecture Suite"

    types = ET.Element(
        "Types", xmlns="http://schemas.openxmlformats.org/package/2006/content-types"
    )
    for extension, kind in (
        ("rels", "application/vnd.openxmlformats-package.relationships+xml"),
        ("xml", "application/xml"),
        ("png", "image/png"),
    ):
        ET.SubElement(types, "Default", Extension=extension, ContentType=kind)
    for part, kind in (
        ("/visio/document.xml", "application/vnd.ms-visio.drawing.main+xml"),
        ("/visio/pages/pages.xml", "application/vnd.ms-visio.pages+xml"),
        ("/visio/pages/page1.xml", "application/vnd.ms-visio.page+xml"),
        ("/docProps/core.xml", "application/vnd.openxmlformats-package.core-properties+xml"),
        (
            "/docProps/app.xml",
            "application/vnd.openxmlformats-officedocument.extended-properties+xml",
        ),
    ):
        ET.SubElement(types, "Override", PartName=part, ContentType=kind)

    parts = [
        ("[Content_Types].xml", _xml(types)),
        (
            "_rels/.rels",
            _rels(
                ("rId1", f"{VISIO_REL}/document", "visio/document.xml"),
                ("rId2", f"{PACKAGE_REL}/metadata/core-properties", "docProps/core.xml"),
                ("rId3", f"{OFFICE_REL}/extended-properties", "docProps/app.xml"),
            ),
        ),
        ("docProps/app.xml", _xml(app)),
        ("docProps/core.xml", _xml(core)),
        ("visio/document.xml", _xml(_vsdx_document())),
        (
            "visio/_rels/document.xml.rels",
            _rels(("rId1", f"{VISIO_REL}/pages", "pages/pages.xml")),
        ),
        ("visio/pages/pages.xml", _xml(pages)),
        ("visio/pages/_rels/pages.xml.rels", _rels(("rId1", f"{VISIO_REL}/page", "page1.xml"))),
        ("visio/pages/page1.xml", _xml(page_xml)),
    ]
    if media:
        parts.append(
            (
                "visio/pages/_rels/page1.xml.rels",
                _rels(
                    *((rid, f"{OFFICE_REL}/image", f"../media/{rid}.png") for rid in media.values())
                ),
            )
        )
        parts.extend((f"visio/media/{rid}.png", icons[name]) for name, rid in media.items())
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as package:
        for name, data in parts:
            # Fixed metadata keeps packages byte-identical across runs and hosts.
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 0
            package.writestr(info, data)
    return buffer.getvalue()


# Layers on every page, in index order; a shape's LayerMember lists these indexes.
VISIO_LAYERS = ("Observed", "Not observed", "Infrastructure", "Frames")
# Visio expects a shape's parts in this order.
SHAPE_PART_ORDER = {"Cell": 0, "Trigger": 1, "Section": 2, "Text": 3, "ForeignData": 4}


def _layers(role: str, item: dict | None) -> str:
    item = item or {}
    status = item.get("status")
    layers = [0] if status == "observed" else [1] if claim_cue(status) else []
    if item.get("type") == "infrastructure_node":
        layers.append(2)
    if role == "frame":
        layers.append(3)
    return ";".join(map(str, layers))


def _shape_data(shape, item: dict, evidence: dict, **fields: str) -> None:
    """Visio shape data (the Shape Data window): the C4 fields, claim status, evidence
    and model id, as text."""
    references = [evidence.get(i, i) for i in item.get("evidence_ids", [])]
    rows = {
        **fields,
        "C4Technology": item.get("technology", ""),
        "C4Description": item.get("description", ""),
        "Status": item.get("status", ""),
        "Evidence": "; ".join(references),
    }
    section = ET.SubElement(shape, "Section", N="Property")
    for name, value in rows.items():
        row = ET.SubElement(section, "Row", N=name)
        _cells(row, (("Label", name), ("Prompt", ""), ("Type", 0), ("Invisible", 0)))
        _cell(row, "Value", safe_text(value), "STR")


def render_scene_vsdx(
    scene: Scene,
    icons: dict[str, bytes] | None = None,
    evidence: dict[str, str] | None = None,
) -> bytes:
    """Editable Visio drawing: shapes, glued connectors, text and PNG icons (name -> PNG).
    Shapes are named by scene id and carry shape data and layers; `evidence` maps
    evidence ids to the references shown in their Evidence data."""
    icons = icons or {}
    evidence = evidence or {}
    page_height = scene.height
    page_xml = ET.Element("PageContents", {"xmlns": VISIO_NS, "xmlns:r": OFFICE_REL})
    shapes = ET.SubElement(page_xml, "Shapes")
    connects = []
    used = sorted({b.label.icon for b in scene.boxes if b.label.icon in icons})
    media = {name: f"rId{i + 1}" for i, name in enumerate(used)}
    ids = iter(range(1, 10**9))
    # Visio looks shape names up without regard to case, so `title` would meet `Title`.
    names = {"title", "notation key"}

    def unique(name: str) -> str:
        candidate, n = name, 2
        while candidate.casefold() in names:
            candidate, n = f"{name}_{n}", n + 1
        names.add(candidate.casefold())
        return candidate

    def new_shape(kind="Shape", name=None):
        ident = next(ids)
        attrs = {"ID": str(ident), "Type": kind}
        attrs.update(LineStyle="0", FillStyle="0", TextStyle="0")
        if name:
            attrs.update(NameU=name, Name=name)
        return ident, ET.SubElement(shapes, "Shape", attrs)

    def membership(shape, layers: str) -> None:
        # Layer Membership is a one-row section, which VSDX stores as a shape cell.
        if layers:
            _cell(shape, "LayerMember", layers)

    def shape2d(x, y, w, h, *, kind="Shape", name=None):
        ident, shape = new_shape(kind, name)
        _cells(
            shape,
            (
                ("PinX", (x + w / 2) / 96),
                ("PinY", (page_height - y - h / 2) / 96),
                ("Width", w / 96),
                ("Height", h / 96),
                ("LocPinX", w / 192),
                ("LocPinY", h / 192),
                ("Angle", 0),
            ),
        )
        return ident, shape

    def stroke(shape, color, pattern, fill=None):
        _cell(shape, "LineWeight", LINE, "PT")
        _cells(
            shape,
            (
                ("LineColor", color),
                ("LinePattern", pattern),
                ("FillForegnd", fill or "#ffffff"),
                ("FillPattern", 1 if fill else 0),
            ),
        )

    def text_only(shape):
        _cells(shape, (("LinePattern", NO_LINE), ("FillPattern", 0)))

    title_lines = scene.title_lines or [scene.title]
    title_size = (scene.width - 96, 33 * len(title_lines))
    _, title = shape2d(48, 39, *title_size, name="Title")
    text_only(title)
    _text(title, [(ln, 22, 33) for ln in title_lines], *title_size, top=0, align=0)

    box_ids = {}
    # Scene preorder puts frames before their children, so they stay underneath.
    for box in scene.boxes:
        shape_kind, line_color, fill = box_style(box)
        ident, shape = shape2d(box.x, box.y, box.width, box.height, name=unique(box.id))
        box_ids[box.id] = ident
        if box.element:
            element = box.element
            _shape_data(
                shape,
                element,
                evidence,
                C4Name=element.get("name", ""),
                C4Type=_c4_type(box) or "",
                CloudService="" if box.role == "frame" else service_name(element),
                # An instance card's id is the instance's; ElementId is the element's.
                ElementId=""
                if element.get("type") == "group"
                else element.get("element_id", element.get("id", "")),
            )
        layers = _layers(box.role, box.element)
        membership(shape, layers)
        if box.role == "panel-title":
            text_only(shape)
        else:
            pattern = DASHED if box.role == "frame" else DOTTED if _claimed(box) else SOLID
            stroke(shape, line_color, pattern, fill)
            _cell(shape, "ObjType", 1)
            geometry = ET.SubElement(shape, "Section", N="Geometry", IX="0")
            _cells(geometry, (("NoFill", 0), ("NoLine", 0)))
            if shape_kind == "cylinder":
                w, h, cap = box.width / 96, box.height / 96, CYLINDER_CAP / 96
                _row(geometry, "MoveTo", 1, X=0, Y=h - cap)
                _row(geometry, "LineTo", 2, X=0, Y=cap)
                _row(geometry, "EllipticalArcTo", 3, X=w, Y=cap, A=w / 2, B=0, C=0, D=w / 2 / cap)
                _row(geometry, "LineTo", 4, X=w, Y=h - cap)
                _row(geometry, "LineTo", 5, X=0, Y=h - cap)
                rim = ET.SubElement(shape, "Section", N="Geometry", IX="1")
                _cells(rim, (("NoFill", 0), ("NoLine", 0)))
                _row(rim, "Ellipse", 1, X=w / 2, Y=h - cap, A=w, B=h - cap, C=w / 2, D=h)
            else:
                _cell(shape, "Rounding", (28 if shape_kind == "pill" else 6) / 96)
                _rectangle(geometry)
        # Same top inset as _placements(), so text lands where the SVG puts it.
        _text(
            shape,
            [(ln.text, ln.font, ln.height) for ln in box.label.lines],
            box.width,
            box.height,
            top=_text_top(box),
            # A frame title moved off its centre line (scene.place_frame_titles).
            pin=((box.width / 2 + box.title_dx) / 96, box.height / 2 / 96),
        )
        if box.label.icon in media:
            size = box.label.icon_size
            x = box.x + (box.width - size) / 2
            _, image = shape2d(x, box.y + 14 + box.label.top_pad, size, size, kind="Foreign")
            membership(image, layers)  # an icon hides and locks with its box
            _cells(
                image,
                (
                    ("ImgOffsetX", 0),
                    ("ImgOffsetY", 0),
                    ("ImgWidth", size / 96),
                    ("ImgHeight", size / 96),
                ),
            )
            text_only(image)
            foreign = ET.SubElement(
                image, "ForeignData", ForeignType="Bitmap", CompressionType="PNG"
            )
            ET.SubElement(foreign, "Rel", {"r:id": media[box.label.icon]})

    for edge in scene.edges:
        if not edge.points:
            continue
        points = [(x / 96, (page_height - y) / 96) for x, y in edge.points]
        (bx, by), (ex, ey) = points[0], points[-1]
        # A 1-D shape's local x axis runs from its begin point to its end point.
        length = math.hypot(ex - bx, ey - by)
        angle = math.atan2(ey - by, ex - bx) if length else 0.0
        cos, sin = math.cos(angle), math.sin(angle)
        ident, shape = new_shape(name=unique(edge.id))
        if edge.element is not None:
            _shape_data(
                shape,
                edge.element,
                evidence,
                C4Name=edge.element.get("name", ""),
                C4Type="Relationship",
                ElementId=edge.element.get("id", ""),
            )
        membership(shape, _layers("edge", edge.element))
        _cells(
            shape,
            (
                ("PinX", (bx + ex) / 2),
                ("PinY", (by + ey) / 2),
                ("Width", length),
                ("Height", 0),
                ("LocPinX", length / 2),
                ("LocPinY", 0),
                ("Angle", angle),
                ("BeginX", bx),
                ("BeginY", by),
                ("EndX", ex),
                ("EndY", ey),
                ("ObjType", 2),
                ("ConFixedCode", 1),
            ),
        )
        dashed = edge.kind in {"lifeline", "response"}
        stroke(shape, EDGE_COLOR, DASHED if dashed else DOTTED if _claimed(edge) else SOLID)
        _cells(
            shape,
            (
                ("BeginArrow", 0),
                ("EndArrow", 0 if edge.kind == "lifeline" else FILLED_ARROW),
                ("EndArrowSize", 1),
            ),
        )
        geometry = ET.SubElement(shape, "Section", N="Geometry", IX="0")
        _cells(geometry, (("NoFill", 1), ("NoLine", 0)))
        for index, (px, py) in enumerate(points):
            dx, dy = px - bx, py - by
            kind = "MoveTo" if index == 0 else "LineTo"
            _row(geometry, kind, index + 1, X=dx * cos + dy * sin, Y=dy * cos - dx * sin)
        for cell_name, part, target in (
            ("BeginX", "9", edge.source_id),
            ("EndX", "12", edge.destination_id),
        ):
            if target in box_ids:
                connects.append(
                    {
                        "FromSheet": str(ident),
                        "FromCell": cell_name,
                        "FromPart": part,
                        "ToSheet": str(box_ids[target]),
                        "ToCell": "PinX",
                        "ToPart": "3",
                    }
                )
        if edge.label:
            b = edge.label
            # The label is the connector's own text, pinned at the label centre in the
            # connector's local frame and turned back to horizontal, so it moves with
            # the connector. A white text background covers the line underneath.
            cx, cy = (b.x + b.width / 2) / 96, (page_height - b.y - b.height / 2) / 96
            dx, dy = cx - bx, cy - by
            _cells(shape, (("TextBkgnd", "#ffffff"), ("TextBkgndTrans", 0)))
            # Edge labels use the same top inset as the SVG exporter.
            _text(
                shape,
                [(ln.text, ln.font, ln.height) for ln in b.label.lines],
                b.width,
                b.height,
                top=5,
                pin=(dx * cos + dy * sin, dy * cos - dx * sin),
                angle=-angle,
                # Keeps the text horizontal when a moved end turns the connector.
                angle_formula="-Angle",
            )

    key_lines = _key(scene)
    _, key = shape2d(48, scene.key_y - 16, 560, 22 * len(key_lines) + 8, name="Notation key")
    text_only(key)
    _text(key, [(ln, 12, 22) for ln in key_lines], 560, 22 * len(key_lines) + 8, top=0, align=0)
    if connects:
        section = ET.SubElement(page_xml, "Connects")
        for attrs in connects:
            ET.SubElement(section, "Connect", attrs)
    for shape in shapes:
        shape[:] = sorted(shape, key=lambda part: SHAPE_PART_ORDER.get(part.tag, 5))
    return _vsdx_package(scene, page_xml, media, icons)
