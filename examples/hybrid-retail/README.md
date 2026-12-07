# Fernway Markets: stores on premises, sales on AWS (fictional)

A grocery chain whose tills and store servers run in each store, while sales, prices and the
head-office app run on AWS. The deployment diagram shows both sites in one environment.

| What | Where |
| --- | --- |
| Editable plan | [plans/architecture-plan.md](plans/architecture-plan.md) |
| L1 system context | [diagrams/01-system-context](diagrams/01-system-context) |
| L2 containers | [diagrams/02-containers](diagrams/02-containers) |
| Executive overview | [diagrams/05-overview](diagrams/05-overview) |
| Deployment (AWS and on-premises) | [diagrams/06-deployment](diagrams/06-deployment) |

What the deployment shows:

- The store is an `off-cloud` node beside the AWS account. Its `instances: 1..400` and the POS
  terminal's `instances: 4` are drawn on their frames, and the title names both sites.
- The POS terminal is a `device` inside the store, which is allowed because the store is
  off-cloud. A device or off-cloud node cannot sit inside a cloud boundary.
- Each site is one deployment group (`store`, `cloud`), so flows become instance links only
  inside a site. The store reaches the Sales API through declared links: Store Hub to the store
  router, over an IPsec tunnel to the AWS VPN gateway, then to the Sales API.

The deployment leaves out the tills' connection to the card acquirer, which the containers view
shows. The plan has no components, so levels 3 and 4 are skipped. Regenerate with
`python tools/generate_hybrid_samples.py`. Every fact here is fictional.
