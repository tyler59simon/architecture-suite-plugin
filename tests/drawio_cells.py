"""Read a Draw.io file the way draw.io does: an <object> lends its id, label and data
to the mxCell inside it, and a placeholder label shows the object's attributes."""

import re
import xml.etree.ElementTree as ET

PLACEHOLDER = re.compile(r"%(\w+)%")


def drawio_cells(xml: str) -> dict[str, tuple[dict, ET.Element]]:
    """Cell id -> (data, mxCell), in file order. Data holds `label` and any attributes."""
    root = ET.fromstring(xml).find("diagram/mxGraphModel/root")
    cells = {}
    for item in root:
        if item.tag == "object":
            cells[item.get("id")] = (dict(item.attrib), item.find("mxCell"))
        else:
            cells[item.get("id")] = ({"label": item.get("value", "")}, item)
    return cells


def label_html(data: dict) -> str:
    label = data.get("label", "")
    if data.get("placeholders") == "1":
        label = PLACEHOLDER.sub(lambda m: data.get(m.group(1), m.group(0)), label)
    return label


def label_text(data: dict) -> str:
    """The text draw.io shows, words separated by single spaces."""
    text = label_html(data).replace("<br>", " ")
    return " ".join(" ".join(ET.fromstring(f"<label>{text}</label>").itertext()).split())


def unresolved(data: dict) -> set[str]:
    """Placeholders in the label that name no attribute (draw.io would show them as typed)."""
    if data.get("placeholders") != "1":
        return set()
    return {name for name in PLACEHOLDER.findall(data.get("label", "")) if name not in data}
