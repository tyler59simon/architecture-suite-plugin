"""Authorized setup downloads. Generation never calls this module."""

import hashlib
import io
import json
from pathlib import Path
import shutil
import sys
import urllib.request
import zipfile

from asset_names import icon_file_name
from build_manifest import main as build_manifest

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "skills/architecture-suite-runtime/scripts/architecture_suite/assets"
# Inter 4.1, pinned by checksum. The OFL permits embedding and redistribution.
FONT_URL = "https://github.com/rsms/inter/releases/download/v4.1/Inter-4.1.zip"
FONT_SHA256 = "9883fdd4a49d4fb66bd8177ba6625ef9a64aa45899767dde3d36aa425756b11e"
FONT_WEIGHTS = {"font": "Regular", "font-semibold": "SemiBold"}  # asset stem -> Inter weight
AWS_URL = "https://d1.awsstatic.com/onedam/marketing-channels/website/public/shared/architecture-icon-release/Icon-package_07312026.5846e92413caa21490223536cc97f1269e44fa92.zip"


def download(url):
    with urllib.request.urlopen(url, timeout=120) as response:
        return response.read()


# Characters the SVG embeds from the font; anything else falls back to Arial.
EMBED_UNICODES = (
    "U+0020-007E,U+00A0-017F,U+2000-206F,U+2190-21FF,U+00AB,U+00BB"
)


def build_font_embed():
    """Build the unhinted font subsets embedded in SVG, one for each weight.

    Needs fontTools (maintainer-only). The TTF files stay whole for Pillow text metrics.
    """
    from fontTools import subset

    for stem in FONT_WEIGHTS:
        options = subset.Options()
        options.flavor = "woff"
        options.hinting = False
        options.layout_features = ["kern", "mark", "mkmk", "ccmp"]
        options.notdef_outline = True
        options.name_IDs = [0, 1, 2, 3, 4, 5, 6, 13, 14]
        font = subset.load_font(str(ASSETS / f"{stem}.ttf"), options)
        subsetter = subset.Subsetter(options)
        subsetter.populate(unicodes=subset.parse_unicodes(EMBED_UNICODES))
        subsetter.subset(font)
        subset.save_font(font, str(ASSETS / f"{stem}-embed.woff"), options)


def install_fonts(archive: bytes):
    """Write the Inter weights and their licence from the pinned release archive."""
    if hashlib.sha256(archive).hexdigest() != FONT_SHA256:
        raise SystemExit("Inter archive checksum mismatch")
    with zipfile.ZipFile(io.BytesIO(archive)) as bundle:
        for stem, weight in FONT_WEIGHTS.items():
            (ASSETS / f"{stem}.ttf").write_bytes(bundle.read(f"extras/ttf/Inter-{weight}.ttf"))
        (ASSETS / "licenses/FONT-LICENSE.txt").write_bytes(
            bundle.read("LICENSE.txt").replace(b"\r\n", b"\n")
        )
    build_font_embed()


def main():
    ASSETS.mkdir(parents=True, exist_ok=True)
    (ASSETS / "licenses").mkdir(exist_ok=True)
    for name in ("elk.bundled.js", "LICENSE.md"):
        source = (
            ROOT / "node_modules/elkjs" / ("lib" if name.endswith("js") else "") / name
        )
        shutil.copyfile(
            source,
            ASSETS / (name if name.endswith("js") else "licenses/ELK-LICENSE.md"),
        )
    install_fonts(download(FONT_URL))
    archive = download(AWS_URL)
    aws_dir = ASSETS / "aws"
    aws_dir.mkdir(exist_ok=True)
    catalog = {}
    for stale in aws_dir.glob("*.svg"):
        stale.unlink()
    seen, names = set(), {}
    with zipfile.ZipFile(io.BytesIO(archive)) as bundle:
        for name in sorted(bundle.namelist()):
            # Keep all unique official SVGs, excluding macOS resource forks.
            if (
                name.endswith(".svg")
                and not name.startswith("__MACOSX/")
                and not Path(name).name.startswith("._")
            ):
                data = bundle.read(name)
                digest = hashlib.sha256(data).hexdigest()
                if digest in seen:
                    continue
                seen.add(digest)
                key = Path(name).stem.removesuffix("_64").removeprefix("Arch_")
                if key in catalog:
                    key += "-" + digest[:8]
                target = aws_dir / icon_file_name(data, names)
                target.write_bytes(data)
                catalog[key] = {"file": target.name, "archive_path": name}
    (ASSETS / "aws-catalog.json").write_text(
        json.dumps(catalog, indent=2), encoding="utf-8"
    )
    (ASSETS / "licenses/AWS-USAGE.md").write_text(
        "# AWS Architecture Icons\n\nOfficial package, released 2026-07-31.\nSource: "
        + AWS_URL
        + "\n\nAWS permits customers and partners to use the assets to create architecture diagrams. These are AWS trademarks, not covered by the runtime license. See https://aws.amazon.com/architecture/icons/ and https://aws.amazon.com/trademark-guidelines/ .\n",
        encoding="utf-8",
    )
    provenance = {
        "elk": {
            "version": "0.9.3",
            "source": "https://registry.npmjs.org/elkjs/-/elkjs-0.9.3.tgz",
            "license": "EPL-2.0",
        },
        "font": {"source": FONT_URL, "license": "OFL-1.1", "archive_sha256": FONT_SHA256},
        "aws": {
            "source": AWS_URL,
            "release": "2026-07-31",
            "archive_sha256": hashlib.sha256(archive).hexdigest(),
            "services": len(catalog),
        },
    }
    previous = ASSETS / "provenance.json"
    if previous.exists():  # keep the GCP and Azure entries their own scripts wrote
        provenance.update(
            {
                k: v
                for k, v in json.loads(previous.read_text(encoding="utf-8")).items()
                if k not in provenance
            }
        )
    previous.write_text(json.dumps(provenance, indent=2), encoding="utf-8")
    build_manifest([], ASSETS)
    print(json.dumps(provenance, indent=2))


if __name__ == "__main__":
    if sys.argv[1:] == ["--font-only"]:  # offline: rebuild the subsets from the TTF files
        build_font_embed()
    else:
        main()
