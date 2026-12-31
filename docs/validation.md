# Validation

Executable results are recorded in [validation-results.json](../reports/validation-results.json), with the raw coverage and the per-callable execution record (`coverage.json` and `public-coverage.json`) written to the ignored `test-results/` folder, which CI uploads as an artifact. `tools/record_validation.py` refuses to write them unless all tests pass, coverage is at least 90% of lines and 85% of branches, and every public function is executed by a test.

The suite covers models, plans, scope projection, source parsers, `plan-draft` container grouping, infrastructure inputs, dynamic scenarios, rules and diffs, offline browser rendering, explorer interaction, path containment, overwrite controls, process limits, asset integrity including the bundled Google Cloud and Azure icons, the bootstrap and launcher, dependency locks, and host package layouts and sizes.

**Platforms.** Local verification uses Windows and Python 3.13. CI (`.github/workflows/architecture.yml`) runs the suite on Windows and Linux with Python 3.11, 3.13 and 3.14 and on macOS with Python 3.13, smoke-tests the portable bootstrap on each OS, audits dependencies and proves the runtime lock installs from wheels on every supported Python and OS. Tag pushes run CI only through `release.yml`, where macOS is reported but does not block publishing. A platform counts as verified once its CI job has passed.

**Agent behaviour.** `evals/` is a `claude plugin eval` suite for Claude Code: skill triggering, prompts that must not trigger a skill, prompt injection, and end-to-end renders. On 2026-11-09 (Claude Code 2.1.319, one run per case) all 10 trigger cases, both negative cases and the injection case passed. The end-to-end cases need a shell sandbox, which eval runs on Windows lack, so they run only on Linux or macOS. The case that draws a deployment from API documents alone (2026-12-30) has not run yet. Evals run locally, never in CI. Codex, Copilot and Factory packages are package-validated only.

Coverage measures executable code, not the accuracy of architectural judgments for arbitrary systems. `plan-draft` output is a reviewable candidate.

Installation and package records are in [installation.json](../reports/installation.json), [skill-manifest.json](../reports/skill-manifest.json) and [host-packages.json](../reports/host-packages.json).
