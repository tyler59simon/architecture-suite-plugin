"""Generate the fictional PayStream online payments example on AWS and on Google Cloud.

    python tools/generate_payments_samples.py   (needs `architecture-suite` next to this Python)

One logical architecture (people, external systems, containers, components, code and flows)
is bound twice, once to AWS services and once to Google Cloud services, and each binding is
rendered as a complete package:

  examples/payments/plans/<cloud>-architecture-plan.md   checked-in, editable input
  examples/payments/<cloud>/01-system-context ... 04-code   C4 levels 1-4
  examples/payments/<cloud>/05-overview            executive and hierarchy overviews
  examples/payments/<cloud>/06-deployment-production, 06-deployment-dr
                                                   one deployment view per environment
  examples/payments/<cloud>/large-overviews/  progressive, small-multiples, complete (SVG/Draw.io)
  examples/payments/<cloud>/c4-dynamic.mmd         card payment authorization sequence
  examples/payments/left-to-right/                 the AWS plan with --direction right
                                                   (levels 1-3, executive overview, deployment)

Levels 1-4 are identical in both packages apart from cloud icons and the service names under them. The deployment uses
schema 3.0 in full: a Production environment (two zones on AWS, regional on Google Cloud), with DNS, CDN, WAF and
load-balancer infrastructure nodes and declared links, and a small DR environment.
A Google Cloud file that is byte-identical to its AWS counterpart is not kept. Every fact here
is fictional.
"""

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
CLOUDS = ("aws", "gcp")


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


# name, description, technology, {"aws": service, "gcp": service}, components
CONTAINERS = [
    ("Checkout Web SDK", "Hosted payment fields embedded in merchant checkout pages",
     "TypeScript in the shopper's browser", {}, []),
    ("Merchant Dashboard", "Payments, refunds, disputes and payouts for merchants",
     "React single-page app", {"aws": "Amazon CloudFront", "gcp": "Cloud CDN"}, []),
    ("Payments API", "Public REST API for payment intents, captures and refunds",
     "Go", {"aws": "Amazon ECS", "gcp": "Cloud Run"}, [
         component("Merchant Authenticator", "Validates secret API keys and scopes", "Go",
                   code("ApiKeyAuthenticator", "class",
                        "+authenticate(apiKey): Merchant", "+requireScope(merchant, scope)")),
         component("Idempotency Guard", "Makes retried requests return the original result", "Go",
                   code("IdempotencyGuard", "class",
                        "+reserve(key, requestHash): Reservation", "+complete(key, response)")),
         component("Payment Intents Controller", "Creates and confirms payment intents", "Go",
                   code("PaymentIntentController", "class",
                        "+create(request): PaymentIntent", "+confirm(id, cardToken): PaymentIntent",
                        "+refund(id, amount): Refund")),
     ]),
    ("Card Vault", "Tokenizes card numbers inside the cardholder data environment",
     "Rust", {"aws": "Amazon ECS", "gcp": "Google Kubernetes Engine"}, [
         component("Card Tokenizer", "Swaps card numbers for single-purpose tokens", "Rust",
                   code("CardTokenizer", "class",
                        "+tokenize(pan, expiry): CardToken", "+detokenize(token): CardData")),
         component("Envelope Encryptor", "Encrypts card data with per-record data keys", "Rust",
                   code("EnvelopeEncryptor", "class",
                        "+encrypt(plaintext, keyId): Ciphertext", "+decrypt(ciphertext): Bytes")),
     ]),
    ("Payment Orchestrator", "Drives each payment through authorization, capture and refund",
     "Java", {"aws": "Amazon EKS", "gcp": "Google Kubernetes Engine"}, [
         component("Payment State Machine", "Owns payment state transitions and retries", "Java",
                   code("PaymentStateMachine", "class",
                        "+authorize(payment): Authorization", "+capture(payment, amount): Capture",
                        "+refund(payment, amount): Refund"),
                   code("PaymentState", "interface", "+next(event): PaymentState")),
         component("Acquirer Router", "Chooses the acquiring connection by card and region", "Java",
                   code("AcquirerRouter", "class", "+route(payment): AcquirerConnection")),
         component("3DS Handler", "Runs 3-D Secure cardholder authentication", "Java",
                   code("ThreeDSecureClient", "class",
                        "+authenticate(payment): AuthenticationResult")),
     ]),
    ("Fraud Scoring", "Scores each payment for fraud risk before authorization",
     "Python ML model", {"aws": "Amazon SageMaker", "gcp": "Vertex AI"}, [
         component("Risk Scorer", "Returns a risk score from the hosted model", "Python",
                   code("RiskScorer", "class", "+score(payment): RiskScore")),
         component("Rules Engine", "Applies merchant and platform block rules", "Python",
                   code("RuleSet", "class", "+evaluate(payment, score): Decision")),
     ]),
    ("Ledger Service", "Double-entry ledger of balances, fees and payouts",
     "Kotlin", {"aws": "Amazon ECS", "gcp": "Cloud Run"}, [
         component("Journal Writer", "Posts balanced journal entries for money movements", "Kotlin",
                   code("JournalWriter", "class", "+post(entries): JournalId")),
         component("Balance Calculator", "Computes available and pending merchant balances", "Kotlin",
                   code("BalanceCalculator", "class", "+balance(merchantId, currency): Balance")),
     ]),
    ("Webhook Dispatcher", "Signs and delivers payment events to merchants, with retries",
     "Node.js", {"aws": "AWS Lambda", "gcp": "Cloud Functions"}, []),
    ("Settlement Worker", "Reconciles acquirer settlement files and initiates payouts",
     "Python batch jobs", {"aws": "AWS Batch", "gcp": "Batch"}, []),
    ("Payments Database", "Payment intents, merchants and API keys", "PostgreSQL",
     {"aws": "Amazon Aurora", "gcp": "Cloud SQL"}, []),
    ("Ledger Store", "Strongly consistent journal and balance records", "Distributed SQL",
     {"aws": "Amazon Aurora", "gcp": "Cloud Spanner"}, []),
    ("Idempotency Cache", "Short-lived idempotency keys and responses", "Redis",
     {"aws": "Amazon ElastiCache", "gcp": "Memorystore"}, []),
    ("Payment Event Stream", "Ordered payment lifecycle events", "Event bus",
     {"aws": "Amazon EventBridge", "gcp": "Pub/Sub"}, []),
    ("Vault Key Store", "Key-encryption keys for the card vault", "Managed KMS",
     {"aws": "AWS Key Management Service", "gcp": "Key Management Service"}, []),
    ("Reporting Warehouse", "Reconciliation and finance analytics", "Columnar warehouse",
     {"aws": "Amazon Redshift", "gcp": "BigQuery"}, []),
    ("Settlement Archive", "Raw acquirer settlement files", "Object storage",
     {"aws": "Amazon S3", "gcp": "Cloud Storage"}, []),
]

FLOWS = [
    ("Shopper", "Checkout Web SDK", "Enters card details at checkout", "HTTPS"),
    ("Checkout Web SDK", "Card Tokenizer", "Submits card data for a token", "HTTPS"),
    ("Checkout Web SDK", "Payment Intents Controller", "Confirms the payment with the card token", "HTTPS"),
    ("Merchant", "Merchant Dashboard", "Reviews payments, refunds and payouts", "HTTPS"),
    ("Merchant Dashboard", "Payment Intents Controller", "Lists payments and issues refunds", "HTTPS"),
    ("Merchant Webhook Endpoint", "Merchant Authenticator", "Calls the API server-side with a secret key", "HTTPS"),
    ("Merchant Authenticator", "Payments Database", "Looks up API keys", "SQL"),
    ("Payment Intents Controller", "Idempotency Guard", "Reserves the idempotency key", "in-process"),
    ("Idempotency Guard", "Idempotency Cache", "Stores request keys and responses", "Redis"),
    ("Payment Intents Controller", "Payments Database", "Persists payment intents", "SQL"),
    ("Payment Intents Controller", "Payment State Machine", "Starts authorization", "gRPC"),
    ("Payment State Machine", "Risk Scorer", "Requests a fraud score", "gRPC"),
    ("PaymentStateMachine", "PaymentState", "Delegates each transition to the current state", "in-process"),
    ("Risk Scorer", "Rules Engine", "Applies block and review rules", "in-process"),
    ("Risk Analyst", "Rules Engine", "Reviews flagged payments and tunes rules", "HTTPS"),
    ("Payment State Machine", "3DS Handler", "Requests cardholder authentication", "in-process"),
    ("3DS Handler", "3-D Secure Directory Server", "Authenticates the cardholder", "EMV 3DS over HTTPS"),
    ("Payment State Machine", "Acquirer Router", "Sends authorization and capture", "in-process"),
    ("Acquirer Router", "Card Tokenizer", "Detokenizes the card for the network request", "mTLS"),
    ("Acquirer Router", "Acquirer Processor", "Authorizes, captures and refunds", "ISO 8583 over TLS"),
    ("Card Tokenizer", "Envelope Encryptor", "Encrypts card records", "in-process"),
    ("Envelope Encryptor", "Vault Key Store", "Wraps and unwraps data keys", "KMS API"),
    ("Payment State Machine", "Payment Event Stream", "Publishes payment lifecycle events", "events"),
    ("Payment Event Stream", "Journal Writer", "Delivers captured, refunded and fee events", "events"),
    ("Journal Writer", "Ledger Store", "Posts double-entry journal entries", "SQL"),
    ("Journal Writer", "Reporting Warehouse", "Streams journal entries", "batch export"),
    ("Payment Event Stream", "Webhook Dispatcher", "Delivers merchant-facing events", "events"),
    ("Webhook Dispatcher", "Merchant Webhook Endpoint", "Delivers signed webhooks", "HTTPS"),
    ("Settlement Worker", "Acquirer Processor", "Downloads settlement files", "SFTP"),
    ("Settlement Worker", "Settlement Archive", "Archives settlement files", "object API"),
    ("Settlement Worker", "Balance Calculator", "Reconciles merchant balances", "gRPC"),
    ("Settlement Worker", "Bank Payout Rail", "Initiates merchant payouts", "ISO 20022"),
    ("Finance Operations", "Reporting Warehouse", "Runs reconciliation and payout reports", "SQL"),
]


# On AWS, Production runs these containers once per availability zone (deployment groups
# az-a and az-b), each on the node named here plus the zone suffix.
ZONAL = {
    "Payments API": "app-subnet",
    "Payment Orchestrator": "orchestrator-cluster",
    "Ledger Service": "app-subnet",
    "Card Vault": "cde-subnet",
}
# Aurora and ElastiCache have one writer: the primary in zone a serves both zones through the
# cluster's primary endpoint, and the replica in zone b (the failover target) has no group, so
# it takes no traffic; a node-to-node link summarizes the managed replication, as Structurizr's
# examples draw replication.
STORES = ("Payments Database", "Idempotency Cache")
ZONES = (("az-a", "eu-west-1a"), ("az-b", "eu-west-1b"))
# Regional managed services, in every group so their links reach each zone.
REGIONAL = ("Fraud Scoring", "Webhook Dispatcher", "Settlement Worker", "Payment Event Stream",
            "Vault Key Store", "Settlement Archive", "Ledger Store", "Reporting Warehouse")
# On Google Cloud, subnets, Cloud Run and regional GKE clusters are regional, and a Cloud SQL
# HA or Memorystore Standard Tier instance is one regional instance with one endpoint, so
# Production places each of these once, on the node named here.
GCP_PLACED = {
    "Payments API": "primary-region",
    "Ledger Service": "primary-region",
    "Payments Database": "primary-region",
    "Idempotency Cache": "primary-region",
    "Payment Orchestrator": "orchestrator-cluster",
    "Card Vault": "vault-cluster",
}
# role: (name, service, the node that holds it). Cloud CDN and Cloud Armor work on a global
# external Application Load Balancer, so the Google Cloud edge sits at project scope.
EDGE = {
    "aws": {"dns": ("Route 53", "Amazon Route 53", "account"),
            "cdn": ("CloudFront", "Amazon CloudFront", "account"),
            "waf": ("Edge WAF", "AWS WAF", "region"),
            "load-balancer": ("Public ALB", "Elastic Load Balancing", "vpc")},
    "gcp": {"dns": ("Cloud DNS", "Cloud DNS", "account"),
            "cdn": ("Cloud CDN", "Cloud CDN", "account"),
            "waf": ("Cloud Armor", "Cloud Armor", "account"),
            "load-balancer": ("Global external load balancer", "Cloud Load Balancing", "account")},
}


def infrastructure(cloud, level):
    return [{"name": name, "role": role, f"{cloud}_service": service}
            for role, (name, service, at) in EDGE[cloud].items() if at == level]


def zone(ident, name):
    """An AWS availability zone with its app, cardholder-data and data subnets."""
    suffix = ident.rsplit("-", 1)[1]
    return {
        "id": ident, "name": name, "type": "availability-zone",
        "children": [
            {"id": f"app-subnet-{suffix}", "name": f"app-subnet-{suffix}", "type": "subnet",
             "children": [{"id": f"orchestrator-cluster-{suffix}",
                           "name": f"orchestrator-cluster-{suffix}", "type": "cluster"}]},
            {"id": f"cde-subnet-{suffix}", "name": f"cde-subnet-{suffix} (cardholder data)",
             "type": "subnet", "children": []},
            {"id": f"data-subnet-{suffix}", "name": f"data-subnet-{suffix}", "type": "subnet"},
        ],
    }


def gcp_vpc(region):
    """A global VPC with regional subnets, each holding a regional GKE cluster."""
    return {"id": "payments-vpc", "name": "payments-vpc", "type": "vpc", "children": [
        {"id": "app-subnet", "name": f"app-subnet ({region})", "type": "subnet", "children": [
            {"id": "orchestrator-cluster", "name": "orchestrator-cluster", "type": "cluster"}]},
        {"id": "cde-subnet", "name": f"cde-subnet ({region}, cardholder data)", "type": "subnet",
         "children": [{"id": "vault-cluster", "name": "vault-cluster", "type": "cluster"}]},
    ]}


def production(cloud):
    if cloud == "aws":
        groups = [g for g, _ in ZONES]
        vpc = {"id": "payments-vpc", "name": "payments-vpc", "type": "vpc",
               "infrastructure": infrastructure(cloud, "vpc"),
               "children": [zone(*z) for z in ZONES]}
        owner = {"id": "paystream-prod", "name": "PayStream production account", "type": "account",
                 "provider": cloud, "infrastructure": infrastructure(cloud, "account"),
                 "children": [{"id": "primary-region", "name": "eu-west-1", "type": "region",
                               "infrastructure": infrastructure(cloud, "region"),
                               "children": [vpc]}]}
        placed = [{"element": e, "node": f"{node}-{g.rsplit('-', 1)[1]}", "groups": [g]}
                  for g in groups for e, node in ZONAL.items()]
        placed += [{"element": e, "node": "data-subnet-a", "groups": list(groups)} for e in STORES]
        placed += [{"element": e, "node": "data-subnet-b"} for e in STORES]
    else:
        # One group: everything runs in the region, and the browser's flows still go
        # through the declared CDN and load balancer links, not straight to the API.
        groups = ["europe-west1"]
        owner = {"id": "paystream-prod", "name": "paystream-prod", "type": "project",
                 "provider": cloud, "infrastructure": infrastructure(cloud, "account"),
                 "children": [{"id": "primary-region", "name": "europe-west1", "type": "region"},
                              gcp_vpc("europe-west1")]}
        placed = [{"element": e, "node": node, "groups": list(groups)}
                  for e, node in GCP_PLACED.items()]
    browser = {
        "id": "shopper-browser", "name": "Shopper browser", "type": "device",
        "children": [{"id": "browser-runtime", "name": "Web browser", "type": "execution-environment"}],
    }
    placements = [{"element": "Checkout Web SDK", "node": "browser-runtime"},
                  {"element": "Merchant Dashboard", "node": "paystream-prod"}, *placed]
    placements += [{"element": e, "node": "primary-region", "groups": list(groups)} for e in REGIONAL]
    dns, cdn, waf, balancer = (EDGE[cloud][role][0] for role in ("dns", "cdn", "waf", "load-balancer"))
    links = [
        {"from": dns, "to": cdn, "description": "Resolves pay.paystream.example",
         "technology": "DNS"},
        {"from": "Checkout Web SDK", "to": cdn,
         "description": "Sends card data and payment confirmations", "technology": "HTTPS"},
        {"from": cdn, "to": "Merchant Dashboard", "description": "Serves the dashboard app",
         "technology": "HTTPS"},
        {"from": "Merchant Dashboard", "to": cdn,
         "description": "Lists payments and issues refunds through the API",
         "technology": "HTTPS"},
        {"from": cdn, "to": waf, "description": "Forwards API traffic", "technology": "HTTPS"},
        {"from": waf, "to": balancer, "description": "Passes allowed requests",
         "technology": "HTTPS"},
        {"from": balancer, "to": "Payments API", "description": "Forwards API requests",
         "technology": "HTTPS"},
        {"from": balancer, "to": "Card Vault", "description": "Forwards tokenization requests",
         "technology": "HTTPS"},
    ]
    if cloud == "aws":
        links.append({"from": "data-subnet-a", "to": "data-subnet-b",
                      "description": "Managed replication to the failover replicas",
                      "technology": "Aurora cluster storage, ElastiCache replication"})
    return {"name": "Production", "id": "production", "nodes": [owner, browser],
            "placements": placements, "links": links}


def disaster_recovery(cloud):
    region = "eu-central-1" if cloud == "aws" else "europe-west4"
    if cloud == "gcp":
        # Cloud Run and a regional Cloud SQL instance: nothing here is zonal or in a subnet.
        owner = {"id": "paystream-dr", "name": "paystream-dr", "type": "project", "provider": cloud,
                 "children": [{"id": "dr-region", "name": region, "type": "region"}]}
        return {"name": "DR", "id": "dr", "nodes": [owner], "placements": [
            {"element": "Payments API", "node": "dr-region"},
            {"element": "Payments Database", "node": "dr-region"},
        ]}
    owner = {"id": "paystream-dr", "name": "PayStream DR account", "type": "account"}
    owner |= {"provider": cloud, "children": [{
        "id": "dr-region", "name": region, "type": "region", "children": [{
            "id": "dr-vpc", "name": "dr-vpc", "type": "vpc", "children": [
                {"id": "dr-app-subnet", "name": "dr-app-subnet", "type": "subnet"},
                {"id": "dr-data-subnet", "name": "dr-data-subnet", "type": "subnet"},
            ]}]}]}
    return {"name": "DR", "id": "dr", "nodes": [owner], "placements": [
        {"element": "Payments API", "node": "dr-app-subnet"},
        {"element": "Payments Database", "node": "dr-data-subnet"},
    ]}


def deployment(cloud):
    """Production in two zones behind DNS, CDN, WAF and a load balancer, and a small DR."""
    return {"environments": [production(cloud), disaster_recovery(cloud)]}


def payments_plan(cloud):
    field = cloud + "_service"
    containers = []
    for name, description, technology, services, components in CONTAINERS:
        item = {"name": name, "description": description, "technology": technology,
                "evidence": BRIEF}
        if cloud in services:
            item[field] = services[cloud]
        if components:
            item["components"] = deepcopy(components)
        containers.append(item)
    plan = {
        "schema_version": "architecture-plan/v1",
        "system": {
            "name": "PayStream",
            "description": "Online payments platform: checkout, card processing, ledger and payouts",
            "classification": "Synthetic, non-production example",
            "scope": f"Illustrative owned services running on {'AWS' if cloud == 'aws' else 'Google Cloud'}",
        },
        "people": [
            {"name": "Shopper", "description": "Pays for orders at merchant checkouts", "evidence": BRIEF},
            {"name": "Merchant", "description": "Accepts payments and receives payouts", "evidence": BRIEF},
            {"name": "Risk Analyst", "description": "Reviews flagged payments and fraud rules", "evidence": BRIEF},
            {"name": "Finance Operations", "description": "Reconciles settlements and payouts", "evidence": BRIEF},
        ],
        "external_systems": [
            {"name": "Acquirer Processor", "description": "Card authorization, capture and settlement", "evidence": BRIEF},
            {"name": "3-D Secure Directory Server", "description": "Card network cardholder authentication", "evidence": BRIEF},
            {"name": "Bank Payout Rail", "description": "Bank transfers for merchant payouts", "evidence": BRIEF},
            {"name": "Merchant Webhook Endpoint", "description": "Merchant back-end that calls the API and receives events", "evidence": BRIEF},
        ],
        "containers": containers,
        "flows": [
            {"from": a, "to": b, "description": d, "technology": t, "evidence": BRIEF}
            for a, b, d, t in FLOWS
        ],
        "assumptions": ["All architecture and deployment facts in this example are fictional."],
        "gaps": [],
        "deployment": deployment(cloud),
    }
    if cloud == "gcp":
        plan["gcp_icon_style"] = "auto"
    return plan


DYNAMIC_SEQUENCE = """%% Illustrative scenario; authored separately from schema 3.0 C4 views.
sequenceDiagram
  actor Shopper
  participant SDK as Checkout Web SDK
  participant Vault as Card Vault
  participant API as Payments API
  participant Orch as Payment Orchestrator
  participant Fraud as Fraud Scoring
  participant DS as 3-D Secure Directory Server
  participant Acq as Acquirer Processor
  participant Bus as Payment Event Stream
  participant Ledger as Ledger Service
  Shopper->>SDK: Enter card details
  SDK->>Vault: Tokenize card
  Vault-->>SDK: Card token
  SDK->>API: Confirm payment intent (token, idempotency key)
  API->>Orch: Authorize payment
  Orch->>Fraud: Score payment
  Fraud-->>Orch: Risk score and decision
  alt challenge required
    Orch->>DS: Authenticate cardholder
    DS-->>Orch: Authentication result
  end
  Orch->>Vault: Detokenize for network request
  Orch->>Acq: Authorization request
  Acq-->>Orch: Approved
  Orch->>Bus: payment.authorized
  Bus->>Ledger: Post pending journal entries
  Orch-->>API: Authorized
  API-->>SDK: Payment succeeded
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


README = """# PayStream: online payments example (fictional)

One payments architecture, rendered twice: once on AWS and once on Google Cloud. The editable
plans are in `plans/`. `aws/` is a complete package with C4 levels 1-4, overviews, the cloud
deployment diagrams, a card-payment sequence (`c4-dynamic.mmd`) and the fidelity and architecture
reports. `gcp/` holds only the files that differ from `aws/`: the views that use cloud service
icons and the deployment diagrams. Where a `gcp/` path is missing, the AWS file at the same path is
byte-identical.

| | AWS | Google Cloud |
| --- | --- | --- |
| Plan | [plans/aws-architecture-plan.md](plans/aws-architecture-plan.md) | [plans/gcp-architecture-plan.md](plans/gcp-architecture-plan.md) |
| L1 system context | [aws/01-system-context](aws/01-system-context) | [gcp/01-system-context](gcp/01-system-context) |
| L2 containers | [aws/02-containers](aws/02-containers) | [gcp/02-containers](gcp/02-containers) |
| L3 components | [aws/03-components](aws/03-components) | [gcp/03-components](gcp/03-components) |
| L4 code | [aws/04-code](aws/04-code) | [gcp/04-code](gcp/04-code) |
| Overviews | [aws/05-overview](aws/05-overview) | [gcp/05-overview](gcp/05-overview) |
| Production deployment (see below) | [aws/06-deployment-production](aws/06-deployment-production) | [gcp/06-deployment-production](gcp/06-deployment-production) |
| DR deployment | [aws/06-deployment-dr](aws/06-deployment-dr) | [gcp/06-deployment-dr](gcp/06-deployment-dr) |
| Progressive, small-multiples, complete (SVG/Draw.io) | [aws/large-overviews](aws/large-overviews) | [gcp/large-overviews](gcp/large-overviews) |

The two clouds place Production differently. The AWS plan runs the API and the services once in
each of two availability zones. The database and cache each have one writer in zone a that both
zones use through the cluster's primary endpoint, and a replica in zone b that takes over on
failover. Aurora keeps the data in cluster storage shared across zones, and ElastiCache copies
from the primary to the replica; the one link between the data subnets stands for both. The Google Cloud
plan follows Google Cloud's regional products: a global VPC with regional subnets holding regional
GKE clusters, Cloud Run, Cloud SQL (HA) and Memorystore (Standard Tier) as one regional instance
each, and the CDN, Cloud Armor and the global external load balancer at project scope.

[left-to-right/](left-to-right) is the AWS plan rendered with `--direction right`, so every
diagram reads left to right. Compare it with `aws/`, where the default `--direction auto` picks
whichever direction lays each diagram out best (mostly top to bottom here). It has levels 1-3, the
executive overview and the Production deployment; a file identical to its `aws/` twin (a view that `auto`
already drew left to right) is not repeated.

Regenerate with `python tools/generate_payments_samples.py`. Every fact here is fictional.
"""
SAME = "same as AWS"
LEFT_TO_RIGHT_KEEP = {"01-system-context", "02-containers", "03-components", "05-overview",
                      "06-deployment-production"}


def readme():
    """The README, with a plain "same as AWS" where no Google Cloud folder remains."""
    lines = []
    for line in README.splitlines():
        cells = line.split(" | ")
        if len(cells) == 3 and cells[2].startswith("[gcp/"):
            link = cells[2].removeprefix("[").split("]")[0]
            if not (OUT / link).is_dir():
                line = " | ".join([cells[0], cells[1], SAME + " |"])
        lines.append(line)
    return chr(10).join(lines) + chr(10)


def main():
    (OUT / "plans").mkdir(parents=True, exist_ok=True)
    for cloud in CLOUDS:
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
