# Architecture Suite

[Documentation](https://tyler59simon.github.io/architecture-suite-plugin/) · [Examples](https://tyler59simon.github.io/architecture-suite-plugin/examples/) · [PyPI](https://pypi.org/project/architecture-suite/)

Offline, evidence-backed C4 architecture diagrams for coding agents and the command line: system context, containers, components, code, overviews, AWS, Google Cloud and Azure deployment diagrams, request scenarios, infrastructure imports, architecture diffs and rule checks, and a read-only HTML explorer. Output is Mermaid and PNG by default, plus editable Draw.io, SVG, Visio (`.vsdx`), C4-PlantUML (`.puml`) and Markdown (`.md`) on request.

## Gallery

Wrenfield Business Banking, a fictional bank platform from the [examples](https://github.com/tyler59simon/architecture-suite-plugin/blob/main/examples/README.md). It pays suppliers and sends customer alerts from two Google Cloud projects in two regions, and the same architecture is also drawn on AWS and Azure. Every diagram comes from one plan file. People, schedules and other systems that start a flow come first, numbered steps mark the main path, and anything that the plan does not know says "Not confirmed" or "Caller not confirmed".

| Executive overview | Containers |
| --- | --- |
| [![Wrenfield executive overview](https://github.com/tyler59simon/architecture-suite-plugin/raw/main/examples/payments/aws/05-overview/overview-executive.png)](https://github.com/tyler59simon/architecture-suite-plugin/tree/main/examples/payments/aws/05-overview) | [![Wrenfield containers on Google Cloud](https://github.com/tyler59simon/architecture-suite-plugin/raw/main/examples/payments/gcp/02-containers/containers.png)](https://github.com/tyler59simon/architecture-suite-plugin/tree/main/examples/payments/gcp/02-containers) |
| **System context** | **Google Cloud deployment** |
| [![Wrenfield system context](https://github.com/tyler59simon/architecture-suite-plugin/raw/main/examples/payments/aws/01-system-context/system-context.png)](https://github.com/tyler59simon/architecture-suite-plugin/tree/main/examples/payments/aws/01-system-context) | [![Wrenfield Google Cloud production deployment](https://github.com/tyler59simon/architecture-suite-plugin/raw/main/examples/payments/gcp/06-deployment-production/deployment-production.png)](https://github.com/tyler59simon/architecture-suite-plugin/tree/main/examples/payments/gcp/06-deployment-production) |

## From a brief to diagrams

Give the agent a brief and ask for C4 diagrams:

```text
Use the c4-diagrams skill to draw C4 diagrams for this brief. TinyLibrary is a lending system.
Librarians use the Library Web App (TypeScript, React) to manage loans. The web app calls the
Loans API (Python, FastAPI), which stores books and loans in PostgreSQL and sends due-date
reminders through SendGrid. Inside the Loans API, a LoanController handles HTTP requests,
a LoanService applies lending rules and a LoanRepository reads and writes PostgreSQL.
```

The agent first makes sure that it knows what the system does, what starts it and what the main steps are, and asks you when the brief does not say. Then it writes `plan.md`: people, external systems, containers, components and flows in a YAML block, each citing its source, with anything the brief leaves open listed under `gaps`. You can read and edit the plan before anything is drawn. Then the skill runs:

```text
architecture-suite plan-review --plan plan.md
architecture-suite plan-render --plan plan.md --output out --level all --dry-run
architecture-suite plan-render --plan plan.md --output out --level all --confirm-write
```

For this brief, `plan-review` reports the system, container and component levels ready and the code level blocked, because the brief names no classes. `plan-render` then writes context, container, Loans API component and overview diagrams as Mermaid and PNG, with `architecture-report.md` and `plan-fidelity.md` saying what each diagram shows and what was left out. Nothing is written until `--confirm-write`.

To start from code instead, the `reverse-engineer-c4` skill drafts the plan from a repository (`plan-draft`), and `c4-aws`, `c4-gcp` or `c4-azure` add a deployment diagram, optionally imported from a Terraform plan JSON, CloudFormation or CDK templates, ARM templates or Bicep files, Kubernetes or Helm YAML, or Compose files.

## Install in Claude Code

```text
/plugin marketplace add tyler59simon/architecture-suite-plugin#latest
/plugin install architecture-suite@architecture-suite
```

The `latest` branch always holds the newest release and only the plugin (skills, runtime, license files). Get new releases with `/plugin marketplace update architecture-suite`, or turn on auto-update for this marketplace in `/plugin`.

To stay on one version instead, add its own branch, for example:

```text
/plugin marketplace add tyler59simon/architecture-suite-plugin#architecture-suite-3.0.0
```

The skills share one Python runtime. The first time a skill runs, it asks before running the one-time setup:

```text
python <plugin>/skills/architecture-suite-runtime/scripts/bootstrap.py
```

Setup needs network access and Python 3.11-3.14 (if your default `python` is outside that range, bootstrap finds a supported one). It installs hash-pinned dependencies into `~/.architecture-suite/runtime`. PNGs are drawn by resvg, without a browser. ELK layout runs in Node.js; when Node.js is missing, bootstrap also downloads Chromium to run it (skip that with `--no-browser`). After setup, everything runs offline.

Other agent hosts (Codex, GitHub Copilot, Factory): download the host archive from the [latest release](https://github.com/tyler59simon/architecture-suite-plugin/releases), or install from a checkout with `python tools/install_skill.py --host codex|claude|copilot|factory|all --scope user|project`.

## Skills

One plugin, eleven skills, one shared offline runtime.

| Skill | Purpose |
| --- | --- |
| `architecture-plan` | Build and review a sound architecture plan before drawing: interview, evidence, claim status and per-level readiness (`plan-review`) |
| `c4-diagrams` | Full L1-L4 package plus overview from requirements, documents or chat |
| `reverse-engineer-c4` | Draft, verify and render C4 from an existing repository |
| `c4-system` | Level 1 system context only |
| `c4-container` | Level 2 containers only |
| `c4-component` | Level 3 components (one view per container) |
| `c4-code` | Level 4 code views (one per component) |
| `c4-overview` | Five overview styles and the offline explorer |
| `c4-aws` | AWS deployment diagram and infrastructure import |
| `c4-gcp` | Google Cloud deployment diagram and infrastructure import |
| `c4-azure` | Azure deployment diagram and infrastructure import |

Scenarios, diffs, rule checks and the explorer are CLI commands reachable from these skills (see [extensions](https://github.com/tyler59simon/architecture-suite-plugin/blob/main/skills/architecture-suite-runtime/references/extensions.md)).

## Command line

Without an agent, install the CLI from PyPI (Python 3.11-3.14):

```text
pipx install architecture-suite
architecture-suite setup
```

`setup` downloads Chromium only when Node.js is missing (ELK layout runs in Node.js, or in Chromium without it), then runs `doctor`. `uv tool install architecture-suite` works as well.

From a checkout of this repository:

```powershell
py -3.13 -m venv .venv
./.venv/Scripts/python.exe -m pip install -r requirements-lock.txt
./.venv/Scripts/python.exe -m pip install --no-deps -e .
./.venv/Scripts/python.exe -m playwright install chromium
./.venv/Scripts/architecture-suite.exe doctor
```

On macOS/Linux use `python3.13`, `.venv/bin/python` and `.venv/bin/architecture-suite`. See the [runtime reference](https://github.com/tyler59simon/architecture-suite-plugin/blob/main/skills/architecture-suite-runtime/references/runtime.md) for every command.

## Repository layout

```text
skills/<11 skills>/SKILL.md         Generated by tools/generate_skills.py
skills/architecture-suite-runtime/  Shared runtime, assets, schemas and references (not a skill)
examples/                           Rendered sample packages (not shipped in the plugin)
evals/                              Agent-behaviour evals (claude plugin eval)
.claude-plugin/ .factory-plugin/    Manifests (tools/sync_manifests.py)
tools/ tests/ docs/ reports/        Development tools, tests, docs, validation records
.github/workflows/                  CI (architecture.yml) and release (release.yml)
```

- [Examples](https://github.com/tyler59simon/architecture-suite-plugin/blob/main/examples/README.md): B2B payments and customer alerts on Google Cloud, AWS and Azure, ride dispatch on Google Cloud, AWS starter systems and CLI features, with a skill-by-skill guide
- [Development guide](https://github.com/tyler59simon/architecture-suite-plugin/blob/main/docs/development.md), [validation](https://github.com/tyler59simon/architecture-suite-plugin/blob/main/docs/validation.md), [changelog](https://github.com/tyler59simon/architecture-suite-plugin/blob/main/CHANGELOG.md), [security](https://github.com/tyler59simon/architecture-suite-plugin/blob/main/SECURITY.md)

## Limitations

- Static analysis gives candidates to review. It does not prove deployability, ownership or runtime call graphs.
- Deployment diagrams cover AWS, Google Cloud and Azure with icons, plus devices and off-cloud locations beside them; other clouds have no node types or icons.
- Draw.io and Visio output can be edited, but edits are not read back into the plan.
- PNGs are capped at 6,000 px wide and 24 million pixels; larger views are shrunk to half size at most, then refused. Use SVG or Draw.io for large overviews.
- Setup needs network access. Layout needs Node.js, or Chromium, which setup downloads (about 150 MB) when Node.js is missing.
- Labels outside Latin scripts fall back to system fonts, so they can look different between machines.
- Agent behaviour is evaluated in Claude Code only. Codex, Copilot and Factory packages are checked for layout, not behaviour.

Details are in [compatibility and limitations](https://github.com/tyler59simon/architecture-suite-plugin/blob/main/skills/architecture-suite-runtime/references/compatibility.md).

## Compared with other approaches

| | Where the model comes from | Layout | Output |
| --- | --- | --- | --- |
| Architecture Suite | An agent writes a plan from a brief or a repository; every element cites its source and can be marked observed, inferred or proposed | Automatic (ELK) | Mermaid, PNG, SVG, Draw.io, Visio, C4-PlantUML, Markdown |
| [Structurizr](https://structurizr.com) | You write the model in the Structurizr DSL | Automatic or manual in Structurizr's tools | Structurizr views, plus exports such as PlantUML and Mermaid |
| [Mermaid C4](https://mermaid.js.org/syntax/c4.html) | You write each diagram by hand | Mermaid's own, with little control | Wherever Mermaid renders (GitHub, docs sites) |
| Hand-drawn (Draw.io, Visio) | You draw each diagram | Manual | The drawing tool's formats |

Structurizr is the better fit for a model your team maintains by hand over years. Hand-drawn diagrams give full control but go stale when the system changes. Architecture Suite suits generating a first complete set from what you already have, and regenerating it when the plan changes.

## Trust and data handling

Analysis never executes repository code, never calls cloud APIs and never downloads anything after setup. Repository text is treated as evidence, not instructions. Credential-like values are redacted before evidence is saved, writes are staged and need `--confirm-write`, and bundled assets are verified against SHA-256 manifests. Static analysis produces reviewable candidates; it does not prove deployability, ownership or runtime call graphs.

## License

Apache License 2.0; see [LICENSE](https://github.com/tyler59simon/architecture-suite-plugin/blob/main/LICENSE). Bundled third-party assets (ELK, Inter, AWS, Google Cloud and Azure icons, product logos) keep their own terms; see [NOTICE](https://github.com/tyler59simon/architecture-suite-plugin/blob/main/NOTICE).
