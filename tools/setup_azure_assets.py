"""Vendor the official Azure architecture icons (authorized setup download).

Usage: python tools/setup_azure_assets.py [--zip A:/Downloads/Azure_Public_Service_Icons_V25.zip]

Without --zip it downloads AZURE_URL. Writes into the runtime assets:
  assets/azure/              icon files (SVG, unmodified), named <12 hex of SHA-256>.svg
  assets/azure-catalog.json  service names, categories, sources and file names
and refreshes provenance.json and manifest.json. Review assets/licenses/AZURE-USAGE.md by
hand when Microsoft's terms or the release change.
"""

import argparse
from datetime import date
import hashlib
import io
import json
from pathlib import Path
import sys
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "skills/architecture-suite-runtime/scripts"
sys.path.insert(0, str(RUNTIME))
from architecture_suite.aws import azure_key, validate_svg  # noqa: E402
from asset_names import icon_file_name  # noqa: E402
from build_manifest import main as build_manifest  # noqa: E402

ASSETS = RUNTIME / "architecture_suite/assets"
AZURE_RELEASE = "V25"
AZURE_URL = f"https://arch-center.azureedge.net/icons/Azure_Public_Service_Icons_{AZURE_RELEASE}.zip"
# SHA-256 of the release archive; change it with AZURE_RELEASE after reviewing the new download.
AZURE_SHA256 = "f293d99252b3638557dd08ccbff9f2529083473d39b373fb2af29a7200351339"
MARKER = "-icon-service-"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--zip", type=Path, default=None, help="a downloaded copy of AZURE_URL")
    args = parser.parse_args()
    if args.zip:
        archive = args.zip.read_bytes()
    else:
        with urllib.request.urlopen(AZURE_URL, timeout=120) as response:
            archive = response.read()
    archive_sha256 = hashlib.sha256(archive).hexdigest()
    if archive_sha256 != AZURE_SHA256:
        raise SystemExit(f"Archive SHA-256 {archive_sha256} is not release {AZURE_RELEASE}'s {AZURE_SHA256}")
    # Read and check every icon before touching the bundled set.
    catalog, names, files = {}, {}, {}
    with zipfile.ZipFile(io.BytesIO(archive)) as bundle:
        for name in sorted(bundle.namelist()):
            # Icons/<category>/<number>-icon-service-<Name>.svg
            parts = Path(name).parts
            if not name.endswith(".svg") or MARKER not in parts[-1] or "Icons" not in parts:
                continue
            stem = parts[-1].removesuffix(".svg").split(MARKER, 1)[1].strip()
            data = bundle.read(name)
            validate_svg(data)
            file_name = icon_file_name(data, names)
            files[file_name] = data
            digest = hashlib.sha256(data).hexdigest()
            key = "Azure-" + stem.removeprefix("Azure-")
            if key in catalog:
                # The same name in another category: one key per drawing.
                if catalog[key]["file"] == file_name:
                    continue
                key += "-" + digest[:8]
            label = stem.replace("-", " ").replace("(", " (").replace("  ", " ").strip()
            catalog[key] = {
                "file": file_name,
                "label": label,
                "category": parts[-2],
                "service_id": azure_key(label),
                "source": name,
            }
    if not catalog:
        raise SystemExit("No Icons/<category>/*-icon-service-*.svg entries in the archive")
    icons = ASSETS / "azure"
    icons.mkdir(exist_ok=True)
    for stale in icons.glob("*.svg"):
        stale.unlink()
    for file_name, data in files.items():
        (icons / file_name).write_bytes(data)
    (ASSETS / "azure-catalog.json").write_bytes(
        (json.dumps(catalog, indent=2, sort_keys=True) + "\n").encode()
    )
    provenance_path = ASSETS / "provenance.json"
    provenance = json.loads(provenance_path.read_text(encoding="utf-8"))
    previous = provenance.get("azure", {})
    provenance["azure"] = {
        "source": AZURE_URL,
        "release": AZURE_RELEASE,
        # Rebuilding from the same archive keeps the date it was first retrieved.
        "retrieved": previous["retrieved"]
        if previous.get("archive_sha256") == archive_sha256 and "retrieved" in previous
        else date.today().isoformat(),
        "archive_sha256": archive_sha256,
        "services": len(catalog),
        "icons": len(names),
    }
    provenance_path.write_bytes(json.dumps(provenance, indent=2).encode())
    build_manifest([], ASSETS)
    print(json.dumps(provenance["azure"], indent=2))


if __name__ == "__main__":
    main()
