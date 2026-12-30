"""Build the suite's own icons: one drawn glyph for every role an element can have.

    python tools/build_glyphs.py           # write assets/suite/*.svg and suite-catalog.json
    python tools/build_glyphs.py --check   # exit 1 if they differ; write nothing

The glyphs are original work under this repository's licence. They share the tile look of
the official cloud icons (white lines on a coloured square), so both kinds sit side by side.
Run tools/build_manifest.py afterwards.
"""

import argparse
import json
from pathlib import Path
import sys

ASSETS = Path(__file__).resolve().parents[1] / (
    "skills/architecture-suite-runtime/scripts/architecture_suite/assets"
)
NAVY, BLUE, GREEN, TEAL = "#1e3a8a", "#2563eb", "#15803d", "#0f766e"
ORANGE, PURPLE, RED, GREY = "#c2410c", "#7e22ce", "#b91c1c", "#475569"

# name -> (label, colour, drawing). Drawings use a 48 x 48 box, white 2.5 px round strokes.
GLYPHS = {
    "person": ("Person", NAVY, '<circle cx="24" cy="18" r="7"/><path d="M11 38c1.500-8 6.500-11 13-11s11.500 3 13 11"/>'),
    "system": ("System", BLUE, '<rect x="10" y="10" width="12" height="12" rx="2"/><rect x="26" y="10" width="12" height="12" rx="2"/><rect x="10" y="26" width="12" height="12" rx="2"/><rect x="26" y="26" width="12" height="12" rx="2"/>'),
    "external": ("External system", GREY, '<path d="M22 12h-8a3 3 0 0 0-3 3v19a3 3 0 0 0 3 3h19a3 3 0 0 0 3-3v-8M28 11h9v9M37 11 22 26"/>'),
    "service": ("Service", BLUE, '<path d="M24 10 36 17v14l-12 7-12-7V17zM12 17l12 7 12-7M24 24v14"/>'),
    "worker": ("Worker", BLUE, '<circle cx="24" cy="24" r="5"/><path d="M24 11v5M24 32v5M11 24h5M32 24h5M14.800 14.800l3.500 3.500M29.700 29.700l3.500 3.500M33.200 14.800l-3.500 3.500M18.300 29.700l-3.500 3.500"/>'),
    "function": ("Function", BLUE, '<path d="M20 11h-3a4 4 0 0 0-4 4v5a4 4 0 0 1-3 4 4 4 0 0 1 3 4v5a4 4 0 0 0 4 4h3M28 11h3a4 4 0 0 1 4 4v5a4 4 0 0 0 3 4 4 4 0 0 0-3 4v5a4 4 0 0 1-4 4h-3"/>'),
    "browser": ("Web app", BLUE, '<rect x="9" y="12" width="30" height="24" rx="3"/><path d="M9 19h30M14 15.500h.1M18 15.500h.1"/>'),
    "mobile": ("Mobile app", BLUE, '<rect x="15" y="9" width="18" height="30" rx="3"/><path d="M22 34h4"/>'),
    "component": ("Component", BLUE, '<rect x="15" y="11" width="22" height="26" rx="2"/><path d="M11 18h8M11 30h8"/>'),
    "code": ("Code", GREY, '<path d="m17 16-8 8 8 8M31 16l8 8-8 8M27 12l-6 24"/>'),
    "database": ("Database", GREEN, '<ellipse cx="24" cy="14" rx="12" ry="4.500"/><path d="M12 14v20c0 2.500 5.400 4.500 12 4.500S36 36.500 36 34V14M12 24c0 2.500 5.400 4.500 12 4.500S36 26.500 36 24"/>'),
    "cache": ("Cache", GREEN, '<path d="M26 10 13 27h10l-2 11 14-17H25z"/>'),
    "storage": ("Object storage", TEAL, '<path d="M10 14h28l-3.500 22a2.500 2.500 0 0 1-2.500 2H16a2.500 2.500 0 0 1-2.500-2zM12 22h24"/>'),
    "messaging": ("Queue or event stream", ORANGE, '<rect x="9" y="16" width="30" height="16" rx="3"/><path d="M17 16v16M25 16v16M33 16v16"/>'),
    "ml": ("Machine learning", PURPLE, '<circle cx="13" cy="17" r="3"/><circle cx="13" cy="31" r="3"/><circle cx="35" cy="24" r="3"/><circle cx="24" cy="12" r="3"/><circle cx="24" cy="36" r="3"/><path d="m16 16 5-3M16 32l5 3M26.500 14l6.500 7.500M26.500 34l6.500-7.500M16 18.500l16 5M16 29.500l16-5"/>'),
    "security": ("Security", RED, '<path d="M24 9 12 14v9c0 8 5 13 12 16 7-3 12-8 12-16v-9zM18.500 24l4 4 7-8"/>'),
    "schedule": ("Schedule", NAVY, '<circle cx="24" cy="24" r="14"/><path d="M24 15v9l6 4"/>'),
    "event": ("Event", NAVY, '<path d="M24 9v6M24 33v6M9 24h6M33 24h6"/><circle cx="24" cy="24" r="6"/>'),
    "webhook": ("Webhook", NAVY, '<path d="M9 24h22M23 15l9 9-9 9M39 11v26"/>'),
    "manual": ("Manual start", NAVY, '<path d="M17 11v26l20-13z"/>'),
    "device": ("Device", NAVY, '<rect x="14" y="14" width="20" height="20" rx="2"/><path d="M20 14V9M28 14V9M20 39v-5M28 39v-5M14 20H9M14 28H9M39 20h-5M39 28h-5"/>'),
    "network": ("Network service", GREY, '<circle cx="24" cy="13" r="4"/><circle cx="13" cy="34" r="4"/><circle cx="35" cy="34" r="4"/><path d="M24 17v7M24 24H13v6M24 24h11v6"/>'),
    "cloud": ("Cloud", GREY, '<path d="M16 34a7 7 0 0 1-.5-14A9.500 9.500 0 0 1 34 21.500 6.300 6.300 0 0 1 33 34z"/>'),
    "boundary": ("Boundary", GREY, '<rect x="10" y="10" width="28" height="28" rx="3" stroke-dasharray="5 4"/>'),
    "site": ("On-premises site", GREY, '<path d="M12 38V13h14v25M26 21h10v17M9 38h30M17 19h4M17 26h4M17 33h4"/>'),
}
ROUND = {"person", "schedule", "event", "webhook", "manual", "device"}  # who or what starts things


def files() -> dict[str, bytes]:
    out, catalog = {}, {}
    for name, (label, colour, drawing) in GLYPHS.items():
        radius = 24 if name in ROUND else 7
        svg = (
            '<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 48 48">'
            f'<rect width="48" height="48" rx="{radius}" fill="{colour}"/>'
            '<g fill="none" stroke="#ffffff" stroke-width="2.500" stroke-linecap="round" '
            f'stroke-linejoin="round">{drawing}</g></svg>\n'
        )
        out[f"suite/{name}.svg"] = svg.encode()
        catalog[f"Suite-{name}"] = {"file": f"{name}.svg", "label": label}
    out["suite-catalog.json"] = (json.dumps(catalog, indent=2) + "\n").encode()
    return out


def main(argv=None, assets=ASSETS):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="exit 1 if differs; write nothing")
    args = parser.parse_args(argv)
    stale = [n for n, d in files().items() if not (assets / n).is_file() or (assets / n).read_bytes() != d]
    if args.check:
        for name in stale:
            print("differs:", name, file=sys.stderr)
        return bool(stale)
    (assets / "suite").mkdir(exist_ok=True)
    for name, data in files().items():
        (assets / name).write_bytes(data)
    print(f"{len(GLYPHS)} glyphs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
