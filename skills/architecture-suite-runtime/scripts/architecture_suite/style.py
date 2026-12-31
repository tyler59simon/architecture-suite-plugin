"""The visual language and measured wrapping shared by every exporter; no label truncation."""

from __future__ import annotations
from dataclasses import dataclass, field, replace
from functools import lru_cache
import math
import re
import unicodedata
from PIL import ImageFont
from .lanes import flow_steps
from .model import EXTERNAL_KINDS
from .aws import ASSETS, LOGOS, catalog, icon_available, icon_provider, product_logo, service_label, short_label
from .safety import safe_text

INK, MUTED, WARN, ON_DARK, LINE = "#0f172a", "#52607a", "#b45309", "#ffffff", "#64748b"
FONT_FAMILY = "Inter"
# Text sizes in px. Names and titles are semibold.
TITLE, SUBTITLE, NAME, FRAME, BODY = 24, 15, 16, 14, 13
SEMIBOLD = 600
CARD_TEXT = 210  # a card's widest text line
EDGE_TEXT = 170  # an arrow label's widest text line
DETAILS = ("standard", "full")


@dataclass(frozen=True)
class Look:
    """How much a view says. `detail` standard shows a name and one line; full adds every
    description and protocol. `describe` adds descriptions to a standard view.
    `expand_zones` draws every availability zone, also when several hold the same things.
    `logos` draws product logos (Python, Django) on containers without a cloud icon."""

    detail: str = "standard"
    describe: bool = False
    expand_zones: bool = False
    logos: bool = True

    @property
    def full(self) -> bool:
        return self.detail == "full"


STANDARD = Look()

CYLINDER_CAP = 8  # elliptical cap radius, px
CAP_PAD = 10  # extra label inset so text clears the top cap


@dataclass(frozen=True)
class Visual:
    kind: str
    shape: str  # rect | cylinder | pill | figure (an icon and text without an outline)
    stroke: str
    fill: str


# One look for each role. Data stores, queues, people and outside systems are recognisable
# by shape as well as by colour.
_CARD = "#ffffff"
ROLES = {
    "person": Visual("person", "figure", "#1e3a8a", _CARD),
    "trigger": Visual("trigger", "figure", "#1e3a8a", _CARD),
    "system": Visual("system", "rect", "#1e3a8a", "#1e3a8a"),
    "external": Visual("external", "rect", "#94a3b8", "#f1f5f9"),
    "service": Visual("service", "rect", "#7ba4f4", _CARD),
    "component": Visual("component", "rect", "#a9c3f7", _CARD),
    "code": Visual("code", "rect", "#cbd5e1", _CARD),
    "network": Visual("network", "rect", "#94a3b8", _CARD),
    "database": Visual("database", "cylinder", "#4d9c69", "#f3fbf6"),
    "storage": Visual("storage", "cylinder", "#3f948d", "#f1fafa"),
    "messaging": Visual("messaging", "pill", "#dd8452", "#fff8f3"),
    "ml": Visual("ml", "rect", "#ab7bdc", "#fbf7ff"),
    "security": Visual("security", "rect", "#dc7676", "#fff6f6"),
}
# What a cloud service or a technology is. Never matched against an element's name: a
# Lambda function called "Archive" is not storage, and a KMS "Key Store" is not a database.
KIND_PATTERNS = (  # order matters: storage before database
    ("storage", r"cloud[-_ ]storage|\bs3\b|simple[-_ ]storage|filestore|\befs\b|object stor(?:e|age)|bucket|\bblob\b|hyperdisk|persistent[-_ ]disk|azure[-_ ]files|azure-storage-accounts|data[-_ ]lake[-_ ]storage|\badls\b|\bminio\b"),
    ("database", r"spanner|\bsql\b|cloudsql|bigtable|bigquery|firestore|datastore|dynamodb|\brds\b|aurora|redshift|alloydb|memorystore|elasticache|documentdb|neptune|timestream|cosmos|synapse|database|\bdb\b|warehouse|redis|postgres|mysql|mariadb|mongo|cassandra|sqlite|snowflake|elasticsearch|opensearch"),
    ("messaging", r"pub[-_ /]?sub|\bsqs\b|simple[-_ ]queue|\bsns\b|simple[-_ ]notification|eventbridge|kinesis|kafka|\bmsk\b|\bqueue\b|\btopic\b|event bus|eventarc|cloud[-_ ]tasks|\bmq\b|rabbitmq|\bnats\b|service[-_ ]bus|event[-_ ]hubs?\b|event[-_ ]grid"),
    ("ml", r"vertex|sagemaker|bedrock|automl|ai[-_ ]platform|openai|machine[-_ ]learning|cognitive[-_ ]services|ai[-_ ]services|ai[-_ ]foundry"),
    ("security", r"\biam\b|\bkms\b|key[-_ ]management|secret|armor|\bwaf\b|cognito|shield|identity|key[-_ ]vault|\bentra\b|defender|sentinel"),
)
# A technology that only uses such a product ("Kafka consumer", "Redis client") is a service.
USER_OF = re.compile(r"\b(?:client|consumer|producer|driver|worker|service|api|app|sdk|library)\b", re.I)
SERVICE_GLYPHS = (  # which glyph a plain service without an official icon gets
    ("mobile", r"\bandroid\b|\bios\b|swiftui|flutter|react native|mobile"),
    ("browser", r"react|angular|\bvue\b|svelte|next\.js|single-page|browser|\bspa\b|web app|html"),
    ("function", r"lambda|serverless|cloud functions?|azure functions?"),
    ("worker", r"batch|\bcron|\bjobs?\b|worker|consumer|celery|airflow"),
)
FRAME_STYLES = {  # (stroke, fill); nested frames alternate between white and a pale tint
    "software_system": ("#8fb0f5", "#f5f8ff"),
    "container": ("#8fb0f5", "#f5f8ff"),
    "component": ("#a9c3f7", "#f8faff"),
    "group": ("#cbd5e1", "#ffffff"),
    "cloud": ("#94a3b8", "#ffffff"),
    "organization": ("#cbd5e1", "#f8fafc"),
    "account": ("#cbd5e1", "#f8fafc"),
    "folder": ("#cbd5e1", "#f8fafc"),
    "project": ("#a9c3f7", "#f5f8ff"),
    "tenant": ("#cbd5e1", "#f8fafc"),
    "management-group": ("#cbd5e1", "#f8fafc"),
    "subscription": ("#a9c3f7", "#f5f8ff"),
    "resource-group": ("#cbd5e1", "#ffffff"),
    "region": ("#94a3b8", "#ffffff"),
    "vpc": ("#8cc3a0", "#f4fbf6"),
    "vnet": ("#8cc3a0", "#f4fbf6"),
    "availability-zone": ("#b6c2d2", "#ffffff"),
    "zone": ("#b6c2d2", "#ffffff"),
    "subnet": ("#a9c3f7", "#f5f8ff"),
    "cluster": ("#e9b48f", "#fffaf6"),
}


def _matched(text: str) -> str | None:
    return next((k for k, p in KIND_PATTERNS if re.search(p, text, re.I)), None)


def element_role(element: dict) -> str:
    """What an element is, from its type, its cloud service and its technology."""
    kind = element.get("type")
    if kind == "software_system":
        return "external" if element.get("external") else "system"
    if kind in {"person", "trigger", "code"}:
        return kind
    plain = {"component": "component", "infrastructure_node": "network"}.get(kind, "service")
    service = (element.get("cloud") or {}).get("service")
    if service or element.get("kind") in {"waf", "firewall"}:
        return _matched(service or "waf") or plain
    main = re.split(r"[,;(]| with | and ", str(element.get("technology", "")))[0]
    return plain if USER_OF.search(main) else _matched(main) or plain


def element_visual(element: dict | None) -> Visual | None:
    """The role's look for a model element; None for anything else (a group, a title)."""
    known = {"person", "trigger", "software_system", "container", "component", "code", "infrastructure_node"}
    if not element or element.get("type") not in known:
        return None
    look = ROLES[element_role(element)]
    if element.get("neighbour"):  # on another group's page: same shape, grey
        return replace(look, stroke="#cbd5e1", fill="#f8fafc")
    return look


def element_logo(element: dict) -> str | None:
    """The product logo of a container that has no icon of its own and no cloud icon. Other
    elements get none: a component repeats its container's technology."""
    cloud = element.get("cloud") or {}
    if element.get("type") != "container" or element.get("icon") or element.get("neighbour"):
        return None
    if cloud.get("icon", True) and icon_available(cloud.get("service")):
        return None
    return product_logo(str(element.get("technology", "")))


def element_icon(element: dict, logos: bool = False) -> str | None:
    """The icon a card draws: the one its plan names, else the official service icon, else
    (with `logos`) its product's logo, else the suite's glyph for its role."""
    if element.get("icon"):
        return f"Suite-{element['icon']}"
    cloud = element.get("cloud") or {}
    if cloud.get("icon", True) and icon_available(cloud.get("service")):
        return cloud["service"]
    if element.get("type") == "code":
        return None  # a class card is its member list
    if logos and element_logo(element):
        return element_logo(element)
    role = element_role(element)
    glyph = {"trigger": element.get("kind", "event")}.get(role, role)
    if role == "service":
        technology = str(element.get("technology", ""))
        glyph = next((g for g, p in SERVICE_GLYPHS if re.search(p, technology, re.I)), role)
    return f"Suite-{glyph}"


# Official icons of deployment boundaries; where a cloud has none, the suite's glyph.
BOUNDARY_ICONS = {
    "aws": {
        "cloud": "AWS-Cloud-logo_32",
        "account": "AWS-Account_32",
        "region": "Region_32",
        "vpc": "Virtual-private-cloud-VPC_32",
    },
    "gcp": {"project": "GCP-Legacy-project", "vpc": "GCP-Legacy-virtual_private_cloud"},
    "azure": {
        "management-group": "Azure-Management-Groups",
        "subscription": "Azure-Subscriptions",
        "resource-group": "Azure-Resource-Groups",
        "vnet": "Azure-Virtual-Networks",
        "subnet": "Azure-Subnet",
    },
}
BOUNDARY_GLYPHS = {
    "cloud": "cloud", "region": "site", "availability-zone": "site", "zone": "site",
    "vpc": "network", "vnet": "network", "subnet": "network", "device": "device",
    "execution-environment": "service", "cluster": "service", "off-cloud": "site",
}


def boundary_icon(node: dict) -> str | None:
    """The small icon in a frame's title; None for a group, which is only a heading."""
    if node.get("type") in {"software_system", "container", "component"}:
        return element_icon(node)
    if node.get("type") in {None, "group"}:
        return None
    official = BOUNDARY_ICONS.get(node.get("provider"), {}).get(node["type"])
    if icon_available(official):
        return official
    return f"Suite-{BOUNDARY_GLYPHS.get(node['type'], 'boundary')}"


def box_style(box) -> tuple[str, str, str]:
    """(shape, stroke, fill) for a scene box, shared by every exporter."""
    element = box.element or {}
    if box.role == "frame":
        return "rect", *FRAME_STYLES.get(element.get("type"), ("#cbd5e1", "#f8fafc"))
    visual = element_visual(element)
    if visual:
        # Logo terms (OpenSearch) ask for a white background.
        logo = (box.label.icon or "").startswith("Logo-")
        return visual.shape, visual.stroke, _CARD if logo else visual.fill
    return "rect", "#cbd5e1", "#ffffff"


@lru_cache(maxsize=32)
def _font(size: int, bold: bool = False):
    # Pin the basic engine: Pillow picks Raqm when libraqm/fribidi is present (common on
    # Linux), which measures differently and would make wrapping depend on the host.
    return ImageFont.truetype(
        str(ASSETS / ("font-semibold.ttf" if bold else "font.ttf")), size, layout_engine=ImageFont.Layout.BASIC
    )


# SVGs embed Inter subsets (assets/font*-embed.woff, built by tools/setup_assets.py) that
# covers Latin up to U+017F. Other characters render in a fallback font, so they are
# measured with a conservative bound.
EMBEDDED_MAX = 0x017F


def _fallback(c: str) -> bool:
    return ord(c) > EMBEDDED_MAX


def text_width(text: str, font_px: int = 13, *, bold: bool = False) -> int:
    font = _font(font_px, bold)
    measured = font.getlength(text)
    if any(_fallback(c) for c in text):
        # Bound fallback glyphs (Greek, Cyrillic, CJK, Arabic, emoji) conservatively so
        # local font substitution cannot overflow a measured card.
        fallback_bound = sum(
            max(
                font.getlength(c),
                font_px * (2 if unicodedata.east_asian_width(c) in {"W", "F"} else 1.3),
            )
            if _fallback(c)
            else font.getlength(c)
            for c in text
        )
        measured = max(measured, fallback_bound)
    return math.ceil(measured + 1)


def line_height(font_px: int) -> int:
    return round(font_px * 1.4)


_BREAK_AFTER = " /-_.,;:"


def _tokens(paragraph: str) -> list[str]:
    """Split into words; keep each break character attached to the token it ends."""
    tokens, current = [], ""
    for char in paragraph:
        current += char
        if char in _BREAK_AFTER:
            tokens.append(current)
            current = ""
    if current:
        tokens.append(current)
    return tokens


def wrap_to_width(text: str, width: int, font_px: int = 13, *, bold: bool = False) -> list[str]:
    """Word-aware wrapping; a single token wider than the line is split by character."""
    if width < font_px * 2:
        raise ValueError("Label width is too small")
    lines = []
    for paragraph in safe_text(text).splitlines() or [""]:
        current = ""
        for token in _tokens(paragraph):
            if not current or text_width((current + token).rstrip(), font_px, bold=bold) <= width:
                current += token
                if text_width(current.rstrip(), font_px, bold=bold) <= width:
                    continue
            else:
                lines.append(current.rstrip())
                current = token.lstrip()
                if text_width(current.rstrip(), font_px, bold=bold) <= width:
                    continue
            # Oversized single token: fall back to character breaks.
            pending, current = current, ""
            for char in pending:
                if current and text_width(current + char, font_px, bold=bold) > width:
                    lines.append(current.rstrip())
                    current = char.lstrip()
                else:
                    current += char
        lines.append(current.rstrip())
    return lines


@dataclass(frozen=True)
class TextLine:
    text: str
    font: int = 13
    bold: bool = False
    color: str = INK

    @property
    def height(self) -> int:
        return line_height(self.font)

    @property
    def width(self) -> int:
        return text_width(self.text, self.font, bold=self.bold)


@dataclass
class Label:
    """Measured text with an optional icon: beside left-aligned text, above centred text.
    `rows` holds the Draw.io template of each logical row, before wrapping."""

    lines: list[TextLine] = field(default_factory=list)
    icon: str | None = None
    icon_size: int = 32
    top_pad: int = 0
    align: str = "left"
    rows: list[tuple[str, TextLine]] = field(default_factory=list)

    ICON_GAP = 10

    @property
    def text_width(self) -> int:
        return max((ln.width for ln in self.lines), default=0)

    @property
    def text_height(self) -> int:
        return sum(ln.height for ln in self.lines)

    @property
    def beside(self) -> bool:
        return bool(self.icon) and self.align == "left"

    @property
    def width(self) -> int:
        if self.beside:
            return self.icon_size + self.ICON_GAP + self.text_width
        return max(self.text_width, self.icon_size if self.icon else 0)

    @property
    def height(self) -> int:
        if self.beside:
            return max(self.icon_size, self.text_height) + self.top_pad
        return self.text_height + (self.icon_size + 6 if self.icon else 0) + self.top_pad

    def unwrapped(self) -> str:
        """The text without line breaks added for width, for formats that wrap it themselves."""
        return safe_text("\n".join(row.text for _, row in self.rows)) or self.plain()

    def plain(self) -> str:
        return "\n".join(ln.text for ln in self.lines)


NO_CALLER = "Caller not confirmed"
CLAIM_CUES = {"inferred": "Not confirmed", "proposed": "Planned", "unknown": "Not confirmed"}


def instances_text(node: dict) -> str:
    """A deployment node's instance count as frame text ("3 instances"); empty for one."""
    count = node.get("instances")
    return f"{count} instances" if count not in (None, "1") else ""


# One line under the title replaces the same cue on every card.
DRAFT_BANNERS = {
    "Not confirmed": "Draft: nothing in this diagram is confirmed yet",
    "Planned": "Planned: everything in this diagram is a proposal",
}
# The same for a deployment whose parts are known, but not where they run.
PLACEMENT_BANNERS = {
    "Not confirmed": "Draft: no source confirms where these parts run",
    "Planned": "Planned: where these parts run is a proposal",
}


def claim_cue(item: dict) -> str:
    """Text cue for an element or arrow whose claim is not observed; empty when it is
    observed or not stated, or when the diagram's banner says it."""
    return "" if item.get("in_draft") else CLAIM_CUES.get(item.get("status"), "")


def service_name(element: dict) -> str:
    """The full product name of the cloud service an element names; empty without one."""
    service = (element.get("cloud") or {}).get("service")
    return service_label(service) if service and icon_provider(service) != "suite" else ""


def service_caption(element: dict) -> str:
    """The product name printed on a card, as Microsoft's icon terms ask for Azure and the
    suite does for every cloud; empty when the element's name already says it."""
    if not service_name(element):
        return ""
    caption = short_label(element["cloud"]["service"])
    product = re.sub(r"^(?:Amazon|AWS|Azure|Google)\s+", "", caption)
    return "" if product.casefold() in element.get("name", "").casefold() else caption


def _says(text: str, word: str) -> bool:
    return bool(re.search(rf"(?<!\w){re.escape(word)}(?!\w)", text, re.I))


def kind_text(element: dict) -> str:
    """Whose an external system is, or what kind of trigger starts a flow when its name and
    technology do not say; empty for anything else."""
    if element.get("external"):
        return EXTERNAL_KINDS.get(element.get("kind"), "")
    if element.get("type") != "trigger" or summary_parts(element)[0] or _says(element["name"], element["kind"]):
        return ""
    return element["kind"].capitalize()


def summary_parts(element: dict, *, inherited: str = "") -> tuple[str, str]:
    """(technology, service) of a card's one line, each empty when it repeats the other,
    the name, or the technology of the scope around the card (`inherited`)."""
    technology, service = element.get("technology", ""), service_caption(element)
    if element.get("type") == "code":
        technology = element.get("kind", "") if element.get("kind") != "class" else ""
    if technology and (technology == inherited or technology.casefold() == element["name"].casefold()):
        technology = ""
    if service and technology:
        if _says(technology, service.split()[-1]) or technology.casefold() in service.casefold():
            technology = ""
    return technology, service


def element_label(element: dict, look: Look = STANDARD, *, inherited: str = "") -> Label:
    """A card's text: its name, one muted line, then what `look` asks for."""
    role = element_role(element)
    dark = role == "system"
    ink, muted = (ON_DARK, "#dbe6ff") if dark else (INK, MUTED)
    technology, service = summary_parts(element, inherited=inherited)
    kind = kind_text(element)  # no attribute of its own, so the template has the words
    summary = " · ".join(x for x in (kind, technology, service) if x)
    template = " · ".join(
        t for t, x in ((kind, kind), ("%c4Technology%", technology), ("%c4Service%", service)) if x
    )
    if element.get("type") == "code":
        template = summary  # the kind, which is no attribute of its own
    rows = [("%c4Name%", TextLine(element["name"], NAME, True, ink))]
    line = TextLine(summary, BODY, False, muted)
    if technology and service and line.width > CARD_TEXT:  # too wide: break between the two
        rows += [
            ("%c4Technology%", TextLine(technology, BODY, False, muted)),
            ("%c4Service%", TextLine(service, BODY, False, muted)),
        ]
    elif summary:
        rows.append((template, line))
    if (look.full or look.describe) and element.get("description"):
        rows.append(("%c4Description%", TextLine(element["description"], BODY, False, muted)))
    rows += [("", TextLine(member, BODY, False, ink)) for member in element.get("members", [])]
    notes = ["Shown twice"] if element.get("shown_twice") else element.get("notes", [])
    rows += [("", TextLine(note, BODY, False, muted)) for note in notes]
    if element.get("unstarted"):
        rows.append(("", TextLine(NO_CALLER, BODY, True, ON_DARK if dark else WARN)))
    cue = claim_cue(element)
    if cue:
        rows.append(("", TextLine(cue, BODY, True, WARN)))
    lines = [
        TextLine(text, row.font, row.bold, row.color)
        for _, row in rows
        for text in wrap_to_width(
            row.text, 320 if role == "code" else CARD_TEXT, row.font, bold=row.bold
        )
    ]
    shape = ROLES[role].shape
    icon = element_icon(element, look.logos)
    size = 44 if shape == "figure" else 32
    if icon and icon.startswith("Logo-"):
        size = catalog(LOGOS)[icon].get("size", size)
    return Label(
        lines,
        icon=icon,
        icon_size=size,
        top_pad=CAP_PAD if shape == "cylinder" else 0,
        align="center" if shape == "figure" else "left",
        rows=rows,
    )


def frame_label(node: dict) -> Label:
    """A frame's title: its name, instance count and claim, for the frame's top left."""
    rows = [("%c4Name%", TextLine(node["name"], FRAME, True, INK))]
    if instances_text(node):
        rows.append(("", TextLine(instances_text(node), BODY, False, MUTED)))
    rows += [("", TextLine(note, BODY, False, MUTED)) for note in node.get("notes", [])]
    if claim_cue(node):
        rows.append(("", TextLine(claim_cue(node), BODY, True, WARN)))
    lines = [
        TextLine(text, row.font, row.bold, row.color)
        for _, row in rows
        for text in wrap_to_width(row.text, 260, row.font, bold=row.bold)
    ]
    return Label(lines, icon=boundary_icon(node), icon_size=20, rows=rows)


PATH, SIDE = "#1e3a8a", "#8593a8"  # the numbered main path, and the arrows beside it


def edge_label(relationship: dict, look: Look = STANDARD) -> Label | None:
    """An arrow's text: what it does, one line for each merged flow; the protocol only in
    full detail. None when a deployment link says nothing."""
    text = relationship.get("description", "")
    flows = relationship.get("flows") or []
    parts = list(dict.fromkeys(f["description"] for f in flows if f.get("description")))
    if "; ".join(parts) != text:
        parts = [text] if text else []
    color = INK if flow_steps(relationship) else MUTED
    rows = [("%c4Description%", TextLine("\n".join(parts), BODY, False, color))] if parts else []
    if look.full and relationship.get("technology"):
        rows.append(("[%c4Technology%]", TextLine(f"[{relationship['technology']}]", BODY, False, color)))
    if relationship.get("say_claim") and claim_cue(relationship):
        rows.append(("", TextLine(claim_cue(relationship), BODY, False, WARN)))
    if not rows:
        return None
    return Label(
        [
            TextLine(line, BODY, False, row.color)
            for _, row in rows
            for line in wrap_to_width(row.text, EDGE_TEXT, BODY)
        ],
        align="center",
        rows=rows,
    )
