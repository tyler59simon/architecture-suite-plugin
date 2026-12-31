"""Generate the fictional Wrenfield Business Banking example on Google Cloud, AWS and Azure.

    python tools/generate_payments_samples.py   (needs `architecture-suite` next to this Python)

Two systems of one bank: B2B payment disbursements, and customer alerts. Each has a Google Cloud
project (an AWS account, an Azure subscription) of its own, and both run in two regions. One
logical architecture (people, external systems, containers, components, code and flows) is
bound to the services of each cloud, and each binding is rendered as a complete package:

  examples/payments/plans/<cloud>-architecture-plan.md   checked-in, editable input
  examples/payments/<cloud>/01-system-context ... 04-code   C4 levels 1-4
  examples/payments/<cloud>/05-overview            executive and hierarchy overviews
  examples/payments/<cloud>/06-deployment-production, 06-deployment-region-failover
                                                   one deployment view per environment
  examples/payments/<cloud>/large-overviews/  progressive, small-multiples, complete (SVG/Draw.io)
  examples/payments/<cloud>/c4-dynamic.mmd         from an approved payment to the alert
  examples/payments/left-to-right/                 the AWS plan with --direction right
                                                   (levels 1-3, executive overview, deployment)

Levels 1-4 are identical in all packages apart from cloud icons and the service names under
them. A Google Cloud or Azure file that is byte-identical to its AWS counterpart is not kept.
The published 2.1.0 README shows four pictures from examples/payments/aws on main, so those
paths must keep working. Every fact here is fictional.
"""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import shutil
import subprocess
import sys
import sysconfig
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/architecture-suite-runtime/scripts"))
from architecture_suite.plan import render_plan  # noqa: E402
from sample_dedupe import drop_identical  # noqa: E402

OUT = ROOT / "examples/payments"
# Console scripts live in the interpreter's scripts folder (Scripts\ on Windows, bin/ elsewhere),
# which is not always the folder holding the interpreter itself.
CLI = Path(sysconfig.get_path("scripts")) / (
    "architecture-suite.exe" if sys.platform == "win32" else "architecture-suite"
)
BRIEF = "fictional brief"
LISTING = "fictional infrastructure listing"
CLOUDS = ("aws", "gcp", "azure")
CLOUD_NAMES = {"aws": "AWS", "gcp": "Google Cloud", "azure": "Azure"}
SPRING = "Java, Spring Boot"
REACT = "React single-page app"


def code(name, kind, *members):
    return {
        "name": name,
        "description": "Illustrative implementation",
        "kind": kind,
        "members": list(members),
        "evidence": BRIEF,
    }


def component(name, description, technology, *code_items):
    return {
        "name": name,
        "description": description,
        "technology": technology,
        "evidence": BRIEF,
        "code": list(code_items),
    }


WEB = {"aws": "Amazon CloudFront", "gcp": "Cloud CDN", "azure": "Azure Static Web Apps"}
COMPUTE = {"aws": "Amazon ECS", "gcp": "Cloud Run", "azure": "Azure Container Apps"}
QUEUE = {"aws": "Amazon SQS", "gcp": "Pub/Sub", "azure": "Azure Service Bus"}

# name, description, technology, {cloud: service}, components
CONTAINERS = [
    ("Disbursement Portal", "Creates, approves and tracks supplier payments", REACT, WEB, []),
    ("Disbursement API", "Checks, stores and approves disbursements", SPRING, COMPUTE, [
        component("Disbursement Controller", "Accepts and submits disbursements",
                  "Spring MVC controller",
                  code("DisbursementController", "class",
                       "+create(request): Disbursement", "+approve(id, approver): Disbursement",
                       "+status(id): DisbursementStatus")),
        component("Approval Policy", "Requires a second person and enforces user limits",
                  "Spring service",
                  code("ApprovalPolicy", "class",
                       "+check(disbursement, approver): Decision", "+limitFor(user): Money")),
        component("Payee Validator", "Confirms that the payee owns the bank account",
                  "Spring service",
                  code("PayeeValidator", "class", "+validate(payee): ValidationResult")),
        component("Outbox Publisher", "Publishes each saved status change", "Spring scheduler",
                  code("OutboxPublisher", "class", "+publishPending(): int")),
    ]),
    ("Payment Router", "Sends each approved disbursement to its payment rail", SPRING, COMPUTE, [
        component("Release Listener", "Takes approved disbursements from the queue",
                  "Spring message listener",
                  code("ReleaseListener", "class", "+onApproved(event)")),
        component("Rail Selector", "Chooses ACH, instant payment or check", "Spring service",
                  code("RailSelector", "class", "+select(disbursement): RailClient"),
                  code("RailClient", "interface", "+send(disbursement): RailReceipt")),
        component("Instant Payment Client", "Sends payments that settle in seconds",
                  "Spring HTTP client",
                  code("InstantPaymentClient", "class", "+send(disbursement): RailReceipt")),
        component("Check Order Client", "Orders printed checks", "Spring HTTP client",
                  code("CheckOrderClient", "class", "+send(disbursement): RailReceipt")),
    ]),
    ("ACH Batch Job", "Builds ACH files and reads returns", "Java, Spring Batch", COMPUTE, []),
    ("Disbursement Database", "Disbursements, payees, approvals and outbox", "PostgreSQL",
     {"aws": "Amazon Aurora", "gcp": "AlloyDB", "azure": "Azure Database for PostgreSQL"}, []),
    ("Disbursement Events", "Topic of disbursement status changes", "Topic",
     {"aws": "Amazon SNS", "gcp": "Pub/Sub", "azure": "Azure Event Grid"}, []),
    ("Release Queue", "Holds approved disbursements for the router", "Queue", QUEUE, []),
    ("ACH File Store", "ACH files sent and returns received", "Object storage",
     {"aws": "Amazon S3", "gcp": "Cloud Storage", "azure": "Storage Accounts"}, []),
    ("Alert Center", "Sets alert preferences and shows sent alerts", REACT, WEB, []),
    ("Alert API", "Serves alert preferences and history", SPRING, COMPUTE, []),
    ("Alert Intake", "Holds disbursement events and account activity", "Queue", QUEUE, []),
    ("Alert Processor", "Matches events to each customer's alert rules", SPRING, COMPUTE, [
        component("Event Listener", "Takes events from the intake", "Spring message listener",
                  code("EventListener", "class", "+onEvent(event)")),
        component("Duplicate Filter", "Drops events that are already handled", "Spring service",
                  code("DuplicateFilter", "class", "+claim(eventId): boolean",
                       "+complete(eventId)")),
        component("Rule Evaluator", "Applies the customer's rules and preferences",
                  "Spring service",
                  code("RuleEvaluator", "class", "+evaluate(event): List<Alert>"),
                  code("AlertRule", "interface", "+matches(event, activity): boolean")),
    ]),
    ("Alert Store", "Preferences, recent activity and delivery history", "NoSQL store",
     {"aws": "Amazon DynamoDB", "gcp": "Bigtable", "azure": "Azure Cosmos DB"}, []),
    ("Alert Queue", "Holds alerts that are ready to send", "Queue", QUEUE, []),
    ("Notification Sender", "Sends alerts by email, SMS and push", SPRING, COMPUTE, [
        component("Alert Listener", "Takes alerts from the queue", "Spring message listener",
                  code("AlertListener", "class", "+onAlert(alert)")),
        component("Channel Router", "Sends an alert on each chosen channel", "Spring service",
                  code("ChannelRouter", "class", "+send(alert): List<DeliveryResult>")),
        component("Delivery Recorder", "Saves the result of each delivery", "Spring service",
                  code("DeliveryRecorder", "class", "+record(result)")),
    ]),
]

FLOWS = [
    ("Payment Preparer", "Disbursement Portal", "Creates disbursements", "HTTPS"),
    ("Payment Approver", "Disbursement Portal", "Approves disbursements", "HTTPS"),
    ("Payment Operations", "Disbursement Portal", "Works returned payments", "HTTPS"),
    ("Disbursement Portal", "Bank Identity Provider", "Signs in users", "OpenID Connect"),
    ("Disbursement Portal", "Disbursement Controller", "Submits and approves", "HTTPS"),
    ("Disbursement Controller", "Payee Validator", "Checks the payee", "in-process"),
    ("Payee Validator", "Account Validation Service", "Confirms the payee account", "HTTPS"),
    ("Disbursement Controller", "Approval Policy", "Requires a second person", "in-process"),
    ("Approval Policy", "Disbursement Database", "Records approvals", "SQL"),
    ("Disbursement Controller", "Core Banking System", "Debits the business account", "HTTPS"),
    ("Disbursement Controller", "Disbursement Database", "Saves disbursements", "SQL"),
    ("Outbox Publisher", "Disbursement Database", "Reads the outbox", "SQL"),
    ("Outbox Publisher", "Disbursement Events", "Publishes status changes", "events"),
    ("Disbursement Events", "Release Queue", "Delivers approvals", "events"),
    ("Release Queue", "Release Listener", "Delivers approvals", "events"),
    ("Release Listener", "Rail Selector", "Passes the disbursement", "in-process"),
    ("RailSelector", "RailClient", "Returns the client to use", "in-process"),
    ("Rail Selector", "Disbursement Database", "Records rail and status", "SQL"),
    ("Rail Selector", "Instant Payment Client", "Sends urgent payments", "in-process"),
    ("Rail Selector", "Check Order Client", "Orders checks", "in-process"),
    ("Instant Payment Client", "Instant Payment Networks", "Sends instant payments", "ISO 20022"),
    ("Check Order Client", "Check Print Vendor", "Orders printed checks", "HTTPS"),
    ("ACH window closes", "ACH Batch Job", "Starts the ACH batch", "schedule"),
    ("ACH Batch Job", "Disbursement Database", "Updates ACH payments", "SQL"),
    ("ACH Batch Job", "ACH File Store", "Archives files and returns", "object API"),
    ("ACH Batch Job", "ACH Operator", "Exchanges ACH files", "SFTP"),
    ("Disbursement Events", "Alert Intake", "Delivers status changes", "events"),
    ("Core Banking System", "Alert Intake", "Publishes account activity", "events"),
    ("Alert Intake", "Event Listener", "Delivers events", "events"),
    ("Event Listener", "Duplicate Filter", "Drops repeated events", "in-process"),
    ("Duplicate Filter", "Alert Store", "Claims each event", "row API"),
    ("Event Listener", "Rule Evaluator", "Passes new events", "in-process"),
    ("RuleEvaluator", "AlertRule", "Tests each rule", "in-process"),
    ("Rule Evaluator", "Alert Store", "Reads rules, updates activity", "row API"),
    ("Rule Evaluator", "Alert Queue", "Queues alerts", "events"),
    ("Alert Queue", "Alert Listener", "Delivers alerts", "events"),
    ("Alert Listener", "Channel Router", "Passes the alert", "in-process"),
    ("Channel Router", "Email Delivery Service", "Sends email", "HTTPS"),
    ("Channel Router", "SMS Gateway", "Sends text messages", "HTTPS"),
    ("Channel Router", "Mobile Push Service", "Sends push messages", "HTTPS"),
    ("Channel Router", "Delivery Recorder", "Reports each result", "in-process"),
    ("Delivery Recorder", "Alert Store", "Saves delivery history", "row API"),
    ("Banking Customer", "Alert Center", "Sets alert preferences", "HTTPS"),
    ("Alert Center", "Bank Identity Provider", "Signs in customers", "OpenID Connect"),
    ("Alert Center", "Alert API", "Loads and saves preferences", "HTTPS"),
    ("Alert API", "Alert Store", "Reads and writes preferences", "row API"),
]

# The numbered main path, from the person who creates a payment to the alert that leaves the bank.
MAIN_PATH = [
    ("Payment Preparer", "Disbursement Portal"),
    ("Disbursement Portal", "Disbursement Controller"),
    ("Outbox Publisher", "Disbursement Events"),
    ("Disbursement Events", "Alert Intake"),
    ("Alert Intake", "Event Listener"),
    ("Rule Evaluator", "Alert Queue"),
    ("Alert Queue", "Alert Listener"),
    ("Channel Router", "Email Delivery Service"),
]
# What the system does: one card for each in the executive overview.
CAPABILITIES = {
    "Create and approve": ("Disbursement Portal", "Disbursement API", "Disbursement Database"),
    "Send payments": ("Disbursement Events", "Release Queue", "Payment Router", "ACH Batch Job",
                      "ACH File Store"),
    "Decide alerts": ("Alert Intake", "Alert Processor", "Alert Store"),
    "Deliver alerts": ("Alert Queue", "Notification Sender"),
    "Manage alerts": ("Alert Center", "Alert API"),
}

# The two regions of each cloud. The first holds the database writer and the ACH job.
REGIONS = {
    "gcp": ("us-central1", "us-east4"),
    "aws": ("us-east-2", "us-east-1"),
    "azure": ("centralus", "eastus2"),
}
# The two systems, each in its own project, account or subscription.
SYSTEMS = {
    "disbursements": {
        "label": "Payments", "portal": "Disbursement Portal", "api": "Disbursement API",
        "people": ("Payment Preparer", "Payment Approver", "Payment Operations"),
        "services": ("Disbursement API", "Payment Router"),
        "messaging": ("Disbursement Events", "Release Queue"),
    },
    "alerts": {
        "label": "Alerts", "portal": "Alert Center", "api": "Alert API",
        "people": ("Banking Customer",),
        "services": ("Alert API", "Alert Processor", "Notification Sender"),
        "messaging": ("Alert Intake", "Alert Queue"),
    },
}
# The global entry of each system: (name, role, service, technology).
EDGE = {
    "gcp": ("load balancer", "load-balancer", "Cloud Load Balancing", "with Cloud Armor"),
    "aws": ("CloudFront", "cdn", "Amazon CloudFront", "with AWS WAF, regional ALBs"),
    "azure": ("Front Door", "cdn", "Azure Front Door", "with WAF policy"),
}


def link(source, target, description, technology=None):
    item = {"from": source, "to": target, "description": description}
    return item | ({"technology": technology} if technology else {})


def environment(cloud, name, ident, regions):
    """Both systems in `regions`. The first region holds the database writer and the ACH job.

    Each region is one deployment group, so a service talks to the copies in its own region.
    What spans regions is placed once, above them, in every group: the portals, the alert store
    (a Bigtable instance, a DynamoDB global table, a Cosmos DB account) and, on Google Cloud,
    the Pub/Sub topics and the dual-region bucket. The standby database is in no group, so no
    flow reaches it; the link between the regions is its replication.
    """
    first, *others = regions
    nodes, links, placements = [], [], []

    def place(element, node, groups=()):
        placements.append({"element": element, "node": node,
                           **({"groups": list(groups)} if groups else {})})

    for key, system in SYSTEMS.items():
        payments = key == "disbursements"
        owner = f"{ident}-{key}"
        entry_name, role, service, technology = EDGE[cloud]
        entry = f"{system['label']} {entry_name}"
        infrastructure = [{"name": entry, "role": role, "technology": technology,
                           f"{cloud}_service": service}]
        links += [link(person, entry, "Opens the app", "HTTPS") for person in system["people"]]
        links += [link(entry, system["portal"], "Serves the app", "HTTPS"),
                  link(system["portal"], entry, "Calls the API", "HTTPS"),
                  link(entry, system["api"], "Forwards API requests", "HTTPS")]
        shared = [system["portal"]]
        regional = list(system["services"])
        # Pub/Sub topics and subscriptions are global; topics and queues elsewhere are regional.
        # A queue card on Google Cloud stands for a subscription and, where needed, its topic.
        (shared if cloud == "gcp" else regional).extend(system["messaging"])
        if not payments:
            shared.append("Alert Store")
        elif cloud == "gcp":
            shared.append("ACH File Store")
        children = []
        for region in regions:
            here = f"{owner}-{region}"
            label = region
            for element in regional:
                place(element, here, [region])
            if payments and region == first:
                label = f"{region} (database writer)"
                place("Disbursement Database", here, regions)
                place("ACH Batch Job", here, [region])
                if cloud != "gcp":
                    place("ACH File Store", here, [region])
            elif payments:
                label = f"{region} (database standby)"
                place("Disbursement Database", here)
                links.append(link(f"{owner}-{first}", here, "Replicates the database"))
            children.append({"id": here, "name": label, "type": "region"})
        top = {"id": owner, "provider": cloud}
        holder = owner
        if cloud == "azure":
            holder = f"{owner}-rg"
            top |= {"name": f"Wrenfield {key} subscription", "type": "subscription", "children": [
                {"id": holder, "name": f"rg-{key}", "type": "resource-group",
                 "infrastructure": infrastructure, "children": children}]}
        else:
            top |= {"infrastructure": infrastructure, "children": children}
            top |= ({"name": f"wrenfield-{key}", "type": "project"} if cloud == "gcp" else
                    {"name": f"Wrenfield {key} account", "type": "account"})
        for element in shared:
            place(element, holder, regions)
        nodes.append(top)
    return {"name": name, "id": ident, "nodes": nodes, "placements": placements, "links": links}


def deployment(cloud):
    """Production in both regions, and the same estate after the loss of the first region."""
    return {"evidence": LISTING, "environments": [
        environment(cloud, "Production", "production", REGIONS[cloud]),
        environment(cloud, "Region failover", "region-failover", REGIONS[cloud][1:]),
    ]}


def described(name, description, **extra):
    return {"name": name, **extra, "description": description, "evidence": BRIEF}


def payments_plan(cloud):
    field = cloud + "_service"
    containers = []
    for name, description, technology, services, components in CONTAINERS:
        item = {"name": name, "description": description, "technology": technology,
                "evidence": BRIEF, field: services[cloud],
                "group": next(g for g, names in CAPABILITIES.items() if name in names)}
        if components:
            item["components"] = deepcopy(components)
        containers.append(item)
    plan = {
        "schema_version": "architecture-plan/v1",
        "system": {
            "name": "Wrenfield Business Banking",
            "description": "Pays the suppliers of business customers and alerts bank customers to account activity",
            "classification": "Synthetic, non-production example",
            "scope": f"Illustrative disbursement and alert systems of one bank on {CLOUD_NAMES[cloud]}",
        },
        "people": [
            described("Payment Preparer", "Creates supplier payments for a business"),
            described("Payment Approver", "Approves payments that a colleague created"),
            described("Payment Operations", "Bank staff who work returned payments"),
            described("Banking Customer", "Chooses alerts and receives them by email, SMS or push"),
        ],
        "triggers": [described("ACH window closes", "Cutoff time of each ACH window", kind="schedule")],
        "external_systems": [
            described("Core Banking System", "Accounts, balances and account activity", kind="internal"),
            described("Bank Identity Provider", "Sign-in for customers and staff", kind="internal"),
            described("Account Validation Service", "Confirms that a payee owns a bank account", kind="vendor"),
            described("ACH Operator", "Clears ACH files and returns", kind="partner"),
            described("Instant Payment Networks", "RTP and FedNow payments in seconds", kind="partner"),
            described("Check Print Vendor", "Prints and mails checks", kind="vendor"),
            described("Email Delivery Service", "Delivers email to customers", kind="vendor"),
            described("SMS Gateway", "Delivers text messages to customers", kind="vendor"),
            described("Mobile Push Service", "Delivers push messages to the bank's app", kind="vendor"),
        ],
        "containers": containers,
        "flows": [
            {"from": a, "to": b, "description": d, "technology": t, "evidence": BRIEF,
             **({"order": MAIN_PATH.index((a, b)) + 1} if (a, b) in MAIN_PATH else {})}
            for a, b, d, t in FLOWS
        ],
        "assumptions": ["All architecture and deployment facts in this example are fictional."],
        "gaps": [],
        "deployment": deployment(cloud),
    }
    if cloud == "gcp":
        plan["gcp_icon_style"] = "auto"
    return plan


DYNAMIC_SEQUENCE = """%% Illustrative scenario; authored separately from the C4 views.
sequenceDiagram
  actor Preparer as Payment Preparer
  actor Approver as Payment Approver
  participant Portal as Disbursement Portal
  participant API as Disbursement API
  participant Validation as Account Validation Service
  participant Core as Core Banking System
  participant DB as Disbursement Database
  participant Events as Disbursement Events
  participant Router as Payment Router
  participant Rail as Instant Payment Networks
  participant Intake as Alert Intake
  participant Processor as Alert Processor
  participant Sender as Notification Sender
  actor Customer as Banking Customer
  Preparer->>Portal: Create disbursement
  Portal->>API: Submit disbursement
  API->>Validation: Confirm payee account
  Validation-->>API: Account belongs to payee
  API->>DB: Save as awaiting approval
  Approver->>Portal: Approve disbursement
  Portal->>API: Approve (second person, within limit)
  API->>DB: Save approval and debit request
  API->>Core: Debit business account (idempotency key)
  Core-->>API: Debited
  API->>DB: Save debit and outbox event in one transaction
  API->>Events: disbursement.approved
  par Send the payment
    Events->>Router: Through the Release Queue
    Router->>Rail: Instant payment (idempotency key)
    Rail-->>Router: Settled
    Router->>DB: Save status and outbox event
  and Alert the customer
    Events->>Intake: To the alerts project
    Intake->>Processor: Deliver event
    Processor->>Processor: Claim event, match rules and preferences
    Processor->>Sender: Through the Alert Queue
    Processor->>Processor: Mark event as complete
    Sender->>Customer: Email, SMS or push, through a delivery vendor
  end
"""

JOBS = {
    ".": ["--level", "all", "--overview-style", "executive,hierarchy"],
    # These overview styles exceed the 6,000 px PNG width limit at this size: vector formats only.
    "large-overviews": [
        "--level", "overview", "--overview-style", "progressive,small-multiples,complete",
    ],
}


def run(*args, label):
    result = subprocess.run([str(CLI), *map(str, args)], capture_output=True, text=True)
    if result.returncode:
        raise SystemExit(f"{label} failed\n{result.stdout}{result.stderr}")
    return result


README = """# Wrenfield Business Banking: disbursements and alerts (fictional)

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
| L1 system context | [gcp/01-system-context](gcp/01-system-context) | [aws/01-system-context](aws/01-system-context) | [azure/01-system-context](azure/01-system-context) |
| L2 containers | [gcp/02-containers](gcp/02-containers) | [aws/02-containers](aws/02-containers) | [azure/02-containers](azure/02-containers) |
| L3 components | [gcp/03-components](gcp/03-components) | [aws/03-components](aws/03-components) | [azure/03-components](azure/03-components) |
| L4 code | [gcp/04-code](gcp/04-code) | [aws/04-code](aws/04-code) | [azure/04-code](azure/04-code) |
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
"""
SAME = "same as AWS"
LEFT_TO_RIGHT_KEEP = {"01-system-context", "02-containers", "03-components", "05-overview",
                      "06-deployment-production"}


def readme():
    """The README, with a plain "same as AWS" where no Google Cloud or Azure folder remains."""
    lines = []
    for line in README.splitlines():
        cells = line.removesuffix(" |").split(" | ")
        if len(cells) == 4 and cells[1].startswith("[gcp/"):
            for i in (1, 3):
                folder = cells[i].removeprefix("[").split("]")[0]
                if not (OUT / folder).is_dir():
                    cells[i] = SAME
            line = " | ".join(cells) + " |"
        lines.append(line)
    return chr(10).join(lines) + chr(10)


def render_cloud(cloud):
    folder = OUT / cloud
    if folder.exists():
        shutil.rmtree(folder)
    plan_path = OUT / "plans" / f"{cloud}-architecture-plan.md"
    plan_path.write_bytes(render_plan(payments_plan(cloud)).encode("utf-8"))
    run("plan-lint", "--plan", plan_path, "--strict", label=f"{cloud} plan-lint")
    for job, extra in JOBS.items():
        target = folder if job == "." else folder / job
        formats = (
            "mermaid,drawio,svg,plantuml"
            if job == "large-overviews"
            else "mermaid,drawio,png,svg,plantuml"
        )
        run("plan-render", "--plan", plan_path, "--output", target, "--format", formats,
            "--confirm-write", *extra, label=f"{cloud} {job} render")
    (folder / "c4-dynamic.mmd").write_bytes(DYNAMIC_SEQUENCE.encode("utf-8"))


def main():
    (OUT / "plans").mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor() as pool:  # each cloud has its own folder
        list(pool.map(render_cloud, CLOUDS))
    for cloud in CLOUDS:
        folder = OUT / cloud
        if cloud != "aws":
            drop_identical(OUT / "aws", folder)
        print(f"{cloud}: {sum(1 for p in folder.rglob('*') if p.is_file())} files")
    left = OUT / "left-to-right"
    if left.exists():
        shutil.rmtree(left)
    run("plan-render", "--plan", OUT / "plans" / "aws-architecture-plan.md", "--output", left,
        "--format", "mermaid,drawio,png,svg,plantuml", "--confirm-write", "--level", "all",
        "--overview-style", "executive", "--direction", "right", label="left-to-right render")
    for child in left.iterdir():
        if child.is_dir() and child.name not in LEFT_TO_RIGHT_KEEP:
            shutil.rmtree(child)
    drop_identical(OUT / "aws", left)
    print(f"left-to-right: {sum(1 for p in left.rglob('*') if p.is_file())} files")
    (OUT / "README.md").write_bytes(readme().encode("utf-8"))


if __name__ == "__main__":
    main()
