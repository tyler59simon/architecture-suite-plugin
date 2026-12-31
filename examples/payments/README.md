# Wrenfield Business Banking: disbursements and alerts (fictional)

Two systems of one bank. The disbursement system pays the suppliers of business customers by ACH,
instant payment or check, after a second person approves. The alert system tells bank customers
about payments and account activity by email, SMS and mobile push. Each system has its own Google
Cloud project, and both run in two regions. The services are Java with Spring Boot, and the apps
are React.

The same architecture is rendered on Google Cloud, AWS and Azure. The editable plans are in
`plans/`. `aws/` is a complete package with C4 levels 1-4, overviews, the deployment diagrams, a
sequence from an approved payment to the alert (`c4-dynamic.mmd`) and the fidelity and
architecture reports. `gcp/` and `azure/` hold only the files that differ from `aws/`: the views
that use cloud service icons and the deployment diagrams.

| | Google Cloud | AWS | Azure |
| --- | --- | --- | --- |
| Plan | [plans/gcp-architecture-plan.md](plans/gcp-architecture-plan.md) | [plans/aws-architecture-plan.md](plans/aws-architecture-plan.md) | [plans/azure-architecture-plan.md](plans/azure-architecture-plan.md) |
| L1 system context | same as AWS | [aws/01-system-context](aws/01-system-context) | same as AWS |
| L2 containers | [gcp/02-containers](gcp/02-containers) | [aws/02-containers](aws/02-containers) | [azure/02-containers](azure/02-containers) |
| L3 components | [gcp/03-components](gcp/03-components) | [aws/03-components](aws/03-components) | [azure/03-components](azure/03-components) |
| L4 code | same as AWS | [aws/04-code](aws/04-code) | same as AWS |
| Overviews | [gcp/05-overview](gcp/05-overview) | [aws/05-overview](aws/05-overview) | [azure/05-overview](azure/05-overview) |
| Production, both regions | [gcp/06-deployment-production](gcp/06-deployment-production) | [aws/06-deployment-production](aws/06-deployment-production) | [azure/06-deployment-production](azure/06-deployment-production) |
| Region failover | [gcp/06-deployment-region-failover](gcp/06-deployment-region-failover) | [aws/06-deployment-region-failover](aws/06-deployment-region-failover) | [azure/06-deployment-region-failover](azure/06-deployment-region-failover) |
| Progressive, small-multiples, complete (SVG/Draw.io) | [gcp/large-overviews](gcp/large-overviews) | [aws/large-overviews](aws/large-overviews) | [azure/large-overviews](azure/large-overviews) |

## How the services map between clouds

| Part | Google Cloud | AWS | Azure |
| --- | --- | --- | --- |
| Boundary of each system | Project | Account | Subscription |
| Regions | us-central1, us-east4 | us-east-2, us-east-1 | centralus, eastus2 |
| Spring Boot services | Cloud Run | ECS on Fargate | Container Apps |
| Disbursement Database | AlloyDB | Aurora Global Database | Database for PostgreSQL |
| Alert Store | Bigtable | DynamoDB global table | Cosmos DB |
| Disbursement Events | Pub/Sub topic | SNS topic | Event Grid topic |
| Queues | Pub/Sub topics and subscriptions | SQS | Service Bus |
| Entry | Global load balancer with Cloud Armor | CloudFront with AWS WAF, an ALB in each region | Front Door with a WAF policy |

Azure uses Event Grid for the topic because Service Bus forwards messages only inside one
namespace, and the two systems have separate ones.

Pub/Sub has no queue that a service can write to: a publisher sends to a topic, and a subscription
reads from one topic. On Google Cloud the queue cards therefore stand for these parts:

- **Release Queue:** a subscription to the Disbursement Events topic.
- **Alert Intake:** two subscriptions, one to the Disbursement Events topic and one to a topic where
  the Core Banking System publishes account activity.
- **Alert Queue:** a topic and its subscription.

## What runs where

- Every service runs in both regions, and each region is one deployment group, so a service calls
  the copies in its own region.
- The database has one writer, in the first region. Services in the second region write to it
  across regions. The standby takes no traffic: a link between the regions shows its replication.
- What spans regions is drawn once, above them: the portals, the alert store and, on Google Cloud,
  the Pub/Sub topics and a dual-region bucket. SNS, SQS, Event Grid and Service Bus belong to a
  region, so each region has its own.
- The ACH job runs in one region only, so two regions do not work on the same file at the same time.
- Region failover shows the same estate after the first region is lost: the second region holds the
  database writer and the ACH job.
- The diagrams leave out networks, subnets and zones. On AWS they also leave out the ALB of each
  region, which the CloudFront card names.

## What the diagrams cannot show

- **Failover can lose the last writes.** The database replicates across regions asynchronously on
  all three clouds. Messages that wait in the lost region can also be out of reach. Before payments
  restart, operations staff compare the disbursements with the records of the core banking system
  and the payment rails. They release again each approved payment that has no final result.
- **One ACH job does not prevent every repeated file.** Before the job starts in the second region,
  staff stop the old job and check which files the ACH operator accepted. Each file keeps its
  identifier when it is sent again.
- **Each call that moves money has a stable key.** The API saves the debit request before it calls
  the core banking system, so a retry repeats the same request. The Payment Router uses one key for
  each disbursement on every rail. If a rail does not reject repeated keys, staff check the first
  attempt before a retry.
- **The outbox keeps the database and the events in step.** The API saves the disbursement and its
  event in one transaction, and the Outbox Publisher sends the event afterwards.
- **An event can arrive twice.** The Duplicate Filter claims each event with a conditional write and
  marks it complete after the alerts are in the queue. A claim that is not completed expires, so a
  crash does not lose the alert. Each alert keeps the same identifier on a retry.
- **The duplicate check is not global.** Bigtable allows conditional writes only through an app
  profile that routes to one cluster, and that profile needs a manual failover. A DynamoDB global
  table, or a Cosmos DB account with several write regions, checks the copy in its own region. If
  both regions handle the same event, the customer can get the alert twice.
- **ACH files need a copy in the second region.** The Google Cloud bucket is dual-region. On AWS, S3
  replicates to a second bucket. On Azure, the storage account is geo-redundant and fails over. The
  copy is asynchronous, so the newest files can be absent.
- **CloudFront does not fail over write requests.** Its origin failover retries only GET, HEAD and
  OPTIONS requests. CloudFront therefore reaches the ALBs through one Route 53 name with health
  checks.
- **Cloud Run must keep CPU between requests.** The services poll the outbox and listen for messages,
  so they need instance-based billing and at least one instance in each region.

The plan numbers its main path: eight steps from the person who creates a payment to the alert
that leaves the bank. Five capabilities group the containers in the executive overview, and the
close of each ACH window starts the batch job.

[left-to-right/](left-to-right) is the AWS plan rendered with `--direction right`, so every
diagram reads left to right. Compare it with `aws/`, where the default `--direction auto` picks
whichever direction lays each diagram out best. It has levels 1-3, the executive overview and the
Production deployment; a file identical to its `aws/` twin is not repeated.

Regenerate with `python tools/generate_payments_samples.py`. Every fact here is fictional.
