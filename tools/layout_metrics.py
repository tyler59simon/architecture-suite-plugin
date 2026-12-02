"""Layout metric snapshot for the examples: catch a layout that gets worse. Offline.

    python tools/layout_metrics.py            # compare with examples/layout-metrics.json; exit 1 if worse
    python tools/layout_metrics.py --update   # rewrite the snapshot from the current layouts

The slow test tests/test_layout_golden.py runs the same comparison, one case per plan.
Run --update only after reviewing a layout change on purpose: the snapshot diff is the record
that a worse number was accepted. The example generators never touch it.
"""

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/architecture-suite-runtime/scripts"))

from architecture_suite.cli import _selected_model  # noqa: E402
from architecture_suite.examples import example_model  # noqa: E402
from architecture_suite.plan import compile_plan, parse_plan_document  # noqa: E402
from architecture_suite.renderers import _layout_report, _built  # noqa: E402

SNAPSHOT = ROOT / "examples/layout-metrics.json"
METRICS = ("crossings", "bends", "detour_excess_max", "label_reach_max")
PAYMENTS = "examples/payments/plans/{}-architecture-plan.md"
RIDE = "examples/ride-dispatch/plans/architecture-plan.md"
LARGE = ("progressive", "small-multiples", "complete")

# What the example generators render (tools/generate_payments_samples.py,
# generate_gcp_samples.py and generate_samples.py): source, level, overview styles, direction.
CASES = {
    "payments-aws": (PAYMENTS.format("aws"), "all", ("executive", "hierarchy"), None),
    "payments-aws-large-overviews": (PAYMENTS.format("aws"), "overview", LARGE, None),
    "payments-aws-left-to-right": (PAYMENTS.format("aws"), "all", ("executive",), "right"),
    "payments-gcp": (PAYMENTS.format("gcp"), "all", ("executive", "hierarchy"), None),
    "payments-gcp-large-overviews": (PAYMENTS.format("gcp"), "overview", LARGE, None),
    "ride-dispatch": (RIDE, "all", ("executive", "progressive", "hierarchy"), None),
    "ride-dispatch-large-overviews": (RIDE, "overview", ("small-multiples", "complete"), None),
    "starter-order-platform": (0, "all", ("all",), None),
    "starter-research-portal": (1, "all", ("all",), None),
    "starter-telemetry-platform": (2, "all", ("all",), None),
}


def metrics(case: str) -> dict:
    """{view base: {metric: value}} for one case, laid out with the current code."""
    source, level, styles, direction = CASES[case]
    if isinstance(source, int):
        model = example_model(source)
    else:
        plan = parse_plan_document((ROOT / source).read_text(encoding="utf-8"))
        model = _selected_model(compile_plan(plan)[0], level, styles)
    report = _layout_report(_built(model, styles, level, direction))["diagrams"]
    return {
        base: {
            **{name: value[name] for name in METRICS},
            "findings": len(value["findings"]),
            "warnings": len(value["warnings"]),
        }
        for base, value in report.items()
    }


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
    failed = False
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
