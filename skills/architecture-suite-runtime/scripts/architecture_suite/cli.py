"""Architecture Suite command-line interface."""

from __future__ import annotations
import argparse
from dataclasses import asdict
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from . import __version__
from .analyzer import analyze_repository, draft_plan
from .aws import PROFILE_PROVIDERS, gcp_icon_status, verify_assets
from .examples import SCENARIOS, example_model, example_plan
from .layout_host import layout_graph
from .model import (
    DIRECTIONS,
    READABLE_VERSIONS,
    VIEW_TYPE_DEPTH,
    deployment_view_id,
    format_findings,
    load_model,
    normalized_model,
    project_model,
    validate_model,
)
from .overview_layout import normalize_overview_styles
from .plan import (
    compile_plan,
    errors,
    fence_advisories,
    lint_plan,
    parse_plan_document,
    render_plan,
)
from .renderers import (
    ARTIFACT_LEVELS,
    ARTIFACT_VIEW_TYPES,
    BROWSER_CHOICES,
    BROWSER_HELP,
    ChromeCli,
    Resvg,
    browser_page,
    expected_artifact_paths,
    find_browser,
    layout_report,
    raster_page,
    render_artifacts,
    write_rendered_artifacts,
)
from .report import render_architecture_report
from .review import (
    deployment_placement_problem,
    empty_environments,
    render_review_markdown,
    review_exit_code,
    review_plan,
)
from .runtime_env import check_stamp
from .style import DETAILS, Look
from .safety import (
    OUTPUT_MANIFEST,
    SafetyError,
    atomic_output_directory,
    canonical_existing_directory,
    canonical_existing_file,
    canonical_output_directory,
    ownership_changes,
    require_write_authorization,
    scan_repository,
)

# Draw.io, SVG, Visio, PlantUML and Markdown are opt-in; `--format all` writes every format.
DEFAULT_FORMATS = {"mermaid", "png"}
ALL_FORMATS = {"mermaid", "drawio", "png", "svg", "visio", "plantuml", "markdown"}
FORMAT_HELP = "all or a comma-separated list of mermaid,drawio,png,svg,visio,plantuml,markdown"


def _json_print(value):
    text = json.dumps(value, indent=2, ensure_ascii=False, default=str)
    try:
        print(text)
    except UnicodeEncodeError:
        # A non-UTF-8 console or pipe (cp1252 on Windows) must not lose the result.
        print(json.dumps(value, indent=2, default=str))


def _parse_formats(value):
    formats = (
        ALL_FORMATS.copy()
        if value.strip().lower() == "all"
        else {x.strip().lower() for x in value.split(",") if x.strip()}
    )
    if not formats or formats - ALL_FORMATS:
        raise argparse.ArgumentTypeError(f"format must be {FORMAT_HELP}")
    return formats


def parse_overview_styles(values: list[str] | None) -> tuple[str, ...]:
    return normalize_overview_styles(values)


def _view_types(model):
    # Malformed views are reported by validate_model, not here.
    views = model.get("views")
    return {v.get("type") for v in views if isinstance(v, dict)} if isinstance(views, list) else set()


def _deepest_profile(model):
    # Every evidenced level: a container-only plan is complete at container depth.
    return next((t for t in ("code", "component") if t in _view_types(model)), "container")


def _look(args) -> Look:
    return Look(
        detail=args.detail, expand_zones=args.expand_zones, logos=args.product_logos == "on"
    )


def _apply_direction(model, direction):
    """--direction overrides every view's direction, so the written model records it."""
    views = model.get("views") if isinstance(model, dict) else None
    if direction and isinstance(views, list):  # malformed views reach the validator
        for view in views:
            if isinstance(view, dict):
                view["direction"] = direction
    return model


def _selected_model(model, level, styles):
    # A 1.x model has no deployment the projection below can find; say why first.
    if not isinstance(model, dict) or model.get("schema_version") not in READABLE_VERSIONS:
        findings = validate_model(model, "context")
        raise SafetyError("Invalid architecture model:\n" + format_findings(findings))
    if level == "all":
        selected = model
        profile = _deepest_profile(model)
    elif level == "deployment":
        # Deployment needs only the placed containers/components, never code-level detail.
        has_components = any(v.get("type") == "component" for v in model.get("views", []))
        profile = "component" if has_components else "container"
        try:
            selected = project_model(model, profile)
        except (KeyError, TypeError, AttributeError) as exc:
            raise SafetyError("Malformed architecture model cannot be projected") from exc
        if not selected.get("deployment"):
            raise SafetyError(
                "Plan has no deployment section; add deployment nodes and placements"
            )
    else:
        profile = {
            "system": "context",
            "container": "container",
            "component": "component",
            "code": "code",
        }.get(level, "code")
        if level == "overview":
            wanted = (
                "container"
                if set(styles) <= {"executive"}
                else "component"
                if set(styles) <= {"executive", "progressive"}
                else "code"
            )
            # The styles ask for a depth; the plan may stop short of it, as under "all".
            deepest = _deepest_profile(model)
            profile = min(wanted, deepest, key=VIEW_TYPE_DEPTH.__getitem__)
        try:
            selected = project_model(model, profile)
        except (KeyError, TypeError, AttributeError) as exc:
            raise SafetyError(
                "Malformed architecture model cannot be projected"
            ) from exc
    findings = validate_model(selected, profile)
    if findings:
        raise SafetyError("Invalid architecture model:\n" + format_findings(findings))
    # The rule plan-review applies: a deployment with no workloads is not drawn.
    problem = deployment_placement_problem(selected.get("deployment"))
    if problem and level == "deployment":
        raise SafetyError(
            f"Deployment is blocked: {problem}; add placements to the plan's deployment "
            "section, or instances to the model"
        )
    if problem and level == "all":
        # Like a missing component or code level, an unplaced deployment is skipped.
        selected = {k: v for k, v in selected.items() if k != "deployment"}
    return normalized_model(selected)


def cmd_doctor(args) -> int:
    print("architecture-suite: checking runtime...", file=sys.stderr, flush=True)
    result = {"version": __version__, "python": sys.version.split()[0], "offline": True}

    def check_browser():
        path = find_browser()
        if path is None:
            raise SafetyError(BROWSER_HELP)
        with browser_page() as page:
            if isinstance(page, ChromeCli):  # no session to open; prove a screenshot works
                page.screenshot("<html><body></body></html>", 16, 16)
                path = page.executable
        result["browser_engine"] = (
            "chrome-cli" if isinstance(page, ChromeCli) else "playwright"
        )
        result["browser_path"] = str(path)

    def check_png():
        with raster_page() as page:
            if isinstance(page, Resvg):
                page.png('<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16"/>', 16, 16)
                result["png_engine"] = "resvg"
                return
            if isinstance(page, ChromeCli):
                page.screenshot("<html><body></body></html>", 16, 16)
            result["png_engine"] = (
                "chrome-cli" if isinstance(page, ChromeCli) else "playwright"
            )

    for key, check in (
        ("assets", verify_assets),
        (
            "layout_engine",
            lambda: layout_graph(
                {
                    "id": "root",
                    "children": [{"id": "test", "width": 20, "height": 20}],
                    "layoutOptions": {"elk.algorithm": "layered"},
                }
            ),
        ),
        ("png", check_png),
        # Informational: a browser is needed only for ELK layout without Node (which
        # layout_engine checks) or for --browser playwright, chrome or chrome-cli.
        ("browser", check_browser),
    ):
        try:
            check()
            result[key] = "ok"
        except (OSError, ValueError) as exc:
            result[key] = str(exc)
    # "unmanaged" (no bootstrap stamp: developer or CI environment) is informational.
    result["runtime_deps"] = check_stamp()
    try:  # the assets check already gates bundled icons; this reports an override folder
        result["gcp_icons"] = gcp_icon_status()
    except (OSError, ValueError) as exc:
        result["gcp_icons"] = str(exc)
    _json_print(result)
    gating = ("assets", "layout_engine", "png")
    healthy = all(result[k] == "ok" for k in gating) and result["runtime_deps"] in {
        "ok",
        "unmanaged",
    }
    return 0 if healthy else 3


def cmd_setup(args) -> int:
    """One-time setup for a pip or pipx install (the plugin uses bootstrap.py): download
    Playwright's Chromium only when ELK layout has no Node.js to run in, then run doctor."""
    # The same host choice as layout_host.layout_graph: browser layout ignores Node.js.
    browser_host = os.environ.get("ARCHITECTURE_SUITE_LAYOUT_HOST") == "browser"
    node = os.environ.get("ARCHITECTURE_SUITE_NODE") or shutil.which("node")
    installed = False
    if node and not browser_host:
        print("architecture-suite: Node.js found; nothing to download", file=sys.stderr)
    elif args.no_browser:
        print("architecture-suite: skipping Chromium; ELK layout needs Node.js", file=sys.stderr)
    else:
        print("architecture-suite: installing Chromium for ELK layout", file=sys.stderr, flush=True)
        result = subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"])
        if result.returncode:
            raise SafetyError(
                f"Chromium install failed (exit {result.returncode}); check network access "
                "and rerun, or install Node.js"
            )
        installed = True
    code = cmd_doctor(args)
    if code and installed and sys.platform.startswith("linux"):
        print(
            "architecture-suite: if Chromium cannot start, install its system libraries "
            f"with `sudo {sys.executable} -m playwright install-deps chromium`, or install "
            "Node.js",
            file=sys.stderr,
        )
    return code


def cmd_plan_lint(args) -> int:
    source = canonical_existing_file(Path(args.plan), "--plan").read_text(encoding="utf-8")
    plan = parse_plan_document(source)
    findings = lint_plan(plan, args.gcp_icon_style) + fence_advisories(source)
    _json_print(
        {
            "operation": "plan-lint",
            "ok": not errors(findings) and not (args.strict and findings),
            "finding_count": len(findings),
            "error_count": len(errors(findings)),
            "advisory_count": len(findings) - len(errors(findings)),
            "strict": args.strict,
            "status": "findings" if findings else "clean",
            "findings": [asdict(f) for f in findings],
        }
    )
    return 1 if errors(findings) or (args.strict and findings) else 0


def _checked_text_output(path: str, label: str) -> Path:
    # The output itself can be a file, but never a link or a directory.
    from .safety import _no_links

    output = Path(path).absolute()
    _no_links(output)
    if output.exists() and not output.is_file():
        raise SafetyError(f"{label} output must be a file")
    return output


def _write_text_output(output: Path, text: str, args) -> None:
    """Atomically write one text file after the shared write-authorization checks."""
    from .safety import _no_links

    require_write_authorization(output, args.confirm_write, args.confirm_overwrite)
    output.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=".architecture-plan-", dir=output.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
        _no_links(output)
        os.replace(temp, output)
    finally:
        if Path(temp).exists():
            Path(temp).unlink()


def cmd_plan_review(args) -> int:
    source = canonical_existing_file(Path(args.plan), "--plan")
    text = source.read_text(encoding="utf-8")
    review = review_plan(parse_plan_document(text), args.gcp_icon_style, fence_advisories(text))
    review["strict"] = args.strict
    if args.output:
        output = _checked_text_output(args.output, "Review")
        if output.resolve() == source:
            raise SafetyError("Review output must not overwrite the plan")
        review["output"] = str(output)
        if not args.dry_run:
            _write_text_output(output, render_review_markdown(review), args)
    _json_print(review)
    return review_exit_code(review, args.strict)


def cmd_plan_draft(args) -> int:
    root = canonical_existing_directory(Path(args.repo), "--repo")
    output = _checked_text_output(args.output, "Plan")
    if output.resolve().is_relative_to(root):
        raise SafetyError("Plan output must be outside the analyzed repository")
    scan = scan_repository(
        root,
        max_files=args.max_files,
        max_file_bytes=args.max_file_bytes,
        max_total_bytes=args.max_total_bytes,
        timeout_seconds=args.timeout,
    )
    plan = draft_plan(root, scan, args.classification, args.cloud_profile)
    summary = {
        "operation": "plan-draft",
        "output": str(output),
        "files_scanned": list(scan.texts),
        "prompt_injection_paths": list(scan.prompt_injection_paths),
        "truncated": scan.truncated,
        "gaps": plan["gaps"],
    }
    if args.dry_run:
        _json_print(summary)
        return 0
    _write_text_output(output, render_plan(plan), args)
    _json_print(summary)
    return 0


def cmd_verify(args) -> int:
    styles = parse_overview_styles(args.overview_style)
    _check_styles(args)
    model = _selected_model(
        _apply_direction(
            load_model(canonical_existing_file(Path(args.model), "--model"), "--model"),
            args.direction,
        ),
        args.level,
        styles,
    )
    result = layout_report(model, styles, args.level, args.direction, _look(args))
    result.update(
        operation="verify",
        status="clean" if result["ok"] else "findings",
        verified_scenes=len(result["diagrams"]),
    )
    _json_print(result)
    return 0 if result["ok"] else 1


def _check_styles(args):
    if getattr(args, "overview_style", None) and getattr(args, "level", "all") not in {
        "all",
        "overview",
    }:
        # A malformed argument combination: exit 2, as documented.
        raise ValueError(
            "--overview-style can be used only with --level all or overview"
        )


def cmd_publish(args) -> int:
    _check_styles(args)
    output = canonical_output_directory(Path(args.output))
    styles = parse_overview_styles(args.overview_style)
    fidelity, plan = None, None
    if args.command == "plan-render":
        input_path = canonical_existing_file(Path(args.plan), "--plan")
        source = input_path.read_text(encoding="utf-8")
        plan = parse_plan_document(source)
        blocking = errors(lint_plan(plan, args.gcp_icon_style))
        if blocking:
            raise SafetyError("Plan has blocking findings: " + blocking[0].render())
        model, fidelity = compile_plan(plan, args.gcp_icon_style)
    elif args.command == "analyze":
        input_path = canonical_existing_directory(Path(args.repo), "--repo")
        if output.is_relative_to(input_path) or input_path.is_relative_to(output):
            raise SafetyError("Analysis output must be outside the source repository")
        model, _ = analyze_repository(
            input_path,
            classification=args.classification,
            max_files=args.max_files,
            max_file_bytes=args.max_file_bytes,
            max_total_bytes=args.max_total_bytes,
            timeout_seconds=args.timeout,
            cloud_profile=args.cloud_profile,
        )
    else:
        input_path = canonical_existing_file(Path(args.model), "--model")
        model = load_model(input_path, "--model")
    if input_path.is_relative_to(output):
        raise SafetyError("Output must not contain its input")
    source_model = _apply_direction(model, args.direction)
    model = _selected_model(source_model, args.level, styles)
    # An environment with no instances has no view: record it by the view id it would have.
    # Under all and deployment, _selected_model has validated source_model's deployment.
    empty = (
        [deployment_view_id(e["id"]) for e in empty_environments(source_model["deployment"])]
        if args.level in {"all", "deployment"} and source_model.get("deployment")
        else []
    )
    if fidelity:
        # A single C4 level publishes only that view type (renderers.diagram_specs);
        # all, overview and deployment are measured on the views they draw from.
        kind = ARTIFACT_VIEW_TYPES.get(args.level)
        fidelity = fidelity.select(
            {**model, "views": [v for v in model["views"] if v["type"] == kind]}
            if kind
            else model
        )
    formats = args.format
    paths = expected_artifact_paths(model, formats, styles, args.level)
    paths.append("architecture-report.md")
    if fidelity:
        paths.extend(["plan-fidelity.md", "plan-fidelity.json"])
    if args.command != "plan-render" or args.emit_model:
        paths.append("architecture-model.json")
    changes = ownership_changes(output, "c4", paths)
    summary = {
        "operation": args.command,
        "ok": True,
        "dry_run": bool(args.dry_run),
        "output_root": str(output),
        "files": paths + [OUTPUT_MANIFEST],
        "expected_file_count": len(paths) + 1,
        "formats": sorted(formats),
        "write_confirmation_required": True,
        "overwrite_confirmation_required": output.exists() and any(output.iterdir()),
        "conflicts": changes["conflicts"],
        "overwrites_edited": changes["overwrites_edited"],
    }
    if args.direction:
        summary["direction"] = args.direction
    if args.level in {"all", "overview"}:
        summary["overview_styles"] = list(styles)
    if args.level == "all":
        summary["levels_skipped"] = [
            t for t in ("component", "code") if t not in _view_types(model)
        ] + empty
    elif args.level == "deployment":
        summary["levels_skipped"] = empty
    if args.dry_run:
        _json_print({**summary, "would_remove": changes["remove"]})
        return 0
    require_write_authorization(output, args.confirm_write, args.confirm_overwrite)
    summary["removed"] = changes["remove"]
    with atomic_output_directory(
        output, owner="c4", command=args.command, files=paths
    ) as stage:
        verification = render_artifacts(
            model,
            stage,
            formats,
            styles,
            args.level,
            allow_layout_findings=getattr(args, "allow_layout_findings", False),
            direction=args.direction,
            look=_look(args),
        )
        (stage / "architecture-report.md").write_text(
            render_architecture_report(
                model, verification=verification, logos=args.product_logos == "on"
            ),
            encoding="utf-8", newline="\n",
        )
        if "architecture-model.json" in paths:
            (stage / "architecture-model.json").write_text(
                json.dumps(model, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n"
            )
        if fidelity:
            account = {
                **fidelity.as_dict(),
                "augmented": args.augmented,
                "layout": verification,
                "advisories": [
                    asdict(f)
                    for f in lint_plan(plan, args.gcp_icon_style) + fence_advisories(source)
                    if not f.blocking
                ],
            }
            (stage / "plan-fidelity.json").write_text(
                json.dumps(account, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n"
            )
            (stage / "plan-fidelity.md").write_text(
                "# Plan fidelity\n\n```json\n"
                + json.dumps(account, indent=2, ensure_ascii=False)
                + "\n```\n",
                encoding="utf-8", newline="\n",
            )
    summary.update(write_confirmation_required=False, written=True)
    _json_print(summary)
    return 0


def cmd_examples(args) -> int:
    output = canonical_output_directory(Path(args.output))
    styles = parse_overview_styles(args.overview_style)
    paths = []
    for index, scenario in enumerate(SCENARIOS):
        paths.extend(
            scenario["id"] + "/" + p
            for p in expected_artifact_paths(
                example_model(index), args.format, styles
            )
        )
        paths.extend(
            scenario["id"] + "/" + p
            for p in ("architecture-model.json", "architecture-plan.md")
        )
    paths.append("index.md")
    paths.append("README.md")
    changes = ownership_changes(output, "examples", paths)
    if args.dry_run:
        _json_print(
            {
                "operation": "examples",
                "ok": True,
                "dry_run": True,
                "files": paths + [OUTPUT_MANIFEST],
                "systems": len(SCENARIOS),
                "would_remove": changes["remove"],
                "conflicts": changes["conflicts"],
                "overwrites_edited": changes["overwrites_edited"],
            }
        )
        return 0
    require_write_authorization(output, args.confirm_write, args.confirm_overwrite)
    with atomic_output_directory(
        output, owner="examples", command="examples", files=paths
    ) as stage:
        for index, scenario in enumerate(SCENARIOS):
            folder = stage / scenario["id"]
            folder.mkdir(exist_ok=True)
            model = _apply_direction(example_model(index), args.direction)
            write_rendered_artifacts(
                model, folder, args.format, styles, direction=args.direction, look=_look(args)
            )
            (folder / "architecture-model.json").write_text(
                json.dumps(model, indent=2), encoding="utf-8", newline="\n"
            )
            (folder / "architecture-plan.md").write_text(
                render_plan(example_plan(index)), encoding="utf-8", newline="\n"
            )
        (stage / "README.md").write_text(
            "# Fictional Architecture Suite examples\n\nGenerated by the runtime; all facts are illustrative.\n",
            encoding="utf-8", newline="\n",
        )
        (stage / "index.md").write_text(
            "# Fictional examples\n\n"
            + "\n".join(
                f"- [{s['name']}]({s['id']}/architecture-plan.md)" for s in SCENARIOS
            )
            + "\n",
            encoding="utf-8", newline="\n",
        )
    _json_print(
        {
            "operation": "examples",
            "ok": True,
            "dry_run": False,
            "write_confirmation_required": False,
            "written": True,
            "files": paths + [OUTPUT_MANIFEST],
            "removed": changes["remove"],
            "conflicts": changes["conflicts"],
            "overwrites_edited": changes["overwrites_edited"],
        }
    )
    return 0


COMMAND_HELP = {
    "analyze": "scan a repository and write diagrams directly",
    "render": "render diagrams from an existing architecture-model.json",
    "plan-draft": "draft plan.md from a repository (inferred candidates)",
    "plan-lint": "check plan.md for errors and advisory findings",
    "plan-review": "report per-level readiness, evidence coverage and gaps of plan.md",
    "plan-render": "render diagrams from plan.md",
    "verify": "check layout of the diagrams a model would produce, without writing",
    "examples": "write the fictional example diagram sets",
}


def _write_flags(p) -> None:
    p.add_argument(
        "--dry-run", action="store_true", help="show what would be written; write nothing"
    )
    p.add_argument(
        "--confirm-write", action="store_true", help="authorize writing (required to write)"
    )
    p.add_argument(
        "--confirm-overwrite",
        action="store_true",
        help="allow writing into a folder that already has files",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="architecture-suite")
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument(
        "--browser",
        choices=BROWSER_CHOICES,
        help="engine for PNG and Visio icons: resvg, without a browser (auto, the default, "
        "or resvg), Playwright's Chromium (playwright), Playwright with installed "
        "Chrome/Edge (chrome) or Chrome/Edge headless without Playwright (chrome-cli); "
        "ELK layout without Node uses the first browser that works; "
        "also ARCHITECTURE_SUITE_BROWSER",
    )
    commands = parser.add_subparsers(
        dest="command", required=True, title="commands", metavar="COMMAND"
    )
    from .extensions import HelpFormatter, register_commands

    register_commands(commands)
    commands.add_parser(
        "doctor",
        help="check that the offline runtime is ready (assets, layout engine, browser)",
        formatter_class=HelpFormatter,
    ).set_defaults(func=cmd_doctor)
    setup = commands.add_parser(
        "setup",
        help="after pip or pipx install: download Chromium if Node.js is missing, then "
        "run doctor",
        formatter_class=HelpFormatter,
    )
    setup.add_argument(
        "--no-browser",
        action="store_true",
        help="never download Chromium; ELK layout then needs Node.js",
    )
    setup.set_defaults(func=cmd_setup)
    for name in (
        "analyze",
        "render",
        "plan-draft",
        "plan-lint",
        "plan-review",
        "plan-render",
        "verify",
        "examples",
    ):
        p = commands.add_parser(
            name,
            help=COMMAND_HELP[name],
            description=COMMAND_HELP[name],
            formatter_class=HelpFormatter,
        )
        if name in {"analyze", "plan-draft"}:
            p.add_argument(
                "--repo", required=True, help="repository folder to scan (read-only)"
            )
            p.add_argument(
                "--classification",
                default="Internal"
                if name == "plan-draft"
                else "Inherited from source repository",
                help="data classification label written into the output",
            )
            p.add_argument(
                "--cloud-profile",
                choices=("none", *PROFILE_PROVIDERS),
                default="none",
                help="cloud service detection rules to apply",
            )
            for flag, default, text in (
                ("max-files", 2000, "maximum number of files to scan"),
                (
                    "max-file-bytes",
                    400000 if name == "plan-draft" else 1000000,
                    "skip files larger than this many bytes",
                ),
                ("max-total-bytes", 50000000, "stop scanning after this many bytes"),
            ):
                p.add_argument("--" + flag, type=int, default=default, help=text)
            p.add_argument(
                "--timeout", type=float, default=45.0, help="scan time limit in seconds"
            )
        if name in {"render", "verify"}:
            p.add_argument(
                "--model",
                required=True,
                help="architecture-model.json from plan-render --emit-model or analyze",
            )
        if name in {"plan-lint", "plan-review", "plan-render"}:
            p.add_argument("--plan", required=True, help="plan.md file to read")
            p.add_argument(
                "--gcp-icon-style",
                choices=("auto", "modern", "legacy"),
                default=None,
                help="GCP icon set; overrides gcp_icon_style in the plan",
            )
        if name == "plan-lint":
            p.add_argument(
                "--strict",
                action="store_true",
                help="treat advisory findings as failures (exit 1)",
            )
            p.set_defaults(func=cmd_plan_lint)
            continue
        if name == "plan-review":
            p.add_argument(
                "--strict",
                action="store_true",
                help="exit 1 when any level is blocked or has findings",
            )
            p.add_argument("--output", help="Also write the review as Markdown to this file")
            _write_flags(p)
            p.set_defaults(func=cmd_plan_review)
            continue
        if name != "plan-draft":
            p.add_argument(
                "--overview-style",
                action="append",
                metavar="STYLE[,STYLE...]",
                help="overview styles (executive, progressive, hierarchy, "
                "small-multiples, complete, or all); repeat or comma-separate; "
                "only with --level all or overview",
            )
            p.add_argument(
                "--direction",
                choices=DIRECTIONS,
                default=None,
                help="reading direction of every diagram: right (left to right), "
                "down (top to bottom) or auto (whichever lays out better); overrides "
                "the plan's layout section and the model's view directions",
            )
            p.add_argument(
                "--detail",
                choices=DETAILS,
                default="standard",
                help="text on the diagrams: standard (a name and one line on each card) or "
                "full (every description and protocol too)",
            )
            p.add_argument(
                "--expand-zones",
                action="store_true",
                help="draw every availability zone, also when several hold the same things",
            )
            p.add_argument(
                "--product-logos",
                choices=("on", "off"),
                default="on",
                help="logos of products such as Python or Django on containers without a cloud "
                "icon; off draws the suite's own icons",
            )
            if name != "examples":
                p.add_argument(
                    "--level",
                    choices=ARTIFACT_LEVELS,
                    default="all",
                    help="C4 level or view to produce",
                )
        if name == "verify":
            p.set_defaults(func=cmd_verify)
            continue
        p.add_argument("--output", required=True, help="dedicated output folder")
        if name in {"render", "analyze", "plan-render", "examples"}:
            p.add_argument(
                "--format",
                type=_parse_formats,
                default=DEFAULT_FORMATS.copy(),
                help="output formats, case-insensitive: " + FORMAT_HELP + " (default: mermaid,png)",
            )
        if name == "plan-render":
            p.add_argument(
                "--emit-model",
                action="store_true",
                help="also write architecture-model.json (needed by explore, diff and check)",
            )
            p.add_argument(
                "--augmented",
                action="store_true",
                help="record in the fidelity report that the plan adds architectural judgment",
            )
            p.add_argument(
                "--allow-layout-findings",
                action="store_true",
                help="write diagrams despite layout findings (report them to the user)",
            )
        _write_flags(p)
        p.set_defaults(
            func=cmd_plan_draft
            if name == "plan-draft"
            else cmd_examples
            if name == "examples"
            else cmd_publish
        )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    previous = os.environ.get("ARCHITECTURE_SUITE_BROWSER")
    if args.browser:
        os.environ["ARCHITECTURE_SUITE_BROWSER"] = args.browser
    try:
        return int(args.func(args))
    except SafetyError as exc:
        print(f"architecture-suite: {exc}", file=sys.stderr)
        return 3
    except (OSError, ValueError, RecursionError) as exc:
        print(f"architecture-suite: error: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # a bug, not a finding: never exit 1 (lint findings) or 2
        print(
            f"architecture-suite: internal error: {type(exc).__name__}: {exc}\n"
            "This is a bug in Architecture Suite; please report it with the command "
            "and input that caused it.",
            file=sys.stderr,
        )
        return 4
    finally:  # --browser applies to this call only, not to later in-process calls
        if previous is None:
            os.environ.pop("ARCHITECTURE_SUITE_BROWSER", None)
        else:
            os.environ["ARCHITECTURE_SUITE_BROWSER"] = previous
