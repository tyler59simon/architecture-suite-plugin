---
type: llm
target:
  source: file
  path: out/06-deployment/deployment.mmd
---
This is the Mermaid source of a deployment diagram. The API documents in the task do not show where any part runs. Pass only if the file is a diagram with the Orders API, the Inventory API and the Shipping API, and it says that the places are not confirmed: with a line under the title such as "Draft: no source confirms where these parts run", or with "Not confirmed" on each of these parts. A VPC, availability zone, subnet or load balancer without such a mark is a failure.
