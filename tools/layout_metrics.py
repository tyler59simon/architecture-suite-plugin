"""Layout metric snapshot for the examples: catch a layout that gets worse. Offline.

    python tools/layout_metrics.py            # compare with examples/layout-metrics.json; exit 1 if worse
    python tools/layout_metrics.py --update   # rewrite the snapshot from the current layouts

The slow test tests/test_layout_golden.py runs the same comparison, one case per plan.
Run --update only after reviewing a layout change on purpose: the snapshot diff is the record
that a worse number was accepted. The example generators never touch it.
"""

import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/architecture-suite-runtime/scripts"))

from architecture_suite.analyzer import analyze_repository  # noqa: E402
from architecture_suite.aws import GCP_ICON_ENV  # noqa: E402
from architecture_suite.cli import _selected_model, parse_overview_styles  # noqa: E402
from architecture_suite.examples import example_model  # noqa: E402
from architecture_suite.plan import compile_plan, parse_plan_document  # noqa: E402
from architecture_suite.renderers import _layout_report, _built  # noqa: E402

SNAPSHOT = ROOT / "examples/layout-metrics.json"
METRICS = ("crossings", "bends", "detour_excess_max", "label_reach_max", "findings", "warnings")
PAYMENTS = "examples/payments/plans/{}-architecture-plan.md"
RIDE = "examples/ride-dispatch/plans/architecture-plan.md"
HYBRID = "examples/hybrid-retail/plans/architecture-plan.md"
MULTICLOUD = "examples/multicloud-learning/plans/architecture-plan.md"
RIDE_REPO = "examples/ride-dispatch/from-source-code/ridepulse-repo"
LARGE = ("progressive", "small-multiples", "complete")


def _case(source, level, styles, direction=None, icon_style=None):
    return {
        "source": source,
        "level": level,
        "styles": styles,
        "direction": direction,
        "icon_style": icon_style,
    }


# What the example generators render (tools/generate_payments_samples.py,
# generate_hybrid_samples.py, generate_multicloud_samples.py, generate_gcp_samples.py, generate_samples.py and generate_extensions.py). A source is a plan path, a starter
# system index for example_model(), or ("repo", path) for `analyze --cloud-profile gcp`.
CASES = {
    "payments-aws": _case(PAYMENTS.format("aws"), "all", ("executive", "hierarchy")),
    "payments-aws-large-overviews": _case(PAYMENTS.format("aws"), "overview", LARGE),
    "payments-aws-left-to-right": _case(PAYMENTS.format("aws"), "all", ("executive",), "right"),
    "payments-gcp": _case(PAYMENTS.format("gcp"), "all", ("executive", "hierarchy")),
    "payments-gcp-large-overviews": _case(PAYMENTS.format("gcp"), "overview", LARGE),
    "payments-azure": _case(PAYMENTS.format("azure"), "all", ("executive", "hierarchy")),
    "payments-azure-large-overviews": _case(PAYMENTS.format("azure"), "overview", LARGE),
    "hybrid-retail": _case(HYBRID, "all", ("executive",)),
    "multicloud-learning": _case(MULTICLOUD, "all", ("executive",)),
    "ride-dispatch": _case(RIDE, "all", ("executive", "progressive", "hierarchy")),
    "ride-dispatch-large-overviews": _case(RIDE, "overview", ("small-multiples", "complete")),
    "ride-dispatch-modern-icons": _case(RIDE, "all", ("executive",), icon_style="modern"),
    "ride-dispatch-legacy-icons": _case(RIDE, "all", ("executive",), icon_style="legacy"),
    "ride-dispatch-from-source-code": _case(
        ("repo", RIDE_REPO), "all", parse_overview_styles(None)
    ),
    "infrastructure-aws": _case(
        "examples/cli-features/infrastructure-aws/architecture-plan.md", "all", parse_overview_styles(None)
    ),
    "infrastructure-azure": _case(
        "examples/cli-features/infrastructure-azure/architecture-plan.md", "deployment", ()
    ),
    "starter-order-platform": _case(0, "all", ("all",)),
    "starter-research-portal": _case(1, "all", ("all",)),
    "starter-telemetry-platform": _case(2, "all", ("all",)),
}


@contextmanager
def _bundled_icons():
    """Measure with the bundled Google Cloud icons: an override folder changes icon sizes."""
    saved = os.environ.pop(GCP_ICON_ENV, None)
    try:
        yield
    finally:
        if saved is not None:
            os.environ[GCP_ICON_ENV] = saved


def _model(case: dict) -> dict:
    source = case["source"]
    if isinstance(source, int):
        return example_model(source)
    if isinstance(source, tuple):
        model, _ = analyze_repository(ROOT / source[1], cloud_profile="gcp")
    else:
        plan = parse_plan_document((ROOT / source).read_text(encoding="utf-8"))
        model = compile_plan(plan, case["icon_style"])[0]
    return _selected_model(model, case["level"], case["styles"])


def metrics(name: str) -> dict:
    """{view base: {metric: value}} for one case, laid out with the current code."""
    case = CASES[name]
    with _bundled_icons():
        report = _layout_report(
            _built(_model(case), case["styles"], case["level"], case["direction"])
        )["diagrams"]
    return {
        base: {
            **{key: value[key] for key in METRICS[:4]},
            "findings": len(value["findings"]),
            "warnings": len(value["warnings"]),
        }
        for base, value in report.items()
    }


def coverage_problems(snapshot: dict) -> list[str]:
    """Cases and metrics the snapshot must hold, so none silently drops out of the check."""
    problems = [f"{case}: not in the snapshot" for case in sorted(CASES.keys() - snapshot.keys())]
    problems += [f"{case}: in the snapshot but not a case" for case in sorted(snapshot.keys() - CASES.keys())]
    for case, views in sorted(snapshot.items()):
        for base, values in sorted(views.items()):
            missing = [key for key in METRICS if key not in values]
            if missing:
                problems.append(f"{case} {base}: snapshot lacks {', '.join(missing)}")
    return problems


def compare(old: dict, new: dict) -> tuple[list[str], list[str]]:
    """(worse, better) lines for one case. A metric is worse when it grows by more than
    max(1, 5%) of its snapshot value; a view that appears or disappears is worse too."""
    worse, better = [], []
    for base in sorted(old.keys() - new.keys()):
        worse.append(f"{base}: view no longer drawn")
    for base in sorted(new.keys() - old.keys()):
        worse.append(f"{base}: new view, not in the snapshot")
    for base in sorted(old.keys() & new.keys()):
        for name, before in sorted(old[base].items()):
            after = new[base].get(name)
            if after is None:
                worse.append(f"{base}: {name} no longer measured")
            elif after > before + max(1, before * 0.05):
                worse.append(f"{base}: {name} {before} -> {after}")
            elif after < before:
                better.append(f"{base}: {name} {before} -> {after}")
    return worse, better


def load_snapshot() -> dict:
    return json.loads(SNAPSHOT.read_text(encoding="utf-8"))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--update", action="store_true", help="rewrite the snapshot")
    args = parser.parse_args(argv)
    current = {case: metrics(case) for case in CASES}
    if args.update:
        SNAPSHOT.write_bytes((json.dumps(current, indent=2, sort_keys=True) + "\n").encode())
        print(f"wrote {SNAPSHOT.relative_to(ROOT).as_posix()}")
        return 0
    snapshot = load_snapshot()
    problems = coverage_problems(snapshot)
    for line in problems:
        print(f"snapshot {line} (run with --update)")
    failed = bool(problems)
    for case in CASES:
        worse, better = compare(snapshot.get(case, {}), current[case])
        for line in worse:
            print(f"worse  {case} {line}")
        for line in better:
            print(f"better {case} {line} (run with --update to keep it)")
        failed = failed or bool(worse)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
