# Runtime and contracts

## Setup and invocation

Python 3.11-3.14 is required. Run the portable setup once (needs network):

```text
python <skill-directory>/scripts/bootstrap.py [--target DIR] [--no-browser]
```

It creates `~/.architecture-suite/runtime`, a virtual environment holding only the hash-pinned dependencies from `scripts/requirements-runtime.lock` (`pip install --require-hashes --only-binary=:all:`), installs the pinned Chromium (about 150 MB) only when Node.js is not found and `--no-browser` is not given, records which lock it was built from, and runs `doctor`. Chromium is needed only to run ELK layout without Node.js: PNGs and Visio icons use resvg either way. With `--no-browser` and no Node.js, layout uses an installed Google Chrome or Microsoft Edge. If the interpreter running bootstrap is outside 3.11-3.14, bootstrap finds a supported one (Windows `py -3.X`, otherwise `python3.X` on PATH) and uses it.

Skill code is never installed into that environment. Run the CLI through the skill's own launcher, so a plugin update takes effect immediately:

```text
~/.architecture-suite/runtime/Scripts/python.exe <skill-directory>/scripts/architecture-suite.py <command>   # Windows
~/.architecture-suite/runtime/bin/python <skill-directory>/scripts/architecture-suite.py <command>           # macOS/Linux
```

Without an agent, the same runtime installs from PyPI: `pipx install architecture-suite` (or `uv tool install architecture-suite`), then `architecture-suite setup [--no-browser]` once, which installs Playwright's Chromium only when Node.js is not found and `--no-browser` is not given, then runs `doctor` and exits with its code. `ARCHITECTURE_SUITE_LAYOUT_HOST=browser` makes it install Chromium even when Node.js is found. On Linux without Node.js, Chromium also needs system libraries: if `doctor` fails after the download, run `sudo <venv python> -m playwright install-deps chromium`. The direct dependencies are pinned to the lock's versions, but pip resolves their own dependencies within the ranges they declare, without hash checking, so a PyPI install can hold versions that the release audit did not check; for exactly the audited set, use bootstrap. `runtime_deps` reports `unmanaged` there.

In a development checkout, `pip install -e .` provides the `architecture-suite` console command and `python -m architecture_suite`. ELK prefers a local Node.js and falls back to local Chromium. `ARCHITECTURE_SUITE_LAYOUT_HOST=node|browser` pins the host; `ARCHITECTURE_SUITE_NODE` selects a Node executable.

### Engine for PNG and Visio icons

`architecture-suite --browser <choice> <command>` (or `ARCHITECTURE_SUITE_BROWSER=<choice>`) picks what rasterizes PNGs and Visio icons. `ARCHITECTURE_SUITE_CHROME` points at a specific Chrome or Edge executable; otherwise the usual install locations are searched.

| Choice | Engine | Notes |
|---|---|---|
| `auto` (default) | resvg (`resvg_py`, installed with the pinned dependencies); a browser, as for `resvg` below, only if `resvg_py` is missing | |
| `resvg` | resvg, without a browser | Text comes from the bundled Roboto. Text and line edges are slightly lighter than in Chromium's output; positions and content are the same. SVG that refers to anything but an inline `data:` URI is refused, as the browser page's CSP does |
| `playwright` | Playwright with its pinned Chromium (installed by bootstrap only when Node.js is missing) | The reference browser output |
| `chrome` | Playwright driving the installed Chrome or Edge (known limit in 1.3.0: the screenshot times out on CI runners, Linux and Windows, though it works on a desktop; if it times out, use `chrome-cli` or `playwright`) | Compared with `playwright`: no pinned browser version, so Chrome updates can make output drift slightly, and a much newer Chrome may not work with the pinned Playwright |
| `chrome-cli` | Chrome or Edge's own headless screenshot mode, without Playwright (it sometimes times out on GitHub-hosted Windows runners and works on a rerun) | As `chrome`, plus: no ELK browser layout (used only without Node.js); a fixed time budget instead of a wait for fonts and images; the page's CSP and a DNS block instead of request blocking; a new browser per PNG and per Visio icon; less detailed errors |

When a browser is needed (one of the three browser choices, or ELK layout without Node.js), `auto` and `resvg` take the first that works: `playwright` if its Chromium is installed, else `chrome`, else `chrome-cli` when Playwright is missing or cannot launch the installed browser. An explicit browser choice never falls back; it fails with a message naming the fix. All inputs are inline, so in testing the three browser choices produced identical PNGs and icons.

Only setup accesses the network. AWS and Google Cloud icon sets are bundled. Provenance, licenses and SHA-256 values are in `scripts/architecture_suite/assets/{provenance.json,manifest.json,licenses/}`. Generation never downloads dependencies, contacts AWS or Google Cloud, or executes repository code.

## Commands

Use the path-based launcher if the console command is not on PATH.

```text
architecture-suite doctor
architecture-suite setup [--no-browser]
architecture-suite plan-draft --repo <repo> --output <plan.md> --dry-run
architecture-suite plan-draft --repo <repo> --output <plan.md> --confirm-write
architecture-suite plan-lint --plan <plan.md> [--strict]
architecture-suite plan-review --plan <plan.md> [--strict] [--output <plan-review.md> --dry-run|--confirm-write]
architecture-suite plan-render --plan <plan.md> --output <out> --overview-style progressive --dry-run
architecture-suite plan-render --plan <plan.md> --output <out> --overview-style progressive --confirm-write
architecture-suite analyze --repo <repo> --output <out> --cloud-profile aws --level container --confirm-write
architecture-suite render --model <model.json> --output <out> --format mermaid,drawio,png,svg --level code --confirm-write
architecture-suite verify --model <model.json> --overview-style all
architecture-suite examples --output <out> --overview-style all --confirm-write
```

`analyze`, `render`, `plan-render`, and `verify` accept `--level all|system|container|component|code|overview|deployment` (default all). `all` publishes every level the plan has evidence for and lists missing deeper levels under `levels_skipped`. Scoped requests validate the required contiguous prefix but publish only the selected level. `deployment` publishes only the `06-<provider>-deployment` diagram and needs evidence only down to containers (components when the plan has them); it fails when the plan has no deployment section. `--overview-style` is repeatable and comma-separated; allowed styles are executive, progressive, hierarchy, small-multiples, complete, or all. CLI default: progressive. Styles apply only to all/overview.

`analyze`, `render`, `plan-render`, `verify` and `examples` accept `--direction auto|down|right`. `right` lays every diagram out left to right, `down` top to bottom, and `auto` builds both and keeps the one with fewer layout findings. The flag overrides the plan's `layout` section and the model's view directions, and is written into every view of `architecture-model.json`. Without it, each view keeps its own direction (default auto). Overview and deployment diagrams follow the containers view's direction, so a plan-wide `layout.direction`, `layout.views.containers` or the flag covers them too. Mermaid and PlantUML text use the direction the layout used. An overview with no arrows (`hierarchy`) has nothing to orient, so it looks the same either way.

Without `--format`, publication writes mermaid,png. Add `drawio`, `svg`, `visio` or `plantuml` for editable Draw.io, SVG, Visio (`.vsdx`) or C4-PlantUML (`.puml`); `--format all` writes all six, as `scenario-render` does by default. `--format visio` writes editable Visio drawings: shapes, connectors glued to their boxes, and cloud icons embedded as PNG. `--format plantuml` writes C4-PlantUML text that includes the `<C4/...>` library bundled with PlantUML, so it renders offline in any recent PlantUML; PlantUML computes its own layout, and claims that are not observed carry a dashed `claim` tag. `examples` takes the same `--format` (default mermaid,png). `plan-render --emit-model` emits internal JSON; otherwise the editable plan is the source of truth. `--augmented` records architectural judgment. `--allow-layout-findings` records accepted defects in fidelity reports.

`plan-review` reports whether each level (system, container, component, code and, with a deployment section, deployment) would render, the deepest ready C4 level, evidence and technology coverage, the claim-status mix, and findings. Findings are the plan-lint findings (including the `placeholder` advisory for leftover template text, which also fails `plan-lint --strict`) plus review advisories (`no-people`, `no-external-systems`, `isolated-element`, `missing-technology`, `observed-without-evidence`, `thin-description`, `unplaced-container`, `crowded-view`, `dropped-flow`); each has a `level` and, where a person can answer it, a `question`. It never edits the plan. `--output` also writes the review as Markdown (dry run, then `--confirm-write`). Exit code 1 means lint errors, or any finding under `--strict`. Planning guide: `planning.md`.

Scan defaults: 2,000 files, 1,000,000 bytes per file, 50,000,000 total bytes, 45 seconds. `plan-draft` uses 400,000 bytes per file. Override with `--max-files`, `--max-file-bytes`, `--max-total-bytes`, `--timeout`. Symlinks/reparse points, vendor/build directories, `.env` and unsupported files are excluded. Invalid UTF-8 and oversized files become gaps. Credential-like values are redacted before evidence is saved: known token formats, connection strings with a password, private keys, `password=value`-style assignments, and `password: value` pairs whose value is quoted, contains a digit or is a long opaque token (so `password: str` and prose are kept). A plan containing one fails lint with a `credential` finding that names the field. Draft classification defaults to Internal; analyze uses Inherited from source repository.

Exit codes: 0 success; 1 lint/verification findings (including strict advisories); 2 malformed input/arguments; 3 safety, write-control, integrity, or dependency failure; 4 internal error (a bug in Architecture Suite; the message names the exception). A missing or oversized (over 20 MB) input file or folder is code 2 and names the flag and the resolved path (`--model: no such file: <path>`); a symlink or reparse point in an input path is code 3. Publication rejects an invalid selected model with code 3. Dry runs scan/compile/validate and list paths, but do not render or write. Writes stage a complete result and roll back failed promotion; unrelated existing files are preserved when overwrite is authorized. Each publication records the files it generated, with SHA-256 hashes, in `.architecture-suite-manifest.json` at the output root. The C4 commands (`render`, `analyze`, `plan-render`) share one owner, `examples` has its own, and each extension command has its own. On the next publication by the same owner, files it generated before but no longer produces (a renamed scope, a dropped level or format, `--emit-model` left out) are removed if unchanged. Files edited since then are kept and listed under `conflicts`, and files no manifest lists are never touched. Generated files that this run writes again but that were edited since the last run are replaced and listed under `overwrites_edited`. Dry runs list `would_remove`, `conflicts` and `overwrites_edited`; writes report `removed`. A folder without a manifest is adopted without deleting anything. A malformed manifest stops publication with code 3.

Artifact folders: `01-system-context`, `02-containers`, `03-components`, `04-code`, `05-overview`, `06-aws-deployment` or `06-gcp-deployment`. Repeated scopes are `component-<container-id>` and `code-<component-id>`; overviews are `overview-<style>`. Reports: `architecture-report.md`, `plan-fidelity.md`, `plan-fidelity.json`. `architecture-model.json` is not a normal report: `plan-render` writes it only with `--emit-model` (and removes an earlier copy when it is left out), while `analyze` and `render` always write it. Examples use `index.md`.

`plan-fidelity.json` (and the same JSON in `plan-fidelity.md`) compares the plan with what was rendered:
- `declared`: what the plan has: `elements`, `element_types` (count per type), `flows` and `views`, counted over the whole compiled model.
- `compiled`: what the counted views draw: `elements` and `element_types` that appear in at least one view, `flows` drawn in at least one view, `arrows` (one per source, destination and view, so it can exceed `flows`) and `views`. A single C4 level (`--level system`, `container`, `component` or `code`) counts only that level's views. `all`, `overview` and `deployment` count the C4 views their diagrams are drawn from; the overview and deployment diagrams themselves are not measured.
- `merged`: arrows in the counted views that carry more than one flow (`<arrow-id>: <flow ids>`).
- `dropped`: flows that no view of the whole model draws (`<flow-id>: collapses within every view`). `lossless` is true when it is empty.
- `unviewed`: elements no counted view shows. A `--level` choice fills it (for example, components and code under `--level container`); it does not change `lossless`.
- `views`: the counted view ids.
- `per_view`: for each counted view, the `elements` it draws (not counting the boundary frame), its `arrows`, and `hidden_flows`, the flows it does not draw although one endpoint is inside one of its boxes. A component or code view counts only its own children, not neighbours drawn to anchor arrows.
- `augmented`, `layout` and `advisories`: the `--augmented` flag, the layout verification, and the plan-lint advisories (including `non-yaml-fence`).
- `layout.diagrams.<diagram>`: `findings` block publishing (without `--allow-layout-findings`); `warnings` do not. A warning names the arrow and a `value` in pixels: `readability-long-detour` when its route is more than 1,500 px longer than the straight orthogonal distance between its ends, and `readability-label-reach` when its label sits more than 800 px from both boxes it joins. `crossings`, `bends`, `detour_excess_max` and `label_reach_max` measure the drawn layout. `verify` reports the same fields.

## Plan and schema

A plan is Markdown with fenced YAML mappings: a ```` ``` ```` or `~~~` fence whose info string starts with `yaml` or `yml` in any case. Other fences are ignored. When one holds plan sections, `plan-lint`, `plan-review` and the `plan-render` fidelity report give a `non-yaml-fence` advisory, and a plan with no YAML fence names that fence in its error. A complete small example (people, external systems, containers with components and code, flows with evidence, deployment nodes and placements) is in [plan-example.md](../samples/plan-example.md). YAML errors report the line number in the plan file. Lists concatenate across fences; scalar/mapping sections cannot repeat. Anchors, aliases, tags, duplicate keys, and plans over 2 MB are rejected. Names slugify to globally unique IDs. Flows name their original endpoints; misspellings block compilation.

Required: system (name, description, classification, scope), containers (possibly empty for context-only evidence), flows. Optional: people, external_systems, deployment, layout, evidence, assumptions, gaps. Nest components under containers and code under components. Code needs nonempty `members`; kind is class/interface/module/function; its description may be omitted. Other elements need descriptions. Element/flow evidence is a reference or list. Optional `tags` (strings) on elements feed rule selectors. Optional `status: observed|inferred|proposed|unknown` on elements and flows states how certain a claim is: inferred, proposed and unknown claims render with a dotted outline or arrow, a «status» tag and a notation-key line in every format, and `architecture-report.md` counts them. A merged arrow takes the weakest status of its flows. Without `status` (or with `observed`) output is unchanged. `plan-draft` and `import-infra` mark their candidates `inferred`.

Flows use `from`, `to`, `description`, optional technology/evidence/order/status; `order` (an integer from 1) numbers the arrow label (`1. Requests trips`), as in a dynamic diagram. Compilation projects endpoints to visible ancestors, preserves crossing dependencies and accounts for merged/dropped flows. `layout.direction` accepts auto/down/right; `layout.views` overrides existing scope IDs. `--direction` overrides both. Group siblings with `group`.

Deployment nodes have name, type, optional id, and nested `children` (or `nodes`). Placements name `element` and `node`; explicit `element_id`/`node_id` are accepted. An absent AWS cloud root is supplied. Use explicit IDs for repeated region names. `aws_service` on containers/components resolves official names such as Amazon ECS. SDK detection alone records uncertainty, never a placement.

Schemas: [plan](../scripts/architecture_suite/assets/architecture-plan.schema.json), [model](../scripts/architecture_suite/assets/architecture-model.schema.json). Semantic checks additionally enforce hierarchy, complete scopes, endpoint visibility, unique IDs, placement references, cycles, and secrets. Schema 2.0 views are context/container/component/code; overview and deployment are companions; dynamic is separate.

## Failures

`doctor` must report `assets`, `layout_engine` and `png` as ok, and `runtime_deps` as ok or unmanaged (no bootstrap stamp, as in a development checkout). If `runtime_deps` says dependencies changed, re-run bootstrap. `gcp_icons` reports the bundled Google Cloud icons (or the `ARCHITECTURE_SUITE_GCP_ICONS` override folder; each icon there must match this release's bundled `assets/gcp/` file by name and checksum, so the folder is a copy of that one). `png_engine` shows what draws PNGs (`resvg` by default); rerun bootstrap if `png` is not ok. `browser` is informational: a browser is needed only for ELK layout without Node.js (which `layout_engine` checks) or for a browser `--browser` choice, and `browser_engine` and `browser_path` show which one. If `layout_engine` is not ok, install Node.js, or rerun bootstrap without `--no-browser` to get Chromium, or install Google Chrome or Microsoft Edge. Restore reviewed assets on checksum failure; do not change expected digests to accept unknown content. PNG limits: width 6,000, total 24,000,000 pixels. A larger diagram is shrunk to fit, down to half size; beyond that, use narrower scopes, another overview style, or SVG/Draw.io. Blank PNGs are rejected. Fix layout findings through scope, grouping or reading direction and reverify before publication.
