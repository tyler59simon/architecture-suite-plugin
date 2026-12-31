"""Generate the fictional PayStream online payments example on AWS, Google Cloud and Azure.

    python tools/generate_payments_samples.py   (needs `architecture-suite` next to this Python)

One logical architecture (people, external systems, containers, components, code and flows)
is bound three times, to AWS, Google Cloud and Azure services, and each binding is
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

Levels 1-4 are identical in all packages apart from cloud icons and the service names under
them. The deployment uses schema 3.0 in full: a Production environment (two zones on AWS, zonal
AKS pools and a zone-redundant Container Apps environment on Azure, regional on Google Cloud),
with DNS, CDN, WAF and load-balancer infrastructure nodes and declared links, and a small DR
environment. A Google Cloud or Azure file that is byte-identical to its AWS counterpart is not
kept. Every fact here is fictional.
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
     "React single-page app", {"aws": "Amazon CloudFront", "gcp": "Cloud CDN",
                                "azure": "Azure Static Web Apps"}, []),
    ("Payments API", "Public REST API for payment intents, captures and refunds",
     "Go", {"aws": "Amazon ECS", "gcp": "Cloud Run", "azure": "Azure Container Apps"}, [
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
     "Rust", {"aws": "Amazon ECS", "gcp": "Google Kubernetes Engine",
              "azure": "Azure Kubernetes Service"}, [
         component("Card Tokenizer", "Swaps card numbers for single-purpose tokens", "Rust",
                   code("CardTokenizer", "class",
                        "+tokenize(pan, expiry): CardToken", "+detokenize(token): CardData")),
         component("Envelope Encryptor", "Encrypts card data with per-record data keys", "Rust",
                   code("EnvelopeEncryptor", "class",
                        "+encrypt(plaintext, keyId): Ciphertext", "+decrypt(ciphertext): Bytes")),
     ]),
    ("Payment Orchestrator", "Drives each payment through authorization, capture and refund",
     "Java", {"aws": "Amazon EKS", "gcp": "Google Kubernetes Engine",
              "azure": "Azure Kubernetes Service"}, [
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
     "Python ML model", {"aws": "Amazon SageMaker", "gcp": "Vertex AI",
                         "azure": "Azure Machine Learning"}, [
         component("Risk Scorer", "Returns a risk score from the hosted model", "Python",
                   code("RiskScorer", "class", "+score(payment): RiskScore")),
         component("Rules Engine", "Applies merchant and platform block rules", "Python",
                   code("RuleSet", "class", "+evaluate(payment, score): Decision")),
     ]),
    ("Ledger Service", "Double-entry ledger of balances, fees and payouts",
     "Kotlin", {"aws": "Amazon ECS", "gcp": "Cloud Run", "azure": "Azure Container Apps"}, [
         component("Journal Writer", "Posts balanced journal entries for money movements", "Kotlin",
                   code("JournalWriter", "class", "+post(entries): JournalId")),
         component("Balance Calculator", "Computes available and pending merchant balances", "Kotlin",
                   code("BalanceCalculator", "class", "+balance(merchantId, currency): Balance")),
     ]),
    ("Webhook Dispatcher", "Signs and delivers payment events to merchants, with retries",
     "Node.js", {"aws": "AWS Lambda", "gcp": "Cloud Functions", "azure": "Azure Functions"}, []),
    ("Settlement Worker", "Reconciles acquirer settlement files and initiates payouts",
     "Python batch jobs", {"aws": "AWS Batch", "gcp": "Batch", "azure": "Batch Accounts"}, []),
    ("Payments Database", "Payment intents, merchants and API keys", "PostgreSQL",
     {"aws": "Amazon Aurora", "gcp": "Cloud SQL", "azure": "Azure Database for PostgreSQL"}, []),
    ("Ledger Store", "Strongly consistent journal and balance records", "Distributed SQL",
     {"aws": "Amazon Aurora", "gcp": "Cloud Spanner", "azure": "Azure SQL Database"}, []),
    ("Idempotency Cache", "Short-lived idempotency keys and responses", "Redis",
     {"aws": "Amazon ElastiCache", "gcp": "Memorystore", "azure": "Azure Managed Redis"}, []),
    ("Payment Event Stream", "Ordered payment lifecycle events", "Event bus",
     {"aws": "Amazon EventBridge", "gcp": "Pub/Sub", "azure": "Service Bus"}, []),
    ("Vault Key Store", "Key-encryption keys for the card vault", "Managed KMS",
     {"aws": "AWS Key Management Service", "gcp": "Key Management Service",
      "azure": "Key Vaults"}, []),
    ("Reporting Warehouse", "Reconciliation and finance analytics", "Columnar warehouse",
     {"aws": "Amazon Redshift", "gcp": "BigQuery", "azure": "Azure Synapse Analytics"}, []),
    ("Settlement Archive", "Raw acquirer settlement files", "Object storage",
     {"aws": "Amazon S3", "gcp": "Cloud Storage", "azure": "Storage Accounts"}, []),
]

FLOWS = [
    ("Shopper", "Checkout Web SDK", "Enters card details", "HTTPS"),
    ("Checkout Web SDK", "Card Tokenizer", "Exchanges the card for a token", "HTTPS"),
    ("Checkout Web SDK", "Payment Intents Controller", "Confirms the payment", "HTTPS"),
    ("Merchant", "Merchant Dashboard", "Reviews payments and payouts", "HTTPS"),
    ("Merchant Dashboard", "Payment Intents Controller", "Lists and refunds payments", "HTTPS"),
    ("Merchant Webhook Endpoint", "Merchant Authenticator", "Calls the API", "HTTPS"),
    ("Merchant Authenticator", "Payments Database", "Checks API keys", "SQL"),
    ("Payment Intents Controller", "Idempotency Guard", "Reserves the idempotency key", "in-process"),
    ("Idempotency Guard", "Idempotency Cache", "Stores request keys", "Redis"),
    ("Payment Intents Controller", "Payments Database", "Saves payments", "SQL"),
    ("Payment Intents Controller", "Payment State Machine", "Starts authorization", "gRPC"),
    ("Payment State Machine", "Risk Scorer", "Requests a fraud score", "gRPC"),
    ("PaymentStateMachine", "PaymentState", "Delegates each state change", "in-process"),
    ("Risk Scorer", "Rules Engine", "Applies block and review rules", "in-process"),
    ("Risk Analyst", "Rules Engine", "Tunes the fraud rules", "HTTPS"),
    ("Payment State Machine", "3DS Handler", "Requests cardholder authentication", "in-process"),
    ("3DS Handler", "3-D Secure Directory Server", "Authenticates the cardholder", "EMV 3DS over HTTPS"),
    ("Payment State Machine", "Acquirer Router", "Sends authorization and capture", "in-process"),
    ("Acquirer Router", "Card Tokenizer", "Reads the card number", "mTLS"),
    ("Acquirer Router", "Acquirer Processor", "Authorizes and captures", "ISO 8583 over TLS"),
    ("Card Tokenizer", "Envelope Encryptor", "Encrypts card records", "in-process"),
    ("Envelope Encryptor", "Vault Key Store", "Wraps data keys", "KMS API"),
    ("Payment State Machine", "Payment Event Stream", "Publishes payment events", "events"),
    ("Payment Event Stream", "Journal Writer", "Delivers payment events", "events"),
    ("Journal Writer", "Ledger Store", "Posts journal entries", "SQL"),
    ("Journal Writer", "Reporting Warehouse", "Streams journal entries", "batch export"),
    ("Payment Event Stream", "Webhook Dispatcher", "Delivers merchant events", "events"),
    ("Webhook Dispatcher", "Merchant Webhook Endpoint", "Delivers signed webhooks", "HTTPS"),
    ("Daily settlement run", "Settlement Worker", "Starts settlement", "schedule"),
    ("Settlement Worker", "Acquirer Processor", "Downloads settlement files", "SFTP"),
    ("Settlement Worker", "Settlement Archive", "Archives settlement files", "object API"),
    ("Settlement Worker", "Balance Calculator", "Reconciles balances", "gRPC"),
    ("Settlement Worker", "Bank Payout Rail", "Starts payouts", "ISO 20022"),
    ("Finance Operations", "Reporting Warehouse", "Runs payout reports", "SQL"),
]

# The numbered main path, from the shopper to the merchant.
MAIN_PATH = [
    ("Shopper", "Checkout Web SDK"),
    ("Checkout Web SDK", "Card Tokenizer"),
    ("Checkout Web SDK", "Payment Intents Controller"),
    ("Payment Intents Controller", "Payment State Machine"),
    ("Payment State Machine", "Risk Scorer"),
    ("Acquirer Router", "Acquirer Processor"),
    ("Payment State Machine", "Payment Event Stream"),
    ("Payment Event Stream", "Webhook Dispatcher"),
    ("Webhook Dispatcher", "Merchant Webhook Endpoint"),
]
# What the system does: one card for each in the executive overview.
CAPABILITIES = {
    "Checkout": ("Checkout Web SDK", "Card Vault", "Vault Key Store"),
    "Payment processing": ("Payments API", "Payment Orchestrator", "Fraud Scoring",
                           "Payments Database", "Idempotency Cache"),
    "Merchant tools": ("Merchant Dashboard", "Payment Event Stream", "Webhook Dispatcher"),
    "Ledger and reports": ("Ledger Service", "Ledger Store", "Reporting Warehouse"),
    "Payouts": ("Settlement Worker", "Settlement Archive"),
}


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
# On Azure, a subnet spans the zones of its region, so a subnet holds the two zones
# (subnet > zone). The AKS node pools run once per zone (groups zone-1 and zone-2), on the
# node named here plus the zone number. Container Apps needs a subnet of its own, and a
# zone-redundant environment spreads replicas across zones itself, so the apps on it are
# placed once on that subnet (AZURE_APPS). Azure Database for PostgreSQL needs a delegated
# subnet; with zone-redundant HA it keeps the writer in zone 1 and a standby in zone 2,
# placed as on AWS. Azure Managed Redis is one regional, zone-redundant instance.
AZURE_ZONAL = {
    "Payment Orchestrator": "orchestrator-cluster",
    "Card Vault": "cde-subnet-zone",
}
AZURE_APPS = ("Payments API", "Ledger Service")
AZURE_ZONES = ("zone-1", "zone-2")
# role: (name, service, the node that holds it). Cloud CDN and Cloud Armor work on a global
# external Application Load Balancer, so the Google Cloud edge sits at project scope. Azure
# Front Door, its WAF policy and the DNS zone are global resources, kept in the production
# resource group above the region, with the regional Application Gateway in the virtual
# network as Front Door's origin.
EDGE = {
    "aws": {"dns": ("Route 53", "Amazon Route 53", "account"),
            "cdn": ("CloudFront", "Amazon CloudFront", "account"),
            "waf": ("Edge WAF", "AWS WAF", "region"),
            "load-balancer": ("Public ALB", "Elastic Load Balancing", "vpc")},
    "gcp": {"dns": ("Cloud DNS", "Cloud DNS", "account"),
            "cdn": ("Cloud CDN", "Cloud CDN", "account"),
            "waf": ("Cloud Armor", "Cloud Armor", "account"),
            "load-balancer": ("Global external load balancer", "Cloud Load Balancing", "account")},
    "azure": {"dns": ("Azure DNS", "Azure DNS", "resource-group"),
              "cdn": ("Front Door", "Azure Front Door", "resource-group"),
              "waf": ("Front Door WAF", "Web Application Firewall Policies(WAF)", "resource-group"),
              "load-balancer": ("Application Gateway", "Application Gateways", "vnet")},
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


def azure_subnet(ident, name, cluster=False):
    """An Azure subnet holding zones 1 and 2, each with an AKS node pool if cluster is set."""
    zones = []
    for number in (1, 2):
        children = ([{"id": f"orchestrator-cluster-{number}",
                      "name": f"orchestrator-cluster (zone {number} pool)", "type": "cluster"}]
                    if cluster else [])
        zones.append({"id": f"{ident}-zone-{number}", "name": f"zone {number}",
                      "type": "availability-zone", "children": children})
    return {"id": ident, "name": name, "type": "subnet", "children": zones}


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
    elif cloud == "azure":
        groups = list(AZURE_ZONES)
        vnet = {"id": "payments-vnet", "name": "payments-vnet", "type": "vnet",
                "infrastructure": infrastructure(cloud, "vnet"),
                "children": [{"id": "apps-subnet", "name": "apps-subnet (Container Apps)",
                              "type": "subnet"},
                             azure_subnet("aks-subnet", "aks-subnet", cluster=True),
                             azure_subnet("cde-subnet", "cde-subnet (cardholder data)"),
                             azure_subnet("postgres-subnet", "postgres-subnet (delegated)")]}
        owner = {"id": "paystream-prod", "name": "PayStream production subscription",
                 "type": "subscription", "provider": cloud,
                 "children": [{"id": "rg-paystream-prod", "name": "rg-paystream-prod",
                               "type": "resource-group",
                               "infrastructure": infrastructure(cloud, "resource-group"),
                               "children": [
                                   {"id": "primary-region", "name": "northeurope", "type": "region",
                                    "children": [vnet]}]}]}
        placed = [{"element": e, "node": f"{node}-{g.rsplit('-', 1)[1]}", "groups": [g]}
                  for g in groups for e, node in AZURE_ZONAL.items()]
        placed += [{"element": e, "node": "apps-subnet", "groups": list(groups)}
                   for e in AZURE_APPS]
        placed += [{"element": "Payments Database", "node": "postgres-subnet-zone-1",
                    "groups": list(groups)},
                   {"element": "Payments Database", "node": "postgres-subnet-zone-2"},
                   {"element": "Idempotency Cache", "node": "primary-region",
                    "groups": list(groups)}]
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
    # An Azure static web app, like every Azure resource, belongs to a resource group.
    dashboard = "rg-paystream-prod" if cloud == "azure" else "paystream-prod"
    placements = [{"element": "Checkout Web SDK", "node": "browser-runtime"},
                  {"element": "Merchant Dashboard", "node": dashboard}, *placed]
    placements += [{"element": e, "node": "primary-region", "groups": list(groups)} for e in REGIONAL]
    dns, cdn, waf, balancer = (EDGE[cloud][role][0] for role in ("dns", "cdn", "waf", "load-balancer"))
    links = [
        {"from": dns, "to": cdn, "description": "Resolves pay.paystream.example",
         "technology": "DNS"},
        {"from": "Checkout Web SDK", "to": cdn,
         "description": "Sends payments", "technology": "HTTPS"},
        {"from": "Merchant", "to": cdn, "description": "Opens the dashboard",
         "technology": "HTTPS"},
        {"from": "Merchant Webhook Endpoint", "to": cdn, "description": "Calls the API",
         "technology": "HTTPS"},
        {"from": cdn, "to": "Merchant Dashboard", "description": "Serves the dashboard app",
         "technology": "HTTPS"},
        {"from": "Merchant Dashboard", "to": cdn,
         "description": "Calls the API",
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
    elif cloud == "azure":
        links.append({"from": "postgres-subnet-zone-1", "to": "postgres-subnet-zone-2",
                      "description": "Managed replication to the zone 2 standby",
                      "technology": "PostgreSQL zone-redundant HA"})
    return {"name": "Production", "id": "production", "nodes": [owner, browser],
            "placements": placements, "links": links}


def dr_entry(cloud, name):
    """The DR network's own load balancer, and the links that bring outside calls through it."""
    service = EDGE[cloud]["load-balancer"][1]
    return [{"name": name, "role": "load-balancer", f"{cloud}_service": service}], [
        {"from": "Merchant Webhook Endpoint", "to": name, "description": "Calls the API",
         "technology": "HTTPS"},
        {"from": name, "to": "Payments API", "description": "Forwards API requests",
         "technology": "HTTPS"},
    ]


def disaster_recovery(cloud):
    region = {"aws": "eu-central-1", "gcp": "europe-west4", "azure": "westeurope"}[cloud]
    if cloud == "azure":
        # West Europe is North Europe's paired region.
        entry, links = dr_entry(cloud, "DR Application Gateway")
        vnet = {"id": "dr-vnet", "name": "dr-vnet", "type": "vnet", "infrastructure": entry, "children": [
            {"id": "dr-apps-subnet", "name": "dr-apps-subnet (Container Apps)", "type": "subnet"},
            {"id": "dr-postgres-subnet", "name": "dr-postgres-subnet (delegated)", "type": "subnet"},
        ]}
        owner = {"id": "paystream-dr", "name": "PayStream DR subscription", "type": "subscription",
                 "provider": cloud, "children": [{
                     "id": "rg-paystream-dr", "name": "rg-paystream-dr", "type": "resource-group",
                     "children": [{"id": "dr-region", "name": region, "type": "region",
                                   "children": [vnet]}]}]}
        return {"name": "DR", "id": "dr", "nodes": [owner], "placements": [
            {"element": "Payments API", "node": "dr-apps-subnet"},
            {"element": "Payments Database", "node": "dr-postgres-subnet"},
        ], "links": links}
    if cloud == "gcp":
        # Cloud Run and a regional Cloud SQL instance: nothing here is zonal or in a subnet.
        owner = {"id": "paystream-dr", "name": "paystream-dr", "type": "project", "provider": cloud,
                 "children": [{"id": "dr-region", "name": region, "type": "region"}]}
        return {"name": "DR", "id": "dr", "nodes": [owner], "placements": [
            {"element": "Payments API", "node": "dr-region"},
            {"element": "Payments Database", "node": "dr-region"},
        ]}
    entry, links = dr_entry(cloud, "DR ALB")
    owner = {"id": "paystream-dr", "name": "PayStream DR account", "type": "account"}
    owner |= {"provider": cloud, "children": [{
        "id": "dr-region", "name": region, "type": "region", "children": [{
            "id": "dr-vpc", "name": "dr-vpc", "type": "vpc", "infrastructure": entry, "children": [
                {"id": "dr-app-subnet", "name": "dr-app-subnet", "type": "subnet"},
                {"id": "dr-data-subnet", "name": "dr-data-subnet", "type": "subnet"},
            ]}]}]}
    return {"name": "DR", "id": "dr", "nodes": [owner], "placements": [
        {"element": "Payments API", "node": "dr-app-subnet"},
        {"element": "Payments Database", "node": "dr-data-subnet"},
    ], "links": links}


def deployment(cloud):
    """Production in two zones behind DNS, CDN, WAF and a load balancer, and a small DR."""
    return {"evidence": LISTING, "environments": [production(cloud), disaster_recovery(cloud)]}


def payments_plan(cloud):
    field = cloud + "_service"
    containers = []
    for name, description, technology, services, components in CONTAINERS:
        item = {"name": name, "description": description, "technology": technology,
                "evidence": BRIEF,
                "group": next(g for g, names in CAPABILITIES.items() if name in names)}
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
            "scope": f"Illustrative owned services running on {CLOUD_NAMES[cloud]}",
        },
        "people": [
            {"name": "Shopper", "description": "Pays for orders at merchant checkouts", "evidence": BRIEF},
            {"name": "Merchant", "description": "Accepts payments and receives payouts", "evidence": BRIEF},
            {"name": "Risk Analyst", "description": "Reviews flagged payments and fraud rules", "evidence": BRIEF},
            {"name": "Finance Operations", "description": "Reconciles settlements and payouts", "evidence": BRIEF},
        ],
        "triggers": [
            {"name": "Daily settlement run", "kind": "schedule",
             "description": "Starts after the card networks close the day", "evidence": BRIEF},
        ],
        "external_systems": [
            {"name": "Acquirer Processor", "kind": "vendor", "description": "Card authorization, capture and settlement", "evidence": BRIEF},
            {"name": "3-D Secure Directory Server", "kind": "vendor", "description": "Card network cardholder authentication", "evidence": BRIEF},
            {"name": "Bank Payout Rail", "kind": "partner", "description": "Bank transfers for merchant payouts", "evidence": BRIEF},
            {"name": "Merchant Webhook Endpoint", "description": "Merchant back-end that calls the API and receives events", "evidence": BRIEF},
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

One payments architecture, rendered three times: on AWS, on Google Cloud and on Azure. The editable
plans are in `plans/`. `aws/` is a complete package with C4 levels 1-4, overviews, the cloud
deployment diagrams, a card-payment sequence (`c4-dynamic.mmd`) and the fidelity and architecture
reports. `gcp/` and `azure/` hold only the files that differ from `aws/`: the views that use cloud
service icons and the deployment diagrams. Where a `gcp/` or `azure/` path is missing, the AWS file
at the same path is byte-identical.

| | AWS | Google Cloud | Azure |
| --- | --- | --- | --- |
| Plan | [plans/aws-architecture-plan.md](plans/aws-architecture-plan.md) | [plans/gcp-architecture-plan.md](plans/gcp-architecture-plan.md) | [plans/azure-architecture-plan.md](plans/azure-architecture-plan.md) |
| L1 system context | [aws/01-system-context](aws/01-system-context) | [gcp/01-system-context](gcp/01-system-context) | [azure/01-system-context](azure/01-system-context) |
| L2 containers | [aws/02-containers](aws/02-containers) | [gcp/02-containers](gcp/02-containers) | [azure/02-containers](azure/02-containers) |
| L3 components | [aws/03-components](aws/03-components) | [gcp/03-components](gcp/03-components) | [azure/03-components](azure/03-components) |
| L4 code | [aws/04-code](aws/04-code) | [gcp/04-code](gcp/04-code) | [azure/04-code](azure/04-code) |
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
"""
SAME = "same as AWS"
LEFT_TO_RIGHT_KEEP = {"01-system-context", "02-containers", "03-components", "05-overview",
                      "06-deployment-production"}


def readme():
    """The README, with a plain "same as AWS" where no Google Cloud or Azure folder remains."""
    lines = []
    for line in README.splitlines():
        cells = line.removesuffix(" |").split(" | ")
        if len(cells) == 4 and cells[2].startswith("[gcp/"):
            for i in (2, 3):
                link = cells[i].removeprefix("[").split("]")[0]
                if not (OUT / link).is_dir():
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
