# Examples

Rendered output from Architecture Suite for fictional systems. Every diagram here comes in Mermaid
(`.mmd`), editable Draw.io (`.drawio`), PNG and SVG; the runtime writes only Mermaid and PNG unless
`--format` asks for more. Every package has the same layout:

```text
01-system-context/   C4 level 1
02-containers/       C4 level 2
03-components/       C4 level 3 (one diagram per container)
04-code/             C4 level 4 (one diagram per component)
05-overview/         overview styles
06-deployment*/      deployment, one folder per environment (06-deployment-production/)
architecture-report.md, plan-fidelity.md
```

Each file is stored once. Where a variant (the Google Cloud and Azure payments packages, the legacy-icon
ride-dispatch views, the second and third starter systems) would repeat a byte-identical file, it
keeps only the files that differ; the README of that example says where the rest is.

Numbered arrows are the main path of a system. A plan sets them with `order`, and `group` names the
capabilities in the executive overview.

None of this ships in the plugin. All systems and facts are invented.

## Systems

| Example | Cloud | What it shows |
| --- | --- | --- |
| [payments](payments/README.md) | Google Cloud, AWS **and** Azure | Wrenfield Business Banking, the most complete example: B2B payment disbursements and customer alerts, each in a project of its own, in two regions. One architecture rendered on three clouds with every level, overview and deployment, a region failover view, a payment-to-alert sequence and a [left-to-right](payments/left-to-right) render (`--direction right`) |
| [hybrid-retail](hybrid-retail/README.md) | AWS **and** on-premises | Fernway Markets grocery stores: one deployment environment with an AWS account and an on-premises store site joined by a VPN, with instance counts on the store (`1..400`) and its POS terminals (`4`) |
| [multicloud-learning](multicloud-learning/README.md) | AWS **and** Google Cloud | Quillmoor Learning: one deployment environment with an AWS account and a Google Cloud project, each its own deployment group, joined by declared links over a site-to-site VPN |
| [ride-dispatch](ride-dispatch/README.md) | Google Cloud | RidePulse ride dispatch: full set, modern vs legacy GCP icons, and reverse-engineering diagrams from a small source repository |
| [starter-systems](starter-systems/index.md) | AWS | Three small systems (order platform, research portal, telemetry platform), the output of `architecture-suite examples` with all five overview styles; shared component and code views appear once |
| [cli-features](cli-features/README.md) | - | Request scenarios, architecture diffs, rule checks, infrastructure import and the offline HTML explorer |

## Find an example for a skill

| Skill | Look at |
| --- | --- |
| `architecture-plan` | [payments/plans](payments/plans), [ride-dispatch/plans](ride-dispatch/plans) (complete plans; `plan-review` reports every level ready) |
| `c4-diagrams` | [payments/aws](payments/aws), [ride-dispatch/diagrams](ride-dispatch/diagrams), [payments/left-to-right](payments/left-to-right) (`--direction right`) |
| `c4-system` | [payments/aws/01-system-context](payments/aws/01-system-context) |
| `c4-container` | [payments/aws/02-containers](payments/aws/02-containers) |
| `c4-component` | [payments/aws/03-components](payments/aws/03-components) |
| `c4-code` | [payments/aws/04-code](payments/aws/04-code) |
| `c4-overview` | [payments/aws/05-overview](payments/aws/05-overview), [payments/aws/large-overviews](payments/aws/large-overviews), [cli-features/explorer](cli-features/explorer/explorer.html) |
| `c4-aws` | [payments/aws/06-deployment-production](payments/aws/06-deployment-production), [hybrid-retail/diagrams/06-deployment](hybrid-retail/diagrams/06-deployment) (AWS and on-premises), [starter-systems](starter-systems/index.md), [cli-features/infrastructure](cli-features/infrastructure) |
| `c4-gcp` | [payments/gcp/06-deployment-production](payments/gcp/06-deployment-production), [ride-dispatch/diagrams/06-deployment](ride-dispatch/diagrams/06-deployment), [ride-dispatch/icon-styles](ride-dispatch/icon-styles), [multicloud-learning/diagrams/06-deployment](multicloud-learning/diagrams/06-deployment) (AWS and Google Cloud) |
| `c4-azure` | [payments/azure/06-deployment-production](payments/azure/06-deployment-production), [payments/azure/06-deployment-region-failover](payments/azure/06-deployment-region-failover), [cli-features/infrastructure-azure](cli-features/infrastructure-azure) |
| `reverse-engineer-c4` | [ride-dispatch/from-source-code](ride-dispatch/from-source-code) |

## Regenerate

```text
python tools/generate_payments_samples.py   # payments/
python tools/generate_hybrid_samples.py     # hybrid-retail/
python tools/generate_multicloud_samples.py # multicloud-learning/
python tools/generate_gcp_samples.py        # ride-dispatch/
python tools/generate_samples.py            # starter-systems/
python tools/generate_extensions.py         # cli-features/
```
