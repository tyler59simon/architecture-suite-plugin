# Architecture Suite

Offline, evidence-backed C4 architecture diagrams for coding agents and the command line. Describe a system, or point the suite at a repository, and get system context, container, component, code, overview and cloud deployment diagrams, each claim traced to where it came from. Output is Mermaid and PNG by default, plus editable Draw.io, SVG, Visio, C4-PlantUML and Markdown on request.

[Install](install.md){ .md-button .md-button--primary }
[See the examples](examples/index.md){ .md-button }

## One plan, every diagram

Wrenfield Business Banking is a fictional bank platform that pays suppliers and sends customer alerts, in two Google Cloud projects and two regions. Every diagram below comes from one plan file, [gcp-architecture-plan.md](../examples/payments/plans/gcp-architecture-plan.md). The same architecture is also drawn [on AWS and Azure](../examples/payments/README.md).

| System context | Containers |
| --- | --- |
| ![Wrenfield system context](../examples/payments/aws/01-system-context/system-context.png) | ![Wrenfield containers](../examples/payments/gcp/02-containers/containers.png) |
| **Google Cloud deployment** | **Executive overview** |
| ![Wrenfield Google Cloud production deployment](../examples/payments/gcp/06-deployment-production/deployment-production.png) | ![Wrenfield executive overview](../examples/payments/aws/05-overview/overview-executive.png) |

Open the same system in the [interactive explorer](explorers.md), which shows every view, element and relationship in one offline page.

## How it works

1. **Plan.** An agent skill, or `architecture-suite plan-draft` for a repository, writes `plan.md`: people, systems, containers, components and flows in a YAML block, each citing its source, with open questions listed as gaps. See the [plan format](reference/planning.md).
2. **Review.** `plan-review` reports which C4 levels have enough evidence to draw and which are blocked.
3. **Render.** `plan-render` lays out every view with ELK, checks the drawn layout, and writes the diagrams with a report of what each one shows and what was left out. Nothing is written until you pass `--confirm-write`.

Analysis never executes repository code, never calls cloud APIs and never downloads anything after setup. See [trust and data handling](trust.md).

## Where to go next

- [Install](install.md) as a Claude Code plugin, for Codex, Copilot or Factory, or as a command-line tool from PyPI.
- [Command line reference](cli.md) for every command and option.
- [Skills](skills.md) that agents use to turn a brief or a repository into diagrams.
- [Limitations](limitations.md) and [how it compares](comparison.md) with Structurizr, Mermaid C4 and hand-drawn diagrams.
