"""Vendor the product logos whose owners allow this use (authorized setup download).

Usage: python tools/setup_product_logos.py [--from FOLDER]

Without --from it downloads each SOURCE; with it, it reads FOLDER/<name>.svg. Writes into the
runtime assets:
  assets/logos/              one SVG per product
  assets/logos-catalog.json  names, sizes, notices and file names
and refreshes provenance.json and manifest.json. Before you add a brand, read its terms and
record them in assets/licenses/PRODUCT-LOGOS.md: most brands ask for written permission.
"""

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "skills/architecture-suite-runtime/scripts"
sys.path.insert(0, str(RUNTIME))
from architecture_suite.aws import validate_svg  # noqa: E402
from build_manifest import main as build_manifest  # noqa: E402

ASSETS = RUNTIME / "architecture_suite/assets"
RETRIEVED = "2026-12-30"
# `names` are the technologies that get the logo. A framework is also found after its language
# ("TypeScript, Angular"). `size` is the drawn size where 32 px is too small: .NET asks for
# 50 px, and Django and Rails offer only wide wordmarks.
LOGOS = {
    "angular": {
        "label": "Angular",
        "names": ["Angular"],
        "framework": True,
        "source": "https://drive.google.com/uc?export=download&id=1NoCZIMFMP2xPTbjQ_WA8ZpH6mKUIuNcT",
        "sha256": "5f40a9d270fd5e8d2bb41102df7a4b88448aa81103ae0cc8b96faf0da7658993",
        "notice": "Angular logo by Google, CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/).",
    },
    "django": {
        "label": "Django",
        "names": ["Django"],
        "framework": True,
        "size": 50,
        "link": "https://www.djangoproject.com/",
        "source": "https://www.djangoproject.com/m/img/logos/django-logo-positive.svg",
        "sha256": "58f48afff7856ee6c25c38160ebd14552de71da2dfbf8eb668a3472e2bddbc4c",
        "notice": "Django and the Django logo are registered trademarks of Django Software Foundation.",
    },
    "dotnet": {
        "label": ".NET",
        "names": [".NET", ".NET Core"],
        "framework": True,
        "size": 50,
        "source": "https://raw.githubusercontent.com/dotnet/brand/main/logo/dotnet-logo.svg",
        "sha256": "f222062c4f59b7864163bd54d24fafc40f1e2f2513672e50bc08e5025d73e4e5",
        "notice": "The .NET logo is copyright of the .NET authors.",
    },
    "opensearch": {
        "label": "OpenSearch",
        "names": ["OpenSearch"],
        "source": "https://opensearch.org/wp-content/uploads/2025/01/opensearch_mark_default.svg",
        "sha256": "d89d0555a75fa2c745bfdd782589cc17ce596d3fd41e5008bef8ff3fec695bc8",
        "notice": "OpenSearch is a trademark of LF Projects, LLC.",
    },
    "php": {
        "label": "PHP",
        "names": ["PHP"],
        "size": 44,
        "source": "https://www.php.net/images/logos/new-php-logo.svg",
        "sha256": "2132ce6951ad588f001d6e17d7b8d6389de2f64d659c5eeb2615551ade79a9aa",
        "notice": "PHP logo by Colin Viebrock, CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/).",
    },
    "python": {
        "label": "Python",
        "names": ["Python"],
        "source": "https://s3.dualstack.us-east-2.amazonaws.com/pythondotorg-assets/media/files/python-logo-only.svg",
        "sha256": "baec8662a1461c2cacc326b54d2727cb2f1ce07ba02d00f5b826d035104f649f",
        "notice": '"Python" and the Python logos are trademarks or registered trademarks of the Python Software Foundation.',
    },
    "rails": {
        "label": "Ruby on Rails",
        "names": ["Ruby on Rails", "Rails"],
        "framework": True,
        "size": 50,
        "source": "https://raw.githubusercontent.com/rails/website/main/assets/images/logo.svg",
        "sha256": "c128e3f8cff46b4cf3a34dbc8c98959ec2342120e9a7f588058ce426cb97374b",
        "notice": "The Rails trademarks are the intellectual property of David Heinemeier Hansson, and exclusively licensed to the Rails Foundation.",
    },
    "supabase": {
        "label": "Supabase",
        "names": ["Supabase"],
        "source": "https://supabase.com/brand-assets/supabase-icon-green-transparent.svg",
        "sha256": "eb9ffcd100ad26228a578100ba7cbfc5b383e4995338d122abdc6a3b4d210ed3",
        "notice": "Supabase and the Supabase logo are trademarks of Supabase Inc.",
    },
}


def _square(text: str) -> str:
    """The same drawing centred on a square canvas: rasterizers align a wide file to the top."""
    root = re.search(r"<svg\b[^>]*>", text)[0]
    x, y, w, h = map(float, re.search(r'viewBox="([^"]*)"', root)[1].split())
    if w == h:
        return text
    side = max(w, h)
    box = f"{x - (side - w) / 2:g} {y - (side - h) / 2:g} {side:g} {side:g}"
    new = re.sub(r'viewBox="[^"]*"', f'viewBox="{box}"', root)
    for name in ("width", "height"):
        new = re.sub(rf'(\s){name}="[^"]*"', rf'\g<1>{name}="{side:g}"', new)
    return text.replace(root, new, 1)


def packed(name: str, data: bytes) -> bytes:
    """The official drawing in a file the runtime accepts. No shape or colour changes."""
    text = data.decode("utf-8-sig").replace("\r\n", "\n")
    entities = dict(re.findall(r'<!ENTITY\s+(\w+)\s+"([^"]*)">', text))
    text = re.sub(r"<!DOCTYPE.*?\]>\s*|<!DOCTYPE[^>\[]*>\s*", "", text, flags=re.S)
    for entity, value in entities.items():
        text = text.replace(f"&{entity};", value)
    if name == "python":
        # The file states its size in points and has no viewBox, which resvg refuses. The PSF
        # asks for a trademark sign beside the logo, so the viewBox leaves room for one.
        text = re.sub(r'\bwidth="83\.371017pt"', 'width="136"', text, count=1)
        text = re.sub(r'\bheight="101\.00108pt"', 'height="136" viewBox="0 0 136 136"', text, count=1)
        sign = '<path d="M113 100h9M117.500 100v11M125 111v-11l5 7 5-7v11" fill="none" stroke="#646464" stroke-width="1.800"/>'
        text = re.sub(r"</svg>\s*$", sign + "</svg>\n", text)
    return _square(text).encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--from", dest="folder", type=Path, help="folder with downloaded <name>.svg files")
    args = parser.parse_args()
    files, catalog = {}, {}
    for name, logo in LOGOS.items():
        if args.folder:
            data = (args.folder / f"{name}.svg").read_bytes()
        else:
            request = urllib.request.Request(logo["source"], headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(request, timeout=60) as response:
                data = response.read()
        digest = hashlib.sha256(data).hexdigest()
        if digest != logo["sha256"]:
            raise SystemExit(f"{name}: SHA-256 {digest} is not the reviewed file; look at it and its terms again")
        files[name] = packed(name, data)
        validate_svg(files[name])
        catalog[f"Logo-{name}"] = {
            "file": f"{name}.svg",
            **{k: v for k, v in logo.items() if k not in {"source", "sha256"}},
        }
    folder = ASSETS / "logos"
    folder.mkdir(exist_ok=True)
    for stale in folder.glob("*.svg"):
        stale.unlink()
    for name, data in files.items():
        (folder / f"{name}.svg").write_bytes(data)
    (ASSETS / "logos-catalog.json").write_bytes((json.dumps(catalog, indent=2) + "\n").encode())
    path = ASSETS / "provenance.json"
    provenance = json.loads(path.read_text(encoding="utf-8"))
    provenance["logos"] = {
        "retrieved": RETRIEVED,
        "files": {n: {"source": v["source"], "sha256": v["sha256"]} for n, v in LOGOS.items()},
    }
    path.write_bytes(json.dumps(provenance, indent=2).encode())
    build_manifest([], ASSETS)
    print(f"{len(files)} logos")


if __name__ == "__main__":
    main()
