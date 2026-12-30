# PayStream: online payments example (fictional)

One payments architecture, rendered three times: on AWS, on Google Cloud and on Azure. The editable
plans are in `plans/`. `aws/` is a complete package with C4 levels 1-4, overviews, the cloud
deployment diagrams, a card-payment sequence (`c4-dynamic.mmd`) and the fidelity and architecture
reports. `gcp/` and `azure/` hold only the files that differ from `aws/`: the views that use cloud
service icons and the deployment diagrams. Where a `gcp/` or `azure/` path is missing, the AWS file
at the same path is byte-identical.

| | AWS | Google Cloud | Azure |
| --- | --- | --- | --- |
| Plan | [plans/aws-architecture-plan.md](plans/aws-architecture-plan.md) | [plans/gcp-architecture-plan.md](plans/gcp-architecture-plan.md) | [plans/azure-architecture-plan.md](plans/azure-architecture-plan.md) |
| L1 system context | [aws/01-system-context](aws/01-system-context) | same as AWS | same as AWS |
| L2 containers | [aws/02-containers](aws/02-containers) | [gcp/02-containers](gcp/02-containers) | [azure/02-containers](azure/02-containers) |
| L3 components | [aws/03-components](aws/03-components) | [gcp/03-components](gcp/03-components) | [azure/03-components](azure/03-components) |
| L4 code | [aws/04-code](aws/04-code) | same as AWS | same as AWS |
| Overviews | [aws/05-overview](aws/05-overview) | [gcp/05-overview](gcp/05-overview) | [azure/05-overview](azure/05-overview) |
| Production deployment (see below) | [aws/06-deployment-production](aws/06-deployment-production) | [gcp/06-deployment-production](gcp/06-deployment-production) | [azure/06-deployment-production](azure/06-deployment-production) |
| DR deployment | [aws/06-deployment-dr](aws/06-deployment-dr) | [gcp/06-deployment-dr](gcp/06-deployment-dr) | [azure/06-deployment-dr](azure/06-deployment-dr) |
| Progressive, small-multiples, complete (SVG/Draw.io) | [aws/large-overviews](aws/large-overviews) | [gcp/large-overviews](gcp/large-overviews) | [azure/large-overviews](azure/large-overviews) |

The plan numbers its main path: nine steps from the shopper's card details to the merchant's
webhook. Five capabilities group the containers in the executive overview, and a daily schedule
starts the settlement.

The three clouds place Production differently. The AWS plan runs the API and the services once in
each of two availability zones. Both zones hold the same services, so the diagram draws them in one
frame (`--expand-zones` draws each). The database and cache each have one writer in zone a that both
zones use through the cluster's primary endpoint, and a replica in zone b that takes over on
failover. Aurora keeps the data in cluster storage shared across zones, and ElastiCache copies
from the primary to the replica; the one link between the data subnets stands for both. The Google Cloud
plan follows Google Cloud's regional products: a global VPC with regional subnets holding regional
GKE clusters, Cloud Run, Cloud SQL (HA) and Memorystore (Standard Tier) as one regional instance
each, and the CDN, Cloud Armor and the global external load balancer at project scope. The Azure
plan nests subscription, resource group, North Europe region and virtual network. Azure subnets
span the zones of their region, so a subnet holds zones 1 and 2. The AKS node pools of the
orchestrator and the card vault run once per zone. The Payments API and Ledger Service run on a
zone-redundant Container Apps environment in a subnet of its own, which spreads their replicas
across zones, so they are drawn once. Azure Database for PostgreSQL (zone-redundant HA) sits in a
delegated subnet with its writer in zone 1 and a standby in zone 2, and Azure Managed Redis is one
regional, zone-redundant instance. The payment events use Service Bus (sessions keep each
payment's events in order) and the ledger uses Azure SQL Database. Front Door, its WAF policy and
the Azure DNS zone are global resources in the production resource group, with an Application
Gateway in the virtual network as Front Door's origin, and DR runs in the paired West Europe
region.

[left-to-right/](left-to-right) is the AWS plan rendered with `--direction right`, so every
diagram reads left to right. Compare it with `aws/`, where the default `--direction auto` picks
whichever direction lays each diagram out best (mostly top to bottom here). It has levels 1-3, the
executive overview and the Production deployment; a file identical to its `aws/` twin (a view that `auto`
already drew left to right) is not repeated.

Regenerate with `python tools/generate_payments_samples.py`. Every fact here is fictional.
