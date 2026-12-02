"""Short, content-addressed file names for bundled icons.

Official icon names reach 90 characters, which pushed paths in the Windows plugin cache
toward MAX_PATH. The catalogues keep the official name (`archive_path`, `source`).
"""

import hashlib


def icon_file_name(data: bytes, taken: dict) -> str:
    """Return `<first 12 hex of SHA-256>.svg`; `taken` maps names already used in a folder to digests."""
    digest = hashlib.sha256(data).hexdigest()
    name = f"{digest[:12]}.svg"
    if taken.setdefault(name, digest) != digest:
        raise SystemExit(f"Icon name collision on {name}; lengthen the prefix in asset_names.py")
    return name
