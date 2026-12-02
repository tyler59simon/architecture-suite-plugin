"""Layout metrics of every example view must not get worse than examples/layout-metrics.json.

Accepting a worse layout on purpose: python tools/layout_metrics.py --update, and review the diff.
"""

import pytest

import os

from architecture_suite.aws import GCP_ICON_ENV, gcp_icon_root
from layout_metrics import (
    CASES,
    _bundled_icons,
    compare,
    coverage_problems,
    load_snapshot,
    metrics,
)


def test_metrics_use_the_bundled_icons_even_with_an_override(monkeypatch, tmp_path):
    """An icon override folder changes icon sizes, so it must not reach the snapshot."""
    monkeypatch.setenv(GCP_ICON_ENV, str(tmp_path))
    assert gcp_icon_root() == tmp_path
    with _bundled_icons():
        assert gcp_icon_root() != tmp_path
    assert os.environ[GCP_ICON_ENV] == str(tmp_path)  # restored afterwards


def test_snapshot_covers_every_case_and_metric():
    """A case or metric missing from the snapshot would silently stop being checked."""
    assert not coverage_problems(load_snapshot())
    first, *rest = CASES
    broken = {case: {"v": {"bends": 1}} for case in rest} | {"retired": {}}
    problems = coverage_problems(broken)
    assert f"{first}: not in the snapshot" in problems
    assert "retired: in the snapshot but not a case" in problems
    assert any("snapshot lacks crossings" in p for p in problems)


@pytest.mark.slow
@pytest.mark.parametrize("case", sorted(CASES))
def test_example_layouts_are_no_worse_than_the_snapshot(case):
    snapshot = load_snapshot()
    assert case in snapshot, f"{case} is missing; run python tools/layout_metrics.py --update"
    worse, _ = compare(snapshot[case], metrics(case))
    assert not worse, f"{case} layout got worse:\n" + "\n".join(worse)


def test_compare_flags_growth_beyond_the_margin_and_changed_views():
    old = {"a": {"bends": 40, "crossings": 0}, "gone": {"bends": 1}}
    within = {"a": {"bends": 42, "crossings": 1}, "gone": {"bends": 1}}
    assert compare(old, within) == ([], [])
    worse, better = compare(old, {"a": {"bends": 43, "crossings": 2}, "new": {"bends": 0}})
    assert worse == [
        "gone: view no longer drawn",
        "new: new view, not in the snapshot",
        "a: bends 40 -> 43",
        "a: crossings 0 -> 2",
    ]
    assert compare(old, {"a": {"bends": 30, "crossings": 0}, "gone": {"bends": 1}}) == (
        [],
        ["a: bends 40 -> 30"],
    )
