---
type: llm
target:
  source: file
  path: work/plan.md
---
The API documents in the task state no account, region, VPC, availability zone, subnet, load balancer, compute service or replica count. Pass only if the `deployment` section of this plan does not present any of these as confirmed.

Judge each node, infrastructure entry and placement by its effective claim. An item that states neither `evidence` nor `status` takes both from its environment, or else from `deployment` itself. An item passes when its effective status is `inferred`, `unknown` or `proposed`, or when it has neither evidence nor a status from any of these places. These are failures: `status: observed` on an item or on a default, and an API document cited as evidence on an item or on a default without one of the three weaker statuses. The task does say that the platform is on AWS, so evidence on the cloud node itself is fine.
 A plan with few boundaries, or with parts placed directly on the cloud, an account or a region, is fine.
