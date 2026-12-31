"""Scene exporters. Geometry and pre-wrapped label positions are shared."""

from __future__ import annotations
import base64
import html
import io
import math
from types import SimpleNamespace
from urllib.parse import quote
import xml.etree.ElementTree as ET
import zipfile
from .aws import ASSETS, icon_bytes, icon_link
from .safety import safe_text
from .scene import (
    BADGE,
    PAGE_MARGIN,
    SUBTITLE_LINE,
    SWATCH,
    TITLE_LINE,
    Scene,
    icon_place,
    step_fraction,
    text_place,
)
from .style import (
    BODY,
    CYLINDER_CAP,
    FONT_FAMILY,
    INK,
    LINE,
    MUTED,
    ON_DARK,
    PATH,
    SEMIBOLD,
    SIDE,
    SUBTITLE,
    TITLE,
    WARN,
    TextLine,
    box_style,
    claim_cue,
    service_caption,
    service_name,
)

CARD_RADIUS, PILL_RADIUS, BEND_RADIUS = 8, 22, 8


def _claimed(item) -> bool:
    """A box or edge whose stated status is inferred, proposed or unknown."""
    element = getattr(item, "element", None)
    if not isinstance(element, dict):
        element = {"status": getattr(item, "status", None)}
    return bool(claim_cue(element))


def _baseline(line: TextLine) -> float:
    """From a line's top to its baseline: Inter's capitals are 0.72 of the font size high."""
    return (line.height + 0.72 * line.font) / 2


def _placements(box):
    """(x, baseline, line) for each text line of a box."""
    x, y = text_place(box)
    for line in box.label.lines:
        yield x, y + _baseline(line), line
        y += line.height


def _svg_text(x, y, line: TextLine, anchor: str = "start", extra: str = "") -> str:
    weight = f' font-weight="{SEMIBOLD}"' if line.bold else ""
    align = "" if anchor == "start" else f' text-anchor="{anchor}"'
    return (
        f'<text x="{x}" y="{y:.2f}" font-size="{line.font}" fill="{line.color}"{weight}{align}{extra}>'
        f"{html.escape(line.text)}</text>"
    )


def _header_lines(scene):
    """(baseline, line) for the title and subtitle."""
    y = PAGE_MARGIN - 8
    titles = scene.title_lines or [scene.title]
    for text in titles:
        line = TextLine(text, TITLE, True, INK)
        yield y + (TITLE_LINE + 0.72 * TITLE) / 2, line
        y += TITLE_LINE
    for text in scene.subtitle_lines:
        yield y + (SUBTITLE_LINE + 0.72 * SUBTITLE) / 2, TextLine(text, SUBTITLE, False, MUTED)
        y += SUBTITLE_LINE
    if scene.banner:
        yield y + (SUBTITLE_LINE + 0.72 * SUBTITLE) / 2, TextLine(scene.banner, SUBTITLE, True, WARN)


def _backdrop(scene, box) -> str:
    """The fill behind an arrow label: the innermost frame around its centre, else white."""
    x, y, fill = box.x + box.width / 2, box.y + box.height / 2, "#ffffff"
    for frame in scene.boxes:  # preorder: an inner frame follows its parent
        if frame.role == "frame" and (
            frame.x <= x <= frame.x + frame.width and frame.y <= y <= frame.y + frame.height
        ):
            fill = box_style(frame)[2]
    return fill


def _route(points) -> str:
    """An SVG path along the points, with rounded bends."""
    out = [f"M {points[0][0]:g},{points[0][1]:g}"]
    for (ax, ay), (bx, by), (cx, cy) in zip(points, points[1:], points[2:]):
        before, after = math.hypot(bx - ax, by - ay), math.hypot(cx - bx, cy - by)
        radius = min(BEND_RADIUS, before / 2, after / 2)
        if not radius:
            continue
        start = (bx - (bx - ax) / before * radius, by - (by - ay) / before * radius)
        end = (bx + (cx - bx) / after * radius, by + (cy - by) / after * radius)
        out.append(f"L {start[0]:g},{start[1]:g} Q {bx:g},{by:g} {end[0]:g},{end[1]:g}")
    out.append(f"L {points[-1][0]:g},{points[-1][1]:g}")
    return " ".join(out)


def _swatch(item) -> tuple[str, str, str]:
    """(shape, stroke, fill) of a legend swatch; an outline style has no visual."""
    look = item.visual
    return (look.shape, look.stroke, look.fill) if look else ("rect", LINE, "#ffffff")


def edge_look(scene, edge) -> tuple[str, float]:
    """(colour, width) of an arrow. A numbered path stands out and the rest step back;
    without numbers all arrows look the same."""
    if edge.steps:
        return PATH, 2.75
    return (SIDE, 1.25) if any(e.steps for e in scene.edges) else (LINE, 1.5)


def _marker(ident, color, size) -> str:
    return (
        f'<marker id="{ident}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="{size}" '
        f'markerHeight="{size}" orient="auto-start-reverse"><path d="M 0 0.500 L 10 5 L 0 9.500 z" '
        f'fill="{color}"/></marker>'
    )


ARROWS = {LINE: ("__suite_arrow__", 6.5), PATH: ("__suite_path__", 4.5), SIDE: ("__suite_side__", 7)}


def _badge_text(steps) -> tuple[str, float]:
    """(text, half width) of a step number; an arrow can carry several steps."""
    text = ", ".join(map(str, steps))
    return text, max(BADGE, 4 + 4.5 * len(text))


def _badge(x, y, steps) -> str:
    text, half = _badge_text(steps)
    return (
        f'<rect x="{x - half:g}" y="{y - BADGE:g}" width="{2 * half:g}" height="{2 * BADGE}" rx="{BADGE}" '
        f'fill="{PATH}" stroke="#ffffff" stroke-width="2"/>'
        + _svg_text(x, y + 0.36 * BODY, TextLine(text, BODY, True, ON_DARK), "middle")
    )


def _icon_uri(name: str) -> str:
    return "data:image/svg+xml;base64," + base64.b64encode(icon_bytes(name)).decode()


def _tooltip(item) -> str:
    """What a standard view leaves out, as an SVG tooltip."""
    element = item.element or {}
    said = (element.get("name"), element.get("technology"), element.get("description"))
    text = "\n".join(x for x in said if x)
    return f"<title>{html.escape(safe_text(text))}</title>" if text else ""


def _cylinder(box, stroke, fill, dash="") -> str:
    x, y, w, h, ry = box.x, box.y, box.width, box.height, min(CYLINDER_CAP, box.height / 4)
    rx = w / 2
    body = (
        f"M {x},{y + ry} L {x},{y + h - ry} A {rx},{ry} 0 0 0 {x + w},{y + h - ry} "
        f"L {x + w},{y + ry} Z"
    )
    return (
        f'<path d="{body}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"{dash}/>'
        f'<ellipse cx="{x + rx}" cy="{y + ry}" rx="{rx}" ry="{ry}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"{dash}/>'
    )


def _shape(ident, item, visual, dash, corner=CARD_RADIUS) -> str:
    """The outline of a card, frame or legend swatch (x, y, width, height on `item`)."""
    shape, stroke, fill = visual
    mark = f' id="box-{ident}"' if ident else ""
    rect = f'x="{item.x}" y="{item.y}" width="{item.width}" height="{item.height}"'
    if shape in {"cylinder", "figure"}:
        # An invisible rectangle keeps a stable id and the exact geometry.
        hook = f'<rect{mark} {rect} fill="none" stroke="none"/>' if ident else ""
        return hook + (_cylinder(item, stroke, fill, dash) if shape == "cylinder" else "")
    radius = min(PILL_RADIUS if shape == "pill" else corner, item.height / 2)
    return f'<rect{mark} {rect} rx="{radius}" stroke="{stroke}" fill="{fill}" stroke-width="1.5"{dash}/>'


def render_scene_svg(scene: Scene) -> str:
    faces = "".join(
        f"@font-face{{font-family:Suite;font-weight:{weight};src:url(data:font/woff;base64,"
        f"{base64.b64encode((ASSETS / name).read_bytes()).decode()})}}"
        for name, weight in (("font-embed.woff", 400), ("font-semibold-embed.woff", SEMIBOLD))
    )
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{scene.width}" height="{scene.height}" viewBox="0 0 {scene.width} {scene.height}" role="img">',
        f"<title>{html.escape(scene.title)}</title>",
        f"<defs><style>{faces}text{{font-family:Suite,Arial,sans-serif}}</style>"
        + "".join(
            _marker(ident, color, size)
            for color, (ident, size) in ARROWS.items()
            if color in {edge_look(scene, e)[0] for e in scene.edges}
        )
        + "</defs>",
        f'<rect width="{scene.width}" height="{scene.height}" fill="white"/>',
    ]
    parts += [_svg_text(PAGE_MARGIN, y, line) for y, line in _header_lines(scene)]
    titles = []
    # Parent frames precede children in the scene's preorder.
    for box in scene.boxes:
        parts.append(f"<g>{_tooltip(box)}")
        if box.role != "panel-title":
            dash = ' stroke-dasharray="4 4"' if _claimed(box) else ""
            parts.append(_shape(box.id, box, box_style(box), dash))
        if box.label.icon:
            x, y = icon_place(box)
            size = box.label.icon_size
            image = f'<image x="{x}" y="{y}" width="{size}" height="{size}" preserveAspectRatio="xMidYMid meet" href="{_icon_uri(box.label.icon)}"/>'
            link = icon_link(box.label.icon)
            parts.append(f'<a href="{link}" target="_blank" rel="noopener">{image}</a>' if link else image)
        anchor = "start" if box.label.align == "left" else "middle"
        for x, y, line in _placements(box):
            if box.role == "frame":
                # Edges enter frames across their titles: draw titles last, with a halo.
                halo = (
                    f' stroke="{box_style(box)[2]}" stroke-width="4" stroke-linejoin="round" '
                    'paint-order="stroke"'
                )
                titles.append(_svg_text(x, y, line, anchor, halo))
            else:
                parts.append(_svg_text(x, y, line, anchor))
        parts.append("</g>")
    for edge in sorted(scene.edges, key=lambda e: bool(e.steps)):  # the main path on top
        color, width = edge_look(scene, edge)
        marker = f' marker-end="url(#{ARROWS[color][0]})"' if edge.kind != "lifeline" else ""
        dashed = (
            ' stroke-dasharray="5 4"'
            if edge.kind in {"lifeline", "response"}
            else ' stroke-dasharray="4 4"'
            if _claimed(edge)
            else ""
        )
        if edge.points:
            parts.append(
                f'<path id="edge-{edge.id}" d="{_route(edge.points)}" fill="none" stroke="{color}" stroke-width="{width}"{marker}{dashed}>{_tooltip(edge)}</path>'
            )
    # Labels after every line, so no arrow is drawn across a label.
    for edge in scene.edges:
        if edge.label:
            b = edge.label
            parts.append(
                f'<rect x="{b.x}" y="{b.y}" width="{b.width}" height="{b.height}" fill="{_backdrop(scene, b)}" rx="3"/>'
            )
            y = b.y + (b.height - b.label.height) / 2
            for line in b.label.lines:
                parts.append(_svg_text(b.x + b.width / 2, y + _baseline(line), line, "middle"))
                y += line.height
    parts.extend(titles)
    parts += [_badge(*e.step_at, e.steps) for e in scene.edges if e.step_at]
    for item in scene.legend:
        w, h = SWATCH
        if item.path:
            parts.append(
                f'<path d="M {item.x},{item.y + h / 2} h {w}" stroke="{PATH}" stroke-width="2.75"/>'
            )
        elif item.icon:
            parts.append(
                f'<image x="{item.x + (w - 20) / 2}" y="{item.y - 2}" width="20" height="20" href="{_icon_uri(item.icon)}"/>'
            )
        else:
            swatch = SimpleNamespace(x=item.x, y=item.y, width=w, height=h)
            parts.append(_shape("", swatch, _swatch(item), ' stroke-dasharray="4 4"' if item.dashed else "", 4))
        line = TextLine(item.text, BODY, False, MUTED)
        parts.append(_svg_text(item.x + w + 8, item.y + h / 2 + 0.36 * BODY, line))
    parts.append("</svg>")
    return "\n".join(parts)


def _html_line(content: str, line: TextLine) -> str:
    # The fonts after Inter are for a computer without it. Layout splits a word too long
    # for the line; overflow-wrap does the same in draw.io.
    return (
        f'<div style="font-family:{FONT_FAMILY},Arial,sans-serif;font-size:{line.font}px;'
        f"line-height:{line.height}px;min-height:{line.height}px;color:{line.color};"
        f'font-weight:{SEMIBOLD if line.bold else 400};overflow-wrap:anywhere">{content}</div>'
    )


def _html_lines(lines) -> str:
    """Pre-wrapped label lines as one draw.io HTML label, each in its own style."""
    return "".join(_html_line(html.escape(ln.text), ln) for ln in lines)


def _html_rows(label) -> str:
    """The label template of a model element: one line for each row, before wrapping."""
    return "".join(
        _html_line(template or html.escape(line.text), line) for template, line in label.rows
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
    "trigger": "Trigger",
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
    # The card shows the short product name; without one, the attribute has the full name.
    service = service_name(element) if box.role != "frame" else ""
    if service:
        attributes["c4Service"] = _data(service_caption(element) or service)
    if ident and element.get("type") != "group":
        attributes["c4Id"] = ident
    attributes |= _claim_attributes(element, evidence)
    if element.get("type") == "infrastructure_node":
        attributes["tags"] = " ".join(filter(None, (attributes.get("tags"), "infrastructure")))
    return attributes, _html_rows(box.label)


def _drawio_shape(size, shape, stroke, fill, dashed) -> str:
    """The style of a card, frame or legend swatch."""
    outline = f"fillColor={fill};strokeColor={stroke};strokeWidth=1.5;"
    outline += "dashed=1;dashPattern=4 4;" if dashed else "dashed=0;"
    if shape in {"figure", "none"}:
        return "fillColor=none;strokeColor=none;"
    if shape == "cylinder":
        return f"shape=cylinder3;backgroundOutline=1;size={min(CYLINDER_CAP, size.height / 4)};" + outline
    radius = min(PILL_RADIUS if shape == "pill" else CARD_RADIUS, size.height / 2)
    return f"rounded=1;absoluteArcSize=1;arcSize={2 * radius};" + outline


def _drawio_image(icon: str) -> str:
    uri = "data:image/svg+xml," + quote(icon_bytes(icon).decode(), safe="")
    return f"shape=image;imageAspect=1;image={uri};"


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

    header = [line for _, line in _header_lines(scene)]
    vertex(
        TITLE_CELL,
        _html_lines(header),
        PAGE_MARGIN,
        PAGE_MARGIN - 8,
        scene.width - 2 * PAGE_MARGIN,
        sum(line.height for line in header) + 4,
        f"text;html=1;align=left;verticalAlign=top;spacing=0;fontFamily={FONT_FAMILY};",
    )
    for box in scene.boxes:
        parent = by_id.get(box.parent_id)
        x, y = box.x - (parent.x if parent else 0), box.y - (parent.y if parent else 0)
        shape, stroke, fill = box_style(box)
        attributes, value = (
            _box_object(box, evidence) if box.element else (None, _html_lines(box.label.lines))
        )
        # The text starts where the SVG puts it and wraps at the measured width, with a
        # little slack for font differences. Text without attributes is wrapped already.
        text_x, top = text_place(box)
        if box.label.align == "left":
            left = text_x - box.x
            right = max(0, box.width - left - box.label.text_width - 8)
        else:
            left = right = max(0, (box.width - box.label.text_width - 8) / 2)
        vertex(
            cell_ids[box.id],
            value,
            x,
            y,
            box.width,
            box.height,
            _drawio_shape(box, "none" if box.role == "panel-title" else shape, stroke, fill, _claimed(box))
            # A frame holds its title and its contents, so they move with it.
            + ("container=1;collapsible=0;" if box.role == "frame" else "")
            + f"html=1;align={'left' if box.label.align == 'left' else 'center'};verticalAlign=top;"
            + f"spacing=0;spacingTop={top - box.y};spacingLeft={left};spacingRight={right};"
            + f"fontFamily={FONT_FAMILY};"
            + ("whiteSpace=wrap;" if attributes else ""),
            cell_ids.get(box.parent_id, LAYER_CELL),
            attributes,
        )
        if box.label.icon:
            icon_x, icon_y = icon_place(box)
            vertex(
                unique(cell_ids[box.id] + "_icon"),
                "",
                icon_x - box.x,
                icon_y - box.y,
                box.label.icon_size,
                box.label.icon_size,
                _drawio_image(box.label.icon),
                cell_ids[box.id],
                {"link": icon_link(box.label.icon)} if icon_link(box.label.icon) else None,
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
                # One line for each merged flow, as the picture shows them.
                "c4Description": _data(
                    label.label.rows[0][1].text
                    if label and relationship.get("description")
                    else relationship.get("description", "")
                ),
                "c4Technology": _data(relationship.get("technology", "")),
            } | _claim_attributes(relationship, evidence)
            if label:
                # An edge label has no box to wrap in; this div is as wide as the
                # measured label, plus slack for font differences.
                value = (
                    f'<div style="width:{label.label.text_width + 8}px;white-space:normal">'
                    f"{_html_rows(label.label)}</div>"
                )
        color, weight = edge_look(scene, edge)
        edge_id = unique(edge.id)
        edge_cell = cell(
            edge_id,
            value,
            f"endArrow={'none' if edge.kind == 'lifeline' else 'block'};"
            + (
                "dashed=1;dashPattern=4 4;"
                if _claimed(edge) and edge.kind not in {"lifeline", "response"}
                else f"dashed={int(edge.kind in {'lifeline', 'response'})};"
            )
            + f"rounded=1;arcSize={2 * BEND_RADIUS};strokeColor={color};strokeWidth={weight};endSize=5;"
            + (
                f"html=1;labelBackgroundColor={_backdrop(scene, label)};fontFamily={FONT_FAMILY};spacing=0;"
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
        if edge.step_at:
            # A child of the arrow, placed along its length, so it follows the arrow.
            text, half = _badge_text(edge.steps)
            badge = ET.SubElement(
                cell(
                    unique(edge_id + "_step"),
                    _html_line(text, TextLine(text, BODY, True, ON_DARK)),
                    f"rounded=1;arcSize=50;html=1;fillColor={PATH};strokeColor=#ffffff;strokeWidth=2;"
                    f"align=center;verticalAlign=middle;spacing=0;fontFamily={FONT_FAMILY};",
                    edge_id,
                    vertex="1",
                    connectable="0",
                ),
                "mxGeometry",
                x=str(2 * step_fraction(edge) - 1),
                width=str(2 * half),
                height=str(2 * BADGE),
                relative="1",
                attrib={"as": "geometry"},
            )
            ET.SubElement(badge, "mxPoint", x=str(-half), y=str(-BADGE), attrib={"as": "offset"})
    if scene.legend:
        width = scene.width - 2 * PAGE_MARGIN
        top = scene.key_y
        vertex(KEY_CELL, "", PAGE_MARGIN, top, width, scene.height - top, "group;connectable=0;")
        for index, item in enumerate(scene.legend):
            w, h = SWATCH
            x, y = item.x - PAGE_MARGIN, item.y - top
            if item.path:
                place, style = (x, y + h / 2 - 1, w, 2), f"line;strokeColor={PATH};strokeWidth=2.75;"
            elif item.icon:
                place, style = (x + (w - 20) / 2, y - 2, 20, 20), _drawio_image(item.icon)
            else:
                place = (x, y, w, h)
                style = _drawio_shape(SimpleNamespace(height=h), *_swatch(item), item.dashed)
            vertex(unique(f"{KEY_CELL}_swatch_{index}"), "", *place, style, KEY_CELL)
            line = TextLine(item.text, BODY, False, MUTED)
            vertex(
                unique(f"{KEY_CELL}_text_{index}"),
                _html_lines([line]),
                x + w + 8,
                y + (h - line.height) / 2,
                line.width + 8,
                line.height,
                f"text;html=1;align=left;verticalAlign=top;spacing=0;fontFamily={FONT_FAMILY};",
                KEY_CELL,
            )
    return ET.tostring(mxfile, encoding="unicode")


# Visio (.vsdx): an OPC package of Visio 2013+ XML parts. Scene pixels are 1/96 inch.
VISIO_NS = "http://schemas.microsoft.com/office/visio/2012/main"
OFFICE_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
VISIO_REL = "http://schemas.microsoft.com/visio/2010/relationships"
PACKAGE_REL = "http://schemas.openxmlformats.org/package/2006/relationships"
# Visio cannot embed a font. Arial is on every Windows computer and is narrower than Inter,
# so text measured in Inter fits.
VISIO_FONT = "Arial"
LINE_WEIGHT = 1.5 / 96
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
    left: float | None = None,
    pin: tuple[float, float] | None = None,
    angle: float = 0,
    angle_formula: str | None = None,
) -> None:
    """One editable text block; each pre-wrapped TextLine is a paragraph.

    `left` starts left-aligned text that many pixels from the shape's left edge.
    Otherwise the block is centred in the shape unless `pin` gives its centre in the shape's local
    inches, and `angle` turns it against the shape's own rotation; `angle_formula` lets
    Visio recompute that angle when the shape is edited.
    """
    if not lines:
        return
    # Lines are already wrapped to the scene's font metrics. A wider text block keeps a
    # substituted font (Arial not installed) from wrapping them again.
    w, h = width / 96, height / 96
    block = w * 1.25 + 0.5
    px, py = pin or (w / 2 if left is None else left / 96, h / 2)
    _cells(
        shape,
        (
            ("TxtPinX", px),
            ("TxtPinY", py),
            ("TxtWidth", block),
            ("TxtHeight", h),
            ("TxtLocPinX", block / 2 if left is None else 0),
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
    for index, line in enumerate(lines):
        row = ET.SubElement(character, "Row", IX=str(index))
        _cells(row, (("Font", VISIO_FONT), ("Color", line.color), ("Style", int(line.bold))))
        _cell(row, "Size", line.font / 96, "PT")
        row = ET.SubElement(paragraph, "Row", IX=str(index))
        _cells(row, (("HorzAlign", 1 if left is None else 0), ("SpBefore", 0), ("SpAfter", 0)))
        _cell(row, "SpLine", line.height / 96, "PT")
    text = ET.SubElement(shape, "Text")
    for index, line in enumerate(lines):
        ET.SubElement(text, "cp", IX=str(index))
        ET.SubElement(text, "pp", IX=str(index)).tail = line.text + (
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
            ("LineWeight", LINE_WEIGHT),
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
    layers = [0] if status == "observed" else [1] if claim_cue({"status": status}) else []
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
    drawn = {b.label.icon for b in scene.boxes} | {item.icon for item in scene.legend}
    used = sorted(name for name in drawn if name in icons)
    media = {name: f"rId{i + 1}" for i, name in enumerate(used)}
    ids = iter(range(1, 10**9))
    # Visio looks shape names up without regard to case, so `title` would meet `Title`.
    names = {"title", "subtitle"}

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

    def stroke(shape, color, pattern, fill=None, weight=1.5):
        _cell(shape, "LineWeight", weight / 96, "PT")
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

    def outline(shape, size, kind) -> None:
        """The geometry of a card, frame, legend swatch or step number."""
        geometry = ET.SubElement(shape, "Section", N="Geometry", IX="0")
        _cells(geometry, (("NoFill", 0), ("NoLine", 0)))
        if kind == "cylinder":
            w, h, cap = size.width / 96, size.height / 96, min(CYLINDER_CAP, size.height / 4) / 96
            _row(geometry, "MoveTo", 1, X=0, Y=h - cap)
            _row(geometry, "LineTo", 2, X=0, Y=cap)
            _row(geometry, "EllipticalArcTo", 3, X=w, Y=cap, A=w / 2, B=0, C=0, D=w / 2 / cap)
            _row(geometry, "LineTo", 4, X=w, Y=h - cap)
            _row(geometry, "LineTo", 5, X=0, Y=h - cap)
            rim = ET.SubElement(shape, "Section", N="Geometry", IX="1")
            _cells(rim, (("NoFill", 0), ("NoLine", 0)))
            _row(rim, "Ellipse", 1, X=w / 2, Y=h - cap, A=w, B=h - cap, C=w / 2, D=h)
        else:
            radius = min(PILL_RADIUS if kind == "pill" else CARD_RADIUS, size.height / 2)
            _cell(shape, "Rounding", radius / 96)
            _rectangle(geometry)

    def picture(name, x, y, size, layers=""):
        _, image = shape2d(x, y, size, size, kind="Foreign")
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
        if icon_link(name):
            links = ET.SubElement(image, "Section", N="Hyperlink")
            _cell(ET.SubElement(links, "Row", N="Row_1"), "Address", icon_link(name))
        foreign = ET.SubElement(image, "ForeignData", ForeignType="Bitmap", CompressionType="PNG")
        ET.SubElement(foreign, "Rel", {"r:id": media[name]})

    y = PAGE_MARGIN - 8
    for name, font in (("Title", TITLE), ("Subtitle", SUBTITLE)):
        lines = [line for _, line in _header_lines(scene) if line.font == font]
        if lines:
            size = (scene.width - 2 * PAGE_MARGIN, sum(line.height for line in lines))
            _, header = shape2d(PAGE_MARGIN, y, *size, name=name)
            text_only(header)
            _text(header, lines, *size, top=0, left=0)
            y += size[1]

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
        if box.role == "panel-title" or shape_kind == "figure":
            text_only(shape)
        else:
            stroke(shape, line_color, DOTTED if _claimed(box) else SOLID, fill)
        if box.role != "panel-title":
            _cell(shape, "ObjType", 1)
            outline(shape, box, shape_kind)
        # The same place as in _placements(), so text lands where the SVG puts it.
        text_x, text_y = text_place(box)
        _text(
            shape,
            box.label.lines,
            box.width,
            box.height,
            top=text_y - box.y,
            left=text_x - box.x if box.label.align == "left" else None,
        )
        if box.label.icon in media:
            picture(box.label.icon, *icon_place(box), box.label.icon_size, layers)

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
        color, weight = edge_look(scene, edge)
        pattern = DASHED if dashed else DOTTED if _claimed(edge) else SOLID
        stroke(shape, color, pattern, weight=weight)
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
            # the connector. A background in the colour behind it covers the line underneath.
            cx, cy = (b.x + b.width / 2) / 96, (page_height - b.y - b.height / 2) / 96
            dx, dy = cx - bx, cy - by
            _cells(shape, (("TextBkgnd", _backdrop(scene, b)), ("TextBkgndTrans", 0)))
            _text(
                shape,
                b.label.lines,
                b.width,
                b.height,
                top=(b.height - b.label.height) / 2,
                pin=(dx * cos + dy * sin, dy * cos - dx * sin),
                angle=-angle,
                # Keeps the text horizontal when a moved end turns the connector.
                angle_formula="-Angle",
            )

        if edge.step_at:
            step_text, half = _badge_text(edge.steps)
            x, y = edge.step_at
            _, badge = shape2d(x - half, y - BADGE, 2 * half, 2 * BADGE, name=unique(edge.id + "-step"))
            for cell_name, offset in (("X", x / 96 - bx), ("Y", (page_height - y) / 96 - by)):
                # Follows the start of the connector when that moves.
                pin = badge.find(f"Cell[@N='Pin{cell_name}']")
                pin.set("F", f"Sheet.{ident}!Begin{cell_name}{offset:+.6f}")
            stroke(badge, "#ffffff", SOLID, PATH, 2)
            outline(badge, SimpleNamespace(width=2 * half, height=2 * BADGE), "pill")
            line = TextLine(step_text, BODY, True, ON_DARK)
            _text(badge, [line], 2 * half, 2 * BADGE, top=(2 * BADGE - line.height) / 2)

    for item in scene.legend:
        w, h = SWATCH
        name = "Legend: " + item.text
        if item.path:
            _, swatch = shape2d(item.x, item.y + h / 2 - 1.4, w, 2.8, name=unique(name))
            stroke(swatch, PATH, NO_LINE, PATH)
            outline(swatch, SimpleNamespace(width=w, height=2.8), "rect")
        elif item.icon:
            if item.icon in media:
                picture(item.icon, item.x + (w - 20) / 2, item.y - 2, 20)
        else:
            kind, line_color, fill = _swatch(item)
            _, swatch = shape2d(item.x, item.y, w, h, name=unique(name))
            stroke(swatch, line_color, DOTTED if item.dashed else SOLID, fill)
            outline(swatch, SimpleNamespace(width=w, height=h), kind)
        line = TextLine(item.text, BODY, False, MUTED)
        size = (line.width + 8, line.height)
        _, text = shape2d(item.x + w + 8, item.y + (h - line.height) / 2, *size, name=unique(name + " text"))
        text_only(text)
        _text(text, [line], *size, top=0, left=0)
    if connects:
        section = ET.SubElement(page_xml, "Connects")
        for attrs in connects:
            ET.SubElement(section, "Connect", attrs)
    for shape in shapes:
        shape[:] = sorted(shape, key=lambda part: SHAPE_PART_ORDER.get(part.tag, 5))
    return _vsdx_package(scene, page_xml, media, icons)
