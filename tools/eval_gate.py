"""Check a `claude plugin eval` result: every run of every case must pass.

    python tools/eval_gate.py                  # newest evals/results/*/aggregate-result.json
    python tools/eval_gate.py path/to/result.json

Prints runs passed per case and the cost. Exits 1 when any run failed or the
run stopped at its cost ceiling. `--threshold` in `claude plugin eval` compares
each case's mean score, so a case with one failed run out of three can pass it.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main(argv: list[str]) -> int:
    if argv:
        path = Path(argv[0])
    else:
        results = sorted((ROOT / "evals" / "results").glob("*/aggregate-result.json"))
        if not results:
            sys.exit("No results in evals/results/; run claude plugin eval first.")
        path = results[-1]
    result = json.loads(path.read_text(encoding="utf-8"))
    print(path)
    failed = []
    for case in result["cases"]:
        runs = case["arms"]["with"]
        passed = sum(1 for run in runs if run["passed"])
        print(f"{passed}/{len(runs)}  {case['name']}")
        if passed < len(runs):
            failed.append(case["name"])
    print(f"Cost: ${result['costUsd']:.2f}")
    if result["partial"]:
        print("Stopped at the cost ceiling; not every case ran.")
    if failed:
        print("Not every run passed: " + ", ".join(failed))
    return 1 if failed or result["partial"] else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
