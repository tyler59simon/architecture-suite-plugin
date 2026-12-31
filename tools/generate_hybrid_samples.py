"""Generate the fictional Fernway Markets hybrid example: grocery stores on premises, AWS behind.

    python tools/generate_hybrid_samples.py   (needs `architecture-suite` next to this Python)

  examples/hybrid-retail/plans/architecture-plan.md   checked-in, editable input
  examples/hybrid-retail/diagrams/                     context, containers, executive overview
                                                       and the deployment

One deployment environment holds an AWS account and an on-premises store site side by side.
The store is an off-cloud node with an instance count (1..400 stores) holding a store server
and a POS terminal device (4 per store). Deployment groups keep implied links inside each site,
and the store reaches AWS only through declared links over a site-to-site VPN. The plan has
no components, so levels 3 and 4 are skipped. Every fact here is fictional.
"""

import shutil
import subprocess
import sys
import sysconfig
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/architecture-suite-runtime/scripts"))
from architecture_suite.plan import render_plan  # noqa: E402

OUT = ROOT / "examples/hybrid-retail"
CLI = Path(sysconfig.get_path("scripts")) / (
    "architecture-suite.exe" if sys.platform == "win32" else "architecture-suite"
)
BRIEF = "fictional brief"
LISTING = "fictional infrastructure listing"

# name, description, technology, AWS service or None
CONTAINERS = [
    ("POS App", "Till software: scans items, takes payment and prints receipts",
     "Kotlin on Android", None),
    ("Store Hub", "Store server: prices, stock and a queue of sales to send when the link is down",
     "Go service", None),
    ("Store Database", "The store's copy of prices and its unsent sales", "PostgreSQL", None),
    ("Sales API", "Receives sales from every store and serves price updates", "Java",
     "Amazon ECS"),
    ("Catalog Service", "Prices, promotions and product data", "Python", "AWS Lambda"),
    ("Sales Database", "Sales from every store", "PostgreSQL", "Amazon Aurora"),
    ("Back Office Web", "Head-office web app for prices and promotions", "React single-page app",
     "Amazon CloudFront"),
]
FLOWS = [
    ("Cashier", "POS App", "Rings up purchases", "Touch screen"),
    ("POS App", "Store Hub", "Looks up prices and records sales", "HTTPS"),
    ("POS App", "Card Acquirer", "Authorizes card payments", "ISO 8583 over TLS"),
    ("Store Hub", "Store Database", "Reads prices and queues sales", "SQL"),
    ("Store Hub", "Sales API", "Sends sales, fetches prices", "HTTPS"),
    ("Sales API", "Sales Database", "Stores sales", "SQL"),
    ("Sales API", "Catalog Service", "Reads current prices", "HTTPS"),
    ("Merchandiser", "Back Office Web", "Sets prices and promotions", "HTTPS"),
    ("Back Office Web", "Catalog Service", "Updates prices and promotions", "HTTPS"),
]
# The numbered main path, and what the system does (one card for each in the executive overview).
MAIN_PATH = [
    ("Cashier", "POS App"),
    ("POS App", "Store Hub"),
    ("POS App", "Card Acquirer"),
    ("Store Hub", "Sales API"),
    ("Sales API", "Sales Database"),
]
CAPABILITIES = {
    "Store checkout": ("POS App", "Store Hub", "Store Database"),
    "Sales": ("Sales API", "Sales Database"),
    "Pricing": ("Catalog Service", "Back Office Web"),
}
# Each site is one deployment group, so flows become instance links only inside a site.
STORE = {"POS App": "POS runtime", "Store Hub": "Store server", "Store Database": "Store server"}
CLOUD = {"Sales API": "app-subnet", "Catalog Service": "eu-west-2",
         "Sales Database": "data-subnet", "Back Office Web": "Fernway AWS account"}


def deployment():
    """An AWS account and an on-premises store in one environment, joined by a VPN."""
    account = {
        "name": "Fernway AWS account", "type": "account", "children": [{
            "name": "eu-west-2", "type": "region", "children": [{
                "name": "stores-vpc", "type": "vpc",
                "infrastructure": [{"name": "AWS VPN gateway", "role": "vpn-gateway",
                                    "aws_service": "AWS Site-to-Site VPN"}],
                "children": [{"name": "app-subnet", "type": "subnet"},
                             {"name": "data-subnet", "type": "subnet"}],
            }],
        }],
    }
    store = {
        "name": "Fernway store", "type": "off-cloud", "instances": "1..400",
        "infrastructure": [{"name": "Store router", "role": "vpn-gateway",
                            "technology": "IPsec router"}],
        "children": [
            {"name": "Store server", "type": "execution-environment", "technology": "Linux"},
            {"name": "POS terminal", "type": "device", "instances": 4, "children": [
                {"name": "POS runtime", "type": "execution-environment", "technology": "Android"},
            ]},
        ],
    }
    placements = [{"element": e, "node": n, "groups": ["store"]} for e, n in STORE.items()]
    placements += [{"element": e, "node": n, "groups": ["cloud"]} for e, n in CLOUD.items()]
    links = [
        {"from": "Store Hub", "to": "Store router",
         "description": "Sends sales, fetches prices", "technology": "HTTPS"},
        {"from": "Store router", "to": "AWS VPN gateway", "description": "Site-to-site tunnel",
         "technology": "IPsec"},
        {"from": "AWS VPN gateway", "to": "Sales API", "description": "Forwards store traffic",
         "technology": "HTTPS"},
    ]
    return {"nodes": [account, store], "placements": placements, "links": links,
            "evidence": LISTING}


def hybrid_plan():
    containers = []
    for name, description, technology, service in CONTAINERS:
        item = {"name": name, "description": description, "technology": technology,
                "evidence": BRIEF,
                "group": next(g for g, names in CAPABILITIES.items() if name in names)}
        if service:
            item["aws_service"] = service
        containers.append(item)
    return {
        "schema_version": "architecture-plan/v1",
        "system": {
            "name": "Fernway Markets",
            "description": "Store tills, store servers and head-office sales for a grocery chain",
            "classification": "Synthetic, non-production example",
            "scope": "Illustrative store systems on premises and on AWS",
        },
        "people": [
            {"name": "Cashier", "description": "Rings up purchases at the till", "evidence": BRIEF},
            {"name": "Merchandiser", "description": "Sets prices and promotions at head office",
             "evidence": BRIEF},
        ],
        "external_systems": [
            {"name": "Card Acquirer", "description": "Authorizes card payments at the till",
             "evidence": BRIEF},
        ],
        "containers": containers,
        "flows": [
            {"from": a, "to": b, "description": d, "technology": t, "evidence": BRIEF,
             **({"order": MAIN_PATH.index((a, b)) + 1} if (a, b) in MAIN_PATH else {})}
            for a, b, d, t in FLOWS
        ],
        "assumptions": ["All architecture and deployment facts in this example are fictional."],
        "gaps": [],
        "deployment": deployment(),
    }


README = """# Fernway Markets: stores on premises, sales on AWS (fictional)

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
"""


def run(*args, label):
    result = subprocess.run([str(CLI), *map(str, args)], capture_output=True, text=True)
    if result.returncode:
        raise SystemExit(f"{label} failed\n{result.stdout}{result.stderr}")
    return result


def main():
    (OUT / "plans").mkdir(parents=True, exist_ok=True)
    plan_path = OUT / "plans" / "architecture-plan.md"
    plan_path.write_bytes(render_plan(hybrid_plan()).encode("utf-8"))
    run("plan-lint", "--plan", plan_path, "--strict", label="plan-lint")
    diagrams = OUT / "diagrams"
    if diagrams.exists():
        shutil.rmtree(diagrams)
    run("plan-render", "--plan", plan_path, "--output", diagrams,
        "--format", "mermaid,drawio,png,svg,plantuml", "--confirm-write", "--level", "all",
        "--overview-style", "executive", label="plan-render")
    (OUT / "README.md").write_bytes(README.encode("utf-8"))
    print(f"hybrid-retail: {sum(1 for p in OUT.rglob('*') if p.is_file())} files")


if __name__ == "__main__":
    main()
