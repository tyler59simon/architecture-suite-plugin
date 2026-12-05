"""Check that the built wheel and sdist hold everything the runtime needs.

    python -m build --outdir dist/pypi .
    python tools/check_dist.py dist/pypi

Every file of the source package (assets, icons, schemas, ELK, fonts, license texts) must be
in the wheel, the wheel and sdist must carry LICENSE and NOTICE, and both must have the
package version. A package-data glob in pyproject.toml that misses a new asset folder fails
here instead of in a user's install.
"""

from pathlib import Path
import sys
import tarfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "skills/architecture-suite-runtime/scripts/architecture_suite"
sys.path.insert(0, str(PACKAGE.parent))
from architecture_suite import __version__  # noqa: E402


def source_files():
    return {
        "architecture_suite/" + path.relative_to(PACKAGE).as_posix()
        for path in PACKAGE.rglob("*")
        if path.is_file() and "__pycache__" not in path.parts
    }


def check(dist):
    problems = []
    wheels = list(dist.glob(f"architecture_suite-{__version__}-py3-none-any.whl"))
    sdists = list(dist.glob(f"architecture_suite-{__version__}.tar.gz"))
    if len(wheels) != 1 or len(sdists) != 1:
        return [f"expected one wheel and one sdist for {__version__} in {dist}"]
    names = set(zipfile.ZipFile(wheels[0]).namelist())
    missing = sorted(source_files() - names)
    problems += [f"wheel lacks {name}" for name in missing[:20]]
    if len(missing) > 20:
        problems.append(f"... and {len(missing) - 20} more")
    info = f"architecture_suite-{__version__}.dist-info/"
    problems += [f"wheel lacks {info}{name}" for name in ("LICENSE", "NOTICE")
                 if info + name not in names]
    top = f"architecture_suite-{__version__}/"
    members = set(tarfile.open(sdists[0]).getnames())
    problems += [f"sdist lacks {top}{name}" for name in ("LICENSE", "NOTICE", "README.md")
                 if top + name not in members]
    return problems


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    problems = check(Path(args[0]))
    for problem in problems:
        print(problem, file=sys.stderr)
    if not problems:
        print(f"wheel and sdist for {__version__} hold every package file")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
