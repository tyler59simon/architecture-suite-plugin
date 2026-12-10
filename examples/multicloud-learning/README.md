# Quillmoor Learning: courses on AWS, insights on Google Cloud (fictional)

An online learning platform that serves courses, videos and subscriptions from AWS, and runs
recommendations and learning analytics on Google Cloud. The deployment diagram shows both clouds
in one environment.

| What | Where |
| --- | --- |
| Editable plan | [plans/architecture-plan.md](plans/architecture-plan.md) |
| L1 system context | [diagrams/01-system-context](diagrams/01-system-context) |
| L2 containers | [diagrams/02-containers](diagrams/02-containers) |
| Executive overview | [diagrams/05-overview](diagrams/05-overview) |
| Deployment (AWS and Google Cloud) | [diagrams/06-deployment](diagrams/06-deployment) |

What the deployment shows:

- The AWS account and the Google Cloud project are top-level nodes of one environment, each with
  its own `provider`, so each sits under its own cloud root and the title names both clouds.
- Each cloud is one deployment group (`aws`, `gcp`), so flows become instance links only inside a
  cloud. The two flows that cross clouds (Course API to the Recommendation Service and to Activity
  Events) are drawn as declared links instead: Course API to the AWS VPN gateway, over IPsec
  tunnels to Cloud VPN, then through an internal Application Load Balancer and its serverless NEG
  to the Recommendation Service on Cloud Run (gRPC needs HTTP/2 end to end), and through a
  Private Service Connect endpoint for Google APIs to Activity Events.
- The diagram does not draw what the private Pub/Sub path also needs: the endpoint's address
  advertised to AWS over the tunnel, and DNS on the AWS side that resolves the Pub/Sub API name
  to that endpoint, so the publisher does not use the public endpoint.

The plan has no components, so levels 3 and 4 are skipped. Regenerate with
`python tools/generate_multicloud_samples.py`. Every fact here is fictional.
