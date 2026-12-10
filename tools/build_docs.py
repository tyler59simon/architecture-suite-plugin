"""Build the documentation site (GitHub Pages) with Zensical.

    python tools/build_docs.py                  # build/website/docs/, then build/website/site/
    python tools/build_docs.py --skip-explorers # without the explorer renders (quick)
    python tools/build_docs.py --no-build       # write build/website/docs/ only

Pages are assembled from what the repository already holds, so no text is written twice:
README sections, the runtime references, the example READMEs, reports and plans, a command
reference generated from the CLI parser, the skill list from each SKILL.md, and one offline
explorer per example plan. Every relative link is resolved against the file it came from:
a target that is part of the site stays a relative link, an image or explorer page it points
at is copied in, and anything else becomes a GitHub URL at the release tag (GITHUB_REF_NAME
on a tag run, otherwise main). `zensical build --strict` then fails on any broken link.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
WEBSITE = ROOT / "website"
BUILD = ROOT / "build"
SOURCE = BUILD / "website"
DOCS = SOURCE / "docs"
REPO_URL = "https://github.com/tyler59simon/architecture-suite-plugin"
REFERENCES = "skills/architecture-suite-runtime/references"
EXAMPLE_PACKAGES = ("payments", "ride-dispatch", "starter-systems", "cli-features")
ASSET_SUFFIXES = {".png", ".svg", ".jpg", ".jpeg", ".gif", ".webp", ".html"}

# Site page: (title, README headings it is made of)
README_PAGES = {
    "install.md": ("Install", ("Install in Claude Code", "Command line")),
    "limitations.md": ("Limitations", ("Limitations",)),
    "comparison.md": ("Compared with other approaches", ("Compared with other approaches",)),
    "trust.md": ("Trust and data handling", ("Trust and data handling",)),
}
REFERENCE_PAGES = ("planning", "runtime", "extensions", "compatibility")

# One explorer per example: (slug, title, example package, plan or model, repo path)
EXPLORERS = (
    ("payments-aws", "PayStream on AWS", "payments", "plan",
     "examples/payments/plans/aws-architecture-plan.md"),
    ("payments-gcp", "PayStream on Google Cloud", "payments", "plan",
     "examples/payments/plans/gcp-architecture-plan.md"),
    ("payments-azure", "PayStream on Azure", "payments", "plan",
     "examples/payments/plans/azure-architecture-plan.md"),
    ("hybrid-retail", "Fernway Markets, stores and AWS", "hybrid-retail", "plan",
     "examples/hybrid-retail/plans/architecture-plan.md"),
    ("multicloud-learning", "Quillmoor Learning, AWS and Google Cloud", "multicloud-learning",
     "plan", "examples/multicloud-learning/plans/architecture-plan.md"),
    ("ride-dispatch", "RidePulse dispatch", "ride-dispatch", "plan",
     "examples/ride-dispatch/plans/architecture-plan.md"),
    ("ride-dispatch-from-source", "RidePulse, drafted from source code", "ride-dispatch", "model",
     "examples/ride-dispatch/from-source-code/analysis/architecture-model.json"),
    ("order-platform", "Order platform", "starter-systems", "plan",
     "examples/starter-systems/order-platform/architecture-plan.md"),
    ("research-portal", "Research portal", "starter-systems", "plan",
     "examples/starter-systems/research-portal/architecture-plan.md"),
    ("telemetry-platform", "Telemetry platform", "starter-systems", "plan",
     "examples/starter-systems/telemetry-platform/architecture-plan.md"),
)

EXPLORER_SECTION = "\n\n## Interactive explorers\n\nOffline pages that show every view:\n\n"
LINK = re.compile(r"(\]\()(<[^>]+>|[^)\s]+)")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")


def git_ref() -> str:
    """The tag a release run builds from, otherwise main."""
    if os.environ.get("GITHUB_REF_TYPE") == "tag" and os.environ.get("GITHUB_REF_NAME"):
        return os.environ["GITHUB_REF_NAME"]
    return "main"


def readme_section(text: str, heading: str) -> str:
    """The body of one `## heading` section of README.md, without the heading line."""
    lines = text.splitlines()
    start = None
    for i, line in enumerate(lines):
        if line.strip() == f"## {heading}":
            start = i + 1
        elif start is not None and line.startswith("## "):
            return "\n".join(lines[start:i]).strip()
    if start is None:
        raise SystemExit(f"README.md has no '## {heading}' section; update README_PAGES")
    return "\n".join(lines[start:]).strip()


def site_name(repo_path: str) -> str:
    """Where an example file lives on the site: README.md becomes the folder's index.md,
    and an index.md beside a README.md becomes contents.md."""
    path = PurePosixPath(repo_path)
    if path.name == "README.md":
        return str(path.with_name("index.md"))
    if path.name == "index.md" and (ROOT / path.with_name("README.md")).is_file():
        return str(path.with_name("contents.md"))
    return repo_path


class Site:
    """Pages and copied files, keyed by site path, with the repo path each came from."""

    def __init__(self, ref: str):
        self.ref = ref
        self.pages: dict[str, tuple[str | None, str]] = {}  # site path -> (repo path, text)
        self.by_repo: dict[str, str] = {}  # repo path -> site path
        self.assets: dict[str, Path] = {}  # site path -> file to copy

    def page(self, site_path: str, text: str, repo_path: str | None = None) -> None:
        self.pages[site_path] = (repo_path, text)
        if repo_path:
            self.by_repo[repo_path] = site_path

    def github(self, repo_path: str) -> str:
        kind = "tree" if (ROOT / repo_path).is_dir() else "blob"
        return f"{REPO_URL}/{kind}/{self.ref}/{repo_path}"

    def on_site(self, resolved: str) -> str | None:
        """The site path of a repository file or folder, copying an example image or explorer
        page in when a page links to it; None when it is not part of the site."""
        found = self.by_repo.get(resolved)
        if found is None and (ROOT / resolved).is_dir():
            found = self.by_repo.get(f"{resolved}/README.md")
        if found is None and (ROOT / resolved).is_file() and (
            PurePosixPath(resolved).suffix.lower() in ASSET_SUFFIXES
            and resolved.startswith("examples/")
        ):
            found = site_name(resolved)
            self.assets[found] = ROOT / resolved
        return found

    def resolve(self, target: str, repo_path: str, site_path: str) -> str:
        """The link to write for `target`, found in `repo_path`, on page `site_path`."""
        bare = target[1:-1] if target.startswith("<") else target
        here = posixpath.dirname(site_path) or "."
        # The README links to this repository's main branch; on the site, a file that is part
        # of the site opens there instead, so a release's site stays on its own version.
        for prefix in (f"{REPO_URL}/blob/main/", f"{REPO_URL}/tree/main/"):
            if bare.startswith(prefix):
                path, _, anchor = bare[len(prefix):].partition("#")
                path = path.rstrip("/")
                anchor = f"#{anchor}" if anchor else ""
                found = self.on_site(path)
                if found is not None:
                    return posixpath.relpath(found, here) + anchor
                return self.github(path) + anchor if (ROOT / path).exists() else target
        if re.match(r"^[a-z][a-z0-9+.-]*:", bare) or bare.startswith(("#", "/")):
            return target
        path, _, anchor = bare.partition("#")
        anchor = f"#{anchor}" if anchor else ""
        if not path:
            return target
        resolved = posixpath.normpath(posixpath.join(posixpath.dirname(repo_path), path))
        if resolved.startswith("../"):
            return target
        found = self.on_site(resolved)
        if found is not None:
            return posixpath.relpath(found, here) + anchor
        if (ROOT / resolved).exists():
            return self.github(resolved) + anchor
        return target  # broken in the repository too; strict mode reports it

    def rewrite(self, text: str, repo_path: str, site_path: str) -> str:
        out, fence = [], None
        for line in text.splitlines(keepends=True):
            opener = FENCE.match(line)
            if fence:
                if opener and opener.group(1)[0] == fence[0] and len(opener.group(1)) >= len(fence):
                    fence = None
            elif opener:
                fence = opener.group(1)
            else:
                line = LINK.sub(
                    lambda m: m.group(1) + self.resolve(m.group(2), repo_path, site_path), line
                )
            out.append(line)
        return "".join(out)


@contextlib.contextmanager
def help_width(columns: int):
    """argparse wraps help to the terminal width (COLUMNS); fix it so the page is the same on
    every machine and fits the content column."""
    previous = os.environ.get("COLUMNS")
    os.environ["COLUMNS"] = str(columns)
    try:
        yield
    finally:
        if previous is None:
            os.environ.pop("COLUMNS", None)
        else:
            os.environ["COLUMNS"] = previous


def cli_reference() -> str:
    from architecture_suite import __version__
    from architecture_suite.cli import build_parser

    with help_width(72):
        return _cli_reference(build_parser(), __version__)


def _cli_reference(parser, version: str) -> str:
    commands = parser._subparsers._group_actions[0]
    lines = [
        "# Command line reference",
        "",
        f"Generated from `architecture-suite --help` for version {version}. "
        "Install the command with `pipx install architecture-suite`, or run it through the "
        "plugin's launcher (see [Install](install.md)).",
        "",
        "## Global options",
        "",
        "```text",
        parser.format_help().rstrip(),
        "```",
    ]
    helps = {action.dest: action.help for action in commands._choices_actions}
    for name, sub in commands.choices.items():
        lines += ["", f"## {name}", "", f"{(helps.get(name) or '').capitalize()}.", "",
                  "```text", sub.format_help().rstrip(), "```"]
    return "\n".join(lines) + "\n"


def frontmatter(text: str) -> dict[str, str]:
    match = re.match(r"---\n(.*?)\n---\n", text.replace("\r\n", "\n"), re.S)
    fields = {}
    for line in (match.group(1) if match else "").splitlines():
        key, _, value = line.partition(":")
        value = value.strip()
        fields[key.strip()] = json.loads(value) if value.startswith('"') else value
    return fields


def skills_page(site: Site) -> str:
    lines = [
        "# Skills",
        "",
        "Agents load these skills from the plugin. Each one decides when it applies from its "
        "description, then runs the command-line runtime. The text of every skill is generated "
        "from shared rules, so they behave the same way.",
        "",
        "| Skill | When an agent uses it |",
        "| --- | --- |",
    ]
    for skill in sorted((ROOT / "skills").glob("*/SKILL.md")):
        fields = frontmatter(skill.read_text(encoding="utf-8"))
        repo_path = skill.relative_to(ROOT).as_posix()
        description = fields.get("description", "").replace("|", "\\|")
        lines.append(f"| [`{fields['name']}`]({site.github(repo_path)}) | {description} |")
    return "\n".join(lines) + "\n"


def run_cli(*args: str) -> None:
    from architecture_suite.cli import main

    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        code = main(list(args))
    if code:
        raise SystemExit(f"architecture-suite {' '.join(args)} exited {code}\n{output.getvalue()}")


def build_explorers(site: Site, skip: bool) -> None:
    """Render each example plan to a model, write its explorer into the site, and list the
    explorers on their own page and on each example package's page."""
    lines = [
        "# Interactive explorers",
        "",
        "Each explorer is one offline HTML page: every view, element and relationship of an "
        "example, with search and evidence. It makes no network requests. Build your own with "
        "`architecture-suite explore` (see the [extensions reference](reference/extensions.md)).",
        "",
    ]
    with tempfile.TemporaryDirectory() as work:
        for slug, title, package, kind, repo_path in EXPLORERS:
            if skip:
                lines.append(f"- {title} (not built: `--skip-explorers`)")
                continue
            model = ROOT / repo_path
            if kind == "plan":
                rendered = Path(work) / slug
                run_cli("plan-render", "--plan", str(model), "--output", str(rendered),
                        "--format", "mermaid", "--emit-model", "--confirm-write")
                model = rendered / "architecture-model.json"
            out = DOCS / "explorers" / slug
            run_cli("explore", "--model", str(model), "--output", str(out), "--confirm-write")
            (out / ".architecture-suite-manifest.json").unlink(missing_ok=True)
            target = f"explorers/{slug}/explorer.html"
            site.by_repo[target] = target
            lines.append(
                f"- [{title}]({target}), from the [{package}](examples/{package}/index.md) example"
            )
            index = f"examples/{package}/index.md"
            source, text = site.pages[index]
            if "## Interactive explorers" not in text:
                text = text.rstrip() + EXPLORER_SECTION
            text += f"- [{title}](../../{target})\n"
            site.pages[index] = (source, text)
            print(f"explorer: {slug}", flush=True)
    site.page("explorers.md", "\n".join(lines) + "\n")


def folder_pages(site: Site) -> None:
    """A page for each example folder that holds diagrams but no README: each diagram (the
    PNG, or the SVG when there is no PNG), its subfolders and reports on the site, and its
    other files (Draw.io, Visio, Mermaid, SVG) on GitHub. Links to the folder open this page,
    and an example README lists the diagram folders below it that it does not link itself."""
    examples = ROOT / "examples"
    folders = set()
    for image in [*examples.rglob("*.png"), *examples.rglob("*.svg")]:
        for folder in image.parents:
            if folder == examples:
                break
            folders.add(folder)

    def has_readme(folder):
        return (folder / "README.md").is_file() or (folder / "index.md").is_file()

    for folder in sorted(folders):
        if has_readme(folder):
            continue
        repo_dir = folder.relative_to(ROOT).as_posix()
        title = " / ".join(folder.relative_to(examples).parts)
        lines = [f"# {title}", ""]
        subfolders = sorted(p.name for p in folder.iterdir() if p in folders)
        pages = sorted(p.name for p in folder.glob("*.md"))
        if subfolders or pages:
            lines += [f"- [{name}/]({name})" for name in subfolders]
            lines += [f"- [{name}]({name})" for name in pages]
            lines.append("")
        pngs = {p.stem: p for p in folder.glob("*.png")}
        svgs = {p.stem: p for p in folder.glob("*.svg")}
        previews = {**svgs, **pngs}  # a PNG wins over the SVG of the same diagram
        for stem, image in sorted(previews.items()):
            lines += [f"## {stem}", "", f"![{stem}]({image.name})", ""]
        shown = {p.name for p in previews.values()}
        others = sorted(
            p.name for p in folder.iterdir()
            if p.is_file() and p.suffix != ".md" and p.name not in shown
            and not p.name.startswith(".")
        )
        if others:
            lines += ["## Files", "", "Editable and source formats, on GitHub:", ""]
            lines += [f"- [{name}]({name})" for name in others]
        site.page(f"{repo_dir}/index.md", "\n".join(lines).rstrip() + "\n", f"{repo_dir}/index.md")
        site.by_repo[repo_dir] = f"{repo_dir}/index.md"

    for readme in sorted(examples.rglob("README.md")):
        children = sorted(
            p.name for p in readme.parent.iterdir()
            if p in folders and not has_readme(p)
        )
        index = site_name(readme.relative_to(ROOT).as_posix())
        if index not in site.pages:
            continue
        source, text = site.pages[index]
        unlinked = [name for name in children if f"]({name}" not in text]
        if unlinked:
            text = text.rstrip() + "\n\n## Diagram folders\n\n"
            text += "".join(f"- [{name}/]({name})\n" for name in unlinked)
            site.pages[index] = (source, text)


def assemble(site: Site) -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for page, (title, headings) in README_PAGES.items():
        body = "\n\n".join(
            (f"## {h}\n\n" if len(headings) > 1 else "") + readme_section(readme, h)
            for h in headings
        )
        site.page(page, f"# {title}\n\n{body}\n", "README.md")
    for name in REFERENCE_PAGES:
        repo_path = f"{REFERENCES}/{name}.md"
        site.page(f"reference/{name}.md", (ROOT / repo_path).read_text(encoding="utf-8"), repo_path)
    for path in sorted((ROOT / "examples").rglob("*.md")):
        repo_path = path.relative_to(ROOT).as_posix()
        site.page(site_name(repo_path), path.read_text(encoding="utf-8"), repo_path)
    folder_pages(site)
    for path in sorted(WEBSITE.glob("*.md")):
        repo_path = path.relative_to(ROOT).as_posix()
        site.page(path.name, path.read_text(encoding="utf-8"), repo_path)
    # Generated pages answer to website/<name> so hand-written pages can link to them.
    site.page("cli.md", cli_reference())
    site.by_repo["website/cli.md"] = "cli.md"
    site.page("skills.md", skills_page(site))
    site.by_repo["website/skills.md"] = "skills.md"
    for page in README_PAGES:
        site.by_repo[f"website/{page}"] = page
    site.by_repo["website/explorers.md"] = "explorers.md"
    for name in REFERENCE_PAGES:
        site.by_repo[f"website/reference/{name}.md"] = f"reference/{name}.md"
    for package in EXAMPLE_PACKAGES:
        site.by_repo[f"website/examples/{package}/index.md"] = f"examples/{package}/index.md"
    site.by_repo["website/examples/index.md"] = "examples/index.md"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--skip-explorers", action="store_true")
    parser.add_argument("--no-build", action="store_true")
    args = parser.parse_args(argv)

    site = Site(git_ref())
    assemble(site)
    if SOURCE.exists():
        shutil.rmtree(SOURCE)
    DOCS.mkdir(parents=True)
    shutil.copy(WEBSITE / "zensical.toml", SOURCE / "zensical.toml")
    for folder in ("stylesheets", "fonts"):
        shutil.copytree(WEBSITE / folder, DOCS / folder)
    build_explorers(site, args.skip_explorers)
    for site_path, (repo_path, text) in sorted(site.pages.items()):
        if repo_path:
            text = site.rewrite(text, repo_path, site_path)
        target = DOCS / site_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(text.encode("utf-8"))
    for site_path, source in sorted(site.assets.items()):
        target = DOCS / site_path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    print(f"{len(site.pages)} pages and {len(site.assets)} files in {DOCS}", flush=True)
    if args.no_build:
        return 0
    zensical = shutil.which("zensical", path=str(Path(sys.executable).parent)) or "zensical"
    return subprocess.run(
        [zensical, "build", "--config-file", str(SOURCE / "zensical.toml"), "--clean", "--strict"],
        cwd=SOURCE,
    ).returncode


if __name__ == "__main__":
    raise SystemExit(main())
