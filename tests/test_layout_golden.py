"""Layout metrics of every example view must not get worse than examples/layout-metrics.json.

Accepting a worse layout on purpose: python tools/layout_metrics.py --update, and review the diff.
"""

import pytest

from layout_metrics import CASES, compare, load_snapshot, metrics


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
