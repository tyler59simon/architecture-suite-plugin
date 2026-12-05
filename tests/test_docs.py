"""The documentation site generator (tools/build_docs.py) and its theme. Zensical is not needed."""

import importlib.util
from pathlib import Path
import re

import pytest

from architecture_suite.cli import build_parser

ROOT = Path(__file__).resolve().parents[1]


def _load():
    spec = importlib.util.spec_from_file_location("build_docs", ROOT / "tools" / "build_docs.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


docs = _load()


def test_cli_reference_has_a_section_per_command():
    page = docs.cli_reference()
    commands = build_parser()._subparsers._group_actions[0].choices
    assert len(commands) > 10
    for name in commands:
        assert f"\n## {name}\n" in page


def test_readme_has_every_section_the_site_uses():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for _, headings in docs.README_PAGES.values():
        for heading in headings:
            assert docs.readme_section(readme, heading)


def test_missing_readme_section_stops_the_build():
    with pytest.raises(SystemExit, match="no '## Gone' section"):
        docs.readme_section("# Title\n\n## Other\n\ntext\n", "Gone")


def test_links_stay_on_the_site_or_go_to_github():
    site = docs.Site("v9.9.9")
    site.page("reference/runtime.md", "", f"{docs.REFERENCES}/runtime.md")
    source = f"{docs.REFERENCES}/extensions.md"
    text = (
        "[runtime](runtime.md#setup) [schema](../scripts/architecture_suite/assets/"
        "architecture-model.schema.json) [web](https://example.com) [top](#top)\n"
        "```text\n[not a link](runtime.md)\n```\n"
    )
    out = site.rewrite(text, source, "reference/extensions.md")
    assert "[runtime](runtime.md#setup)" in out
    assert (
        "(https://github.com/tyler59simon/architecture-suite-plugin/blob/v9.9.9/skills/"
        "architecture-suite-runtime/scripts/architecture_suite/assets/"
        "architecture-model.schema.json)" in out
    )
    assert "[web](https://example.com) [top](#top)" in out
    assert "```text\n[not a link](runtime.md)\n```" in out


def test_example_images_are_copied_and_folders_get_pages():
    site = docs.Site("main")
    docs.folder_pages(site)
    page = "examples/payments/aws/02-containers/index.md"
    assert site.by_repo["examples/payments/aws/02-containers"] == page
    repo_path, text = site.pages[page]
    out = site.rewrite(text, repo_path, page)
    assert "![containers](containers.png)" in out
    assert site.assets["examples/payments/aws/02-containers/containers.png"].is_file()
    assert "blob/main/examples/payments/aws/02-containers/containers.drawio" in out


def test_svg_only_folders_get_a_gallery_with_svg_previews():
    site = docs.Site("main")
    docs.folder_pages(site)
    page = "examples/payments/aws/large-overviews/05-overview/index.md"
    repo_path, text = site.pages[page]
    out = site.rewrite(text, repo_path, page)
    assert re.search(r"!\[[^\]]+\]\([^)/]+\.svg\)", out)
    assert any(path.startswith("examples/payments/aws/large-overviews/05-overview/")
               and path.endswith(".svg") for path in site.assets)
    assert "examples/payments/aws/large-overviews/index.md" in site.pages


def test_readme_lists_diagram_folders_it_does_not_link():
    site = docs.Site("main")
    for readme in (ROOT / "examples").rglob("README.md"):
        repo_path = readme.relative_to(ROOT).as_posix()
        site.page(docs.site_name(repo_path), readme.read_text(encoding="utf-8"), repo_path)
    docs.folder_pages(site)
    _, text = site.pages["examples/starter-systems/index.md"]
    for name in ("order-platform", "research-portal", "telemetry-platform"):
        assert f"- [{name}/]({name})" in text
    _, payments = site.pages["examples/payments/index.md"]
    assert "## Diagram folders" not in payments  # its README links its folders already


def test_main_branch_links_open_the_site_or_the_release_tag():
    site = docs.Site("v9.9.9")
    site.page("reference/runtime.md", "", f"{docs.REFERENCES}/runtime.md")
    base = "https://github.com/tyler59simon/architecture-suite-plugin"
    text = (
        f"[runtime]({base}/blob/main/{docs.REFERENCES}/runtime.md#setup) "
        f"[notice]({base}/blob/main/NOTICE) [gone]({base}/blob/main/no-such-file)\n"
    )
    out = site.rewrite(text, "README.md", "install.md")
    assert "[runtime](reference/runtime.md#setup)" in out
    assert f"[notice]({base}/blob/v9.9.9/NOTICE)" in out
    assert f"[gone]({base}/blob/main/no-such-file)" in out


def test_sidebar_stays_dark_in_the_mobile_drawer():
    css = (ROOT / "website/stylesheets/emerald.css").read_text(encoding="utf-8")
    outside_media = re.sub(r"@media[^{]*\{(?:[^{}]*\{[^}]*\})*[^}]*\}", "", css)
    assert re.search(r"\.md-sidebar--primary,\s*\.md-sidebar--primary \.md-nav__title\s*\{\s*"
                     r"background: var\(--em-sidebar\)", outside_media)
    assert "--md-default-bg-color: var(--em-sidebar);" in css


def test_readme_and_index_names_on_the_site():
    assert docs.site_name("examples/payments/README.md") == "examples/payments/index.md"
    assert docs.site_name("examples/starter-systems/index.md") == "examples/starter-systems/contents.md"
    assert docs.site_name("examples/payments/plans/aws-architecture-plan.md").endswith("plan.md")


def test_skills_page_lists_every_skill():
    page = docs.skills_page(docs.Site("main"))
    skills = list((ROOT / "skills").glob("*/SKILL.md"))
    assert len(skills) == 10
    for skill in skills:
        assert f"`{skill.parent.name}`" in page


def _luminance(hex_colour):
    channels = [int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def _contrast(a, b):
    high, low = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def _block(css, selector):
    body = re.search(re.escape(selector) + r"\s*\{([^}]*)\}", css).group(1)
    return dict(re.findall(r"--em-([a-z-]+):\s*(#[0-9a-f]{6})", body))


@pytest.mark.parametrize("scheme", ["default", "slate"])
def test_theme_text_and_links_reach_wcag_aa(scheme):
    css = (ROOT / "website/stylesheets/emerald.css").read_text(encoding="utf-8")
    page = _block(css, f'[data-md-color-scheme="{scheme}"]')
    for fg in ("text", "muted", "link", "hover"):
        for bg in ("page", "card"):
            assert _contrast(page[fg], page[bg]) >= 4.5, (scheme, fg, bg)
    assert _contrast(page["text"], page["code"]) >= 4.5
    side = _block(css, f'[data-md-color-scheme="{scheme}"] .md-sidebar--primary')
    for fg in ("sidebar-text", "sidebar-muted"):
        assert _contrast(side[fg], side["sidebar"]) >= 4.5, (scheme, fg)
    assert _contrast(side["sidebar-text"], side["sidebar-active"]) >= 4.5
    for fill in ("#7ecf1c", "#b1ee2c"):  # primary buttons: dark text on the green fill
        assert _contrast("#002d2a", fill) >= 4.5
