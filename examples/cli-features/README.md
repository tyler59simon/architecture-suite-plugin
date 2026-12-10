# CLI features (fictional order platform)

Inputs and outputs of the extended `architecture-suite` commands, all for the starter order platform.

| Feature | Command | Input | Output |
| --- | --- | --- | --- |
| Request scenario (sequence diagram) | `scenario-render` | [scenario.json](scenario.json) | [scenario/](scenario) |
| Architecture diff between two versions | `diff` | [model.json](model.json) → [model-after.json](model-after.json) (one technology changed, one dependency removed) | [diff/](diff) |
| Rule check (passes cleanly) | `check` | [model.json](model.json), [rules.json](rules.json) | [checks/](checks), including a `baseline.json` for later runs |
| Infrastructure import (Docker Compose) | `import-infra` | [compose.json](compose.json) | [infrastructure/](infrastructure): `topology.json` and an editable plan |
| Infrastructure import with a drafted deployment (Terraform on AWS) | `import-infra`, then `plan-render` | [aws-terraform-plan.json](infrastructure-inputs/aws-terraform-plan.json) | [infrastructure-aws/](infrastructure-aws): the plan with a `deployment` section and its diagrams, including [the deployment view](infrastructure-aws/diagrams/06-deployment/deployment.png) |
| Infrastructure import with a drafted deployment (Terraform on Azure) | `import-infra`, then `plan-render` | [azure-terraform-plan.json](infrastructure-inputs/azure-terraform-plan.json) | [infrastructure-azure/](infrastructure-azure): subscription, resource group, region, VNet and subnets, with a zonal scale set in each zone ([the deployment view](infrastructure-azure/diagrams/06-deployment/deployment.png)) |
| Offline HTML explorer | `explore` | model, scenario and diff above | [explorer/explorer.html](explorer/explorer.html) (download and open locally) |

[infrastructure-inputs/](infrastructure-inputs) also holds the CloudFormation, Google Cloud Terraform, Azure ARM template, Bicep and Kubernetes inputs the tests import. Regenerate with `python tools/generate_extensions.py`. See the
[extensions reference](../../skills/architecture-suite-runtime/references/extensions.md) for every option.
