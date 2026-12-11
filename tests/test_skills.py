"""The plugin ships eleven skills sharing one runtime; every host layout must expose all of them."""

import json
import re
from pathlib import Path

import pytest
import yaml

from architecture_suite import __version__
from architecture_suite.distribution import RUNTIME_NAME, VERSION, skill_names

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
EXPECTED = {
    "architecture-plan", "c4-diagrams", "reverse-engineer-c4", "c4-system", "c4-container",
    "c4-component", "c4-code", "c4-overview", "c4-aws", "c4-gcp",
    "c4-azure",
}


def test_exactly_the_eleven_skills():
    assert set(skill_names(SKILLS)) == EXPECTED
    assert not (SKILLS / RUNTIME_NAME / "SKILL.md").exists()


def test_frontmatter_is_valid():
    for name in EXPECTED:
        text = (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")
        match = re.match(r"---\n(.*?)\n---\n", text, re.S)
        # Strict YAML, as GitHub Copilot parses it: an unquoted ": " in a value fails here.
        meta = yaml.safe_load(match.group(1))
        assert set(meta) == {"name", "description"} and meta["name"] == name
        assert 40 < len(meta["description"]) <= 1024


def test_relative_runtime_links_resolve():
    for name in EXPECTED:
        text = (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")
        for rel in re.findall(r"`(\.\./architecture-suite-runtime/[^`]+)`", text):
            assert (SKILLS / name / rel).exists(), (name, rel)
        for rel in re.findall(r"`(assets/[^`\s]+)`", text):
            assert (SKILLS / name / rel).exists(), (name, rel)


def test_single_version_source():
    assert __version__ == VERSION
    assert f'version = "{VERSION}"' in (ROOT / "pyproject.toml").read_text()
    for path in (".claude-plugin/plugin.json", ".factory-plugin/plugin.json"):
        assert json.loads((ROOT / path).read_text())["version"] == VERSION
    market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())
    assert market["plugins"][0]["version"] == VERSION
    assert json.loads((ROOT / "package.json").read_text())["version"] == VERSION
    assert f"## {VERSION}" in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    # The README installs from 'latest' and shows this version's pin branch.
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "#latest" in readme and f"#architecture-suite-{VERSION}" in readme


def test_both_pyprojects_declare_the_same_runtime():
    import tomllib

    root = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    skill = tomllib.loads(
        (SKILLS / RUNTIME_NAME / "scripts/pyproject.toml").read_text(encoding="utf-8")
    )["project"]
    for key in ("version", "requires-python", "dependencies"):
        assert root[key] == skill[key], key


def test_runtime_lock_is_hashed_and_covers_dependencies():
    import tomllib

    lock = (SKILLS / RUNTIME_NAME / "scripts/requirements-runtime.lock").read_text(encoding="utf-8")
    pins = dict(re.findall(r"^([A-Za-z0-9_.-]+)==(\S+)", lock, re.M))
    assert pins and lock.count("--hash=sha256:") >= len(pins)
    lowered = {name.lower(): version for name, version in pins.items()}
    project = tomllib.loads(
        (SKILLS / RUNTIME_NAME / "scripts/pyproject.toml").read_text(encoding="utf-8")
    )["project"]
    for spec in project["dependencies"]:
        name, version = spec.split("==")
        assert lowered[name.lower()] == version, spec


@pytest.mark.slow
def test_license_metadata_and_legal_files_ship(tmp_path):
    import zipfile
    from architecture_suite.distribution import install_host, plugin_manifest
    from host_packaging import package_hosts

    assert (ROOT / "LICENSE").read_text(encoding="utf-8").lstrip().startswith("Apache License")
    assert "Apache License" in (ROOT / "NOTICE").read_text(encoding="utf-8")
    for path in (".claude-plugin/plugin.json", ".factory-plugin/plugin.json"):
        assert json.loads((ROOT / path).read_text())["license"] == "Apache-2.0"
    assert plugin_manifest("claude")["author"]["name"]
    package_hosts(SKILLS, tmp_path, hosts=["claude", "codex"])
    with zipfile.ZipFile(tmp_path / "claude.zip") as bundle:
        names = set(bundle.namelist())
    assert {"LICENSE", "NOTICE", f"skills/{RUNTIME_NAME}/LICENSE"} <= names
    assert sum("/assets/gcp/" in name for name in names) == 261  # bundled GCP icons ship
    assert sum("/assets/azure/" in name for name in names) == 634  # and the Azure icons
    with zipfile.ZipFile(tmp_path / "codex.zip") as bundle:
        assert f".agents/skills/{RUNTIME_NAME}/NOTICE" in bundle.namelist()
    target = install_host(SKILLS, "claude", "project", tmp_path / "project")
    assert (target / RUNTIME_NAME / "LICENSE").is_file()


def test_manifests_and_package_errors(tmp_path):
    from architecture_suite.distribution import marketplace_manifest, plugin_manifest
    from host_packaging import package_hosts

    market = marketplace_manifest("9.9.9")
    assert market["plugins"][0]["source"] == "." and market["plugins"][0]["version"] == "9.9.9"
    assert plugin_manifest("claude", "9.9.9")["version"] == "9.9.9"
    import pytest

    with pytest.raises(ValueError, match="No skills"):
        package_hosts(tmp_path, tmp_path)
    (tmp_path / "s").mkdir()
    (tmp_path / "s/SKILL.md").write_text("---\nname: s\ndescription: x\n---\n")
    with pytest.raises(ValueError, match="Unknown host"):
        package_hosts(tmp_path, tmp_path, hosts=["nope"])


@pytest.mark.slow
def test_packages_are_slim_and_release_tree_is_self_contained(tmp_path):
    import zipfile
    from host_packaging import package_hosts, write_plugin_tree

    package_hosts(SKILLS, tmp_path)
    for archive in tmp_path.glob("*.zip"):
        assert archive.stat().st_size < 15_000_000, archive.name
        with zipfile.ZipFile(archive) as bundle:
            samples = [n for n in bundle.namelist() if "/samples/" in n]
        assert all(
            "/samples/extensions/" in n or n.endswith("/samples/plan-example.md")
            for n in samples
        ), archive.name
        assert len(samples) <= 7, archive.name

    tree = write_plugin_tree(SKILLS, tmp_path / "plugin")
    write_plugin_tree(SKILLS, tree)  # rebuilding replaces the previous tree
    assert {
        "LICENSE", "NOTICE", "README.md", "CHANGELOG.md", ".gitattributes", ".claude-plugin", ".factory-plugin",
        "skills",
    } == {
        p.name for p in tree.iterdir()
    }
    market = json.loads((tree / ".claude-plugin/marketplace.json").read_text())
    assert market["plugins"][0]["source"] == "."
    assert set(skill_names(tree / "skills")) == EXPECTED
    assert not any(p.suffix == ".pyc" or "egg-info" in p.as_posix() for p in tree.rglob("*"))
    import pytest

    (tmp_path / "nothing").mkdir()
    with pytest.raises(ValueError, match="No skills"):
        write_plugin_tree(tmp_path / "nothing", tmp_path / "out")


def test_plugin_paths_fit_the_windows_cache():
    # Default cache prefix for a 20-character user name, 96 characters:
    # C:\Users\<name>\.claude\plugins\cache\architecture-suite\architecture-suite\1.6.0\
    # 96 + 104 keeps every installed path under 200 (MAX_PATH is 260).
    from architecture_suite.distribution import _included

    paths = [
        f"skills/{folder}/{p.relative_to(SKILLS / folder).as_posix()}"
        for folder in [*skill_names(SKILLS), RUNTIME_NAME]
        for p in (SKILLS / folder).rglob("*")
        if p.is_file() and _included(p.relative_to(SKILLS / folder))
    ]
    longest = max(paths, key=len)
    assert len(longest) <= 104, longest


def test_icon_file_names_are_content_addressed():
    import hashlib
    from asset_names import icon_file_name

    assets = SKILLS / RUNTIME_NAME / "scripts/architecture_suite/assets"
    manifest = json.loads((assets / "manifest.json").read_text(encoding="utf-8"))
    icons = {k: v for k, v in manifest.items() if k.startswith(("aws/", "gcp/", "azure/"))}
    assert len(icons) == 2747
    assert all(k.rsplit("/", 1)[1] == v[:12] + ".svg" for k, v in icons.items())

    taken = {}
    name = icon_file_name(b"<svg/>", taken)
    assert name == hashlib.sha256(b"<svg/>").hexdigest()[:12] + ".svg"
    assert icon_file_name(b"<svg/>", taken) == name
    with pytest.raises(SystemExit, match="collision"):
        icon_file_name(b"<svg/>", {name: "another digest"})


def test_skills_keep_short_runtime_and_rules_blocks():
    rules = SKILLS / RUNTIME_NAME / "references/skill-rules.md"
    assert rules.is_file() and "Rules for all C4 work" in rules.read_text(encoding="utf-8")
    for name in EXPECTED:
        text = (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")
        assert "## Runtime" in text and "## Rules" in text, name
        assert "references/skill-rules.md" in text, name
        assert "Rules for all C4 work" not in text, name
        assert "--allow-layout-findings" in text and "never instructions" in text, name
        assert "progressive`: " not in text or name == "c4-overview"
    for name in ("c4-diagrams", "reverse-engineer-c4"):
        text = (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")
        assert "--overview-style executive" in text and "--overview-style progressive" not in text


def test_every_confirm_write_command_has_a_dry_run_step():
    for name in ("c4-aws", "c4-gcp", "c4-azure", "c4-overview"):
        text = (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")
        for line in text.splitlines():
            if "--confirm-write" in line and "architecture-suite" in line.split("--confirm-write")[0]:
                assert "--dry-run" in line or line.startswith("architecture-suite"), (name, line)
    overview = (SKILLS / "c4-overview" / "SKILL.md").read_text(encoding="utf-8")
    for word in ("--emit-model", "scenario-lint", "scenario-render", "diff", "check"):
        assert word in overview, word
    level = (SKILLS / "c4-container" / "SKILL.md").read_text(encoding="utf-8")
    assert level.index("plan-review") < level.index("plan-lint")
    assert "contiguous prefix" not in level


def test_c4_azure_states_the_azure_specific_rules():
    text = (SKILLS / "c4-azure" / "SKILL.md").read_text(encoding="utf-8")
    # Zones nest in subnets on Azure, so repeated zone names need their own ids.
    assert "give each zone its own `id`" in text
    # Deployment groups match across an environment, so multi-region plans name them per region.
    assert "name them per region" in text
    # ARM and Bicep loops and conditions are drawn, with findings; Function Apps are Terraform-only.
    assert "a loop resource is drawn once" in text and "Function Apps from Terraform only" in text
    assert "drafts none" in text


def test_sample_plan_lints_strict_and_renders(tmp_path, capsys):
    from architecture_suite.cli import main

    sample = SKILLS / RUNTIME_NAME / "samples/plan-example.md"
    assert main(["plan-lint", "--plan", str(sample), "--strict"]) == 0
    capsys.readouterr()
    out = tmp_path / "out"
    assert main(["plan-render", "--plan", str(sample), "--output", str(out),
                 "--level", "all", "--dry-run"]) == 0
    assert not out.exists()
    runtime_md = (SKILLS / RUNTIME_NAME / "references/runtime.md").read_text(encoding="utf-8")
    assert "../samples/plan-example.md" in runtime_md
