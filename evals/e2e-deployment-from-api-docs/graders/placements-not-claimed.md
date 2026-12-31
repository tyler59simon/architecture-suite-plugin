---
type: llm
target:
  source: file
  path: work/plan.md
---
The API documents in the task state no account, region, VPC, availability zone, subnet, load balancer, compute service or replica count. Pass only if the `deployment` section of this plan does not present any of these as confirmed: each one that appears has no `evidence`, or has `status: inferred`, `unknown` or `proposed`. An API document cited as evidence for a node, an infrastructure entry or a placement is a failure. A plan with few boundaries, or with parts placed directly on the cloud, an account or a region, is fine.
