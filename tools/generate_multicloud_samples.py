"""Generate the fictional Quillmoor Learning multicloud example: courses on AWS, insights on Google Cloud.

    python tools/generate_multicloud_samples.py   (needs `architecture-suite` next to this Python)

  examples/multicloud-learning/plans/architecture-plan.md   checked-in, editable input
  examples/multicloud-learning/diagrams/                     context, containers, executive
                                                             overview and the deployment

One deployment environment holds an AWS account and a Google Cloud project side by side. Each
cloud is one deployment group, so flows become instance links only inside a cloud, and the
Course API reaches Google Cloud only through declared links over a site-to-site VPN between the
AWS VPN gateway and Cloud VPN. The plan has no components, so levels 3 and 4 are skipped. Every
fact here is fictional.
"""

import shutil
import subprocess
import sys
import sysconfig
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/architecture-suite-runtime/scripts"))
from architecture_suite.plan import render_plan  # noqa: E402

OUT = ROOT / "examples/multicloud-learning"
CLI = Path(sysconfig.get_path("scripts")) / (
    "architecture-suite.exe" if sys.platform == "win32" else "architecture-suite"
)
BRIEF = "fictional brief"
LISTING = "fictional infrastructure listing"

# name, description, technology, (provider, service)
CONTAINERS = [
    ("Course Web App", "Course catalogue, lesson player and instructor tools",
     "React single-page app", ("aws", "Amazon CloudFront")),
    ("Course API", "Courses, enrolments, progress and subscriptions", "Go",
     ("aws", "Amazon ECS")),
    ("Course Database", "Courses, learners and progress", "PostgreSQL", ("aws", "Amazon Aurora")),
    ("Video Library", "Lesson videos and course files", "Object storage", ("aws", "Amazon S3")),
    ("Recommendation Service", "Suggests the next course and lesson for each learner", "Python",
     ("gcp", "Cloud Run")),
    ("Recommendation Model", "Ranks courses for a learner", "Python ML model",
     ("gcp", "Vertex AI")),
    ("Activity Events", "Lesson, quiz and enrolment events", "Event bus", ("gcp", "Pub/Sub")),
    ("Learning Analytics", "Activity history, learner features and reports",
     "Columnar warehouse", ("gcp", "BigQuery")),
]
FLOWS = [
    ("Learner", "Course Web App", "Takes courses and watches lessons", "HTTPS"),
    ("Instructor", "Course Web App", "Publishes courses and lessons", "HTTPS"),
    ("Course Web App", "Course API", "Loads courses and recommendations", "HTTPS"),
    ("Course Web App", "Video Library", "Streams lesson videos", "HTTPS"),
    ("Course API", "Course Database", "Stores courses and progress", "SQL"),
    ("Course API", "Video Library", "Signs lesson video URLs", "S3 API"),
    ("Course API", "Payment Provider", "Charges subscriptions", "HTTPS"),
    ("Course API", "Recommendation Service", "Requests recommendations", "gRPC"),
    ("Course API", "Activity Events", "Publishes learning activity", "Pub/Sub API"),
    ("Activity Events", "Learning Analytics", "Writes activity to tables", "BigQuery subscription"),
    ("Recommendation Service", "Recommendation Model", "Gets course rankings", "Vertex AI API"),
    ("Recommendation Service", "Learning Analytics", "Reads learner features", "SQL"),
    ("Data Analyst", "Learning Analytics", "Runs engagement reports", "SQL"),
]
# The numbered main path, and what the system does (one card for each in the executive overview).
MAIN_PATH = [
    ("Learner", "Course Web App"),
    ("Course Web App", "Course API"),
    ("Course API", "Recommendation Service"),
    ("Recommendation Service", "Recommendation Model"),
    ("Course API", "Activity Events"),
    ("Activity Events", "Learning Analytics"),
]
CAPABILITIES = {
    "Course delivery": ("Course Web App", "Course API", "Course Database", "Video Library"),
    "Recommendations": ("Recommendation Service", "Recommendation Model"),
    "Learning insights": ("Activity Events", "Learning Analytics"),
}
# Each cloud is one deployment group, so flows become instance links only inside a cloud.
AWS = {"Course Web App": "Quillmoor AWS account", "Course API": "app-subnet",
       "Course Database": "data-subnet", "Video Library": "eu-west-2"}
GCP = {"Recommendation Service": "europe-west2", "Recommendation Model": "europe-west2",
       "Activity Events": "quillmoor-insights", "Learning Analytics": "europe-west2"}


def deployment():
    """An AWS account and a Google Cloud project in one environment, joined by a VPN."""
    account = {
        "name": "Quillmoor AWS account", "type": "account", "provider": "aws", "children": [{
            "name": "eu-west-2", "type": "region", "children": [{
                "name": "courses-vpc", "type": "vpc",
                "infrastructure": [{"name": "Public ALB", "role": "load-balancer",
                                    "aws_service": "Elastic Load Balancing"},
                                   {"name": "AWS VPN gateway", "role": "vpn-gateway",
                                    "aws_service": "AWS Site-to-Site VPN"}],
                "children": [{"name": "app-subnet", "type": "subnet"},
                             {"name": "data-subnet", "type": "subnet"}],
            }],
        }],
    }
    project = {
        "name": "quillmoor-insights", "type": "project", "provider": "gcp", "children": [
            {"name": "europe-west2", "type": "region"},
            {"name": "insights-vpc", "type": "vpc", "infrastructure": [
                {"name": "Cloud VPN gateway", "role": "vpn-gateway", "gcp_service": "Cloud VPN"},
                {"name": "Internal Application Load Balancer", "role": "load-balancer",
                 "technology": "Serverless NEG, HTTP/2", "gcp_service": "Cloud Load Balancing"},
            ]},
        ],
    }
    placements = [{"element": e, "node": n, "groups": ["aws"]} for e, n in AWS.items()]
    placements += [{"element": e, "node": n, "groups": ["gcp"]} for e, n in GCP.items()]
    links = [
        {"from": "Course Web App", "to": "Public ALB",
         "description": "Loads courses and recommendations", "technology": "HTTPS"},
        {"from": "Public ALB", "to": "Course API", "description": "Forwards API requests",
         "technology": "HTTPS"},
        {"from": "Course API", "to": "AWS VPN gateway",
         "description": "Sends requests and activity events", "technology": "HTTPS"},
        {"from": "AWS VPN gateway", "to": "Cloud VPN gateway", "description": "Site-to-site tunnels",
         "technology": "IPsec"},
        {"from": "Cloud VPN gateway", "to": "Internal Application Load Balancer",
         "description": "Forwards recommendation requests", "technology": "gRPC"},
        {"from": "Internal Application Load Balancer", "to": "Recommendation Service",
         "description": "Forwards recommendation requests",
         "technology": "gRPC"},
        {"from": "Cloud VPN gateway", "to": "Activity Events",
         "description": "Forwards activity events",
         "technology": "Pub/Sub API"},
    ]
    return {"nodes": [account, project], "placements": placements, "links": links,
            "evidence": LISTING}


def multicloud_plan():
    containers = []
    for name, description, technology, (provider, service) in CONTAINERS:
        containers.append({"name": name, "description": description, "technology": technology,
                           "group": next(g for g, names in CAPABILITIES.items() if name in names),
                           "evidence": BRIEF, f"{provider}_service": service})
    return {
        "schema_version": "architecture-plan/v1",
        "system": {
            "name": "Quillmoor Learning",
            "description": "Online courses with personalised recommendations and learning analytics",
            "classification": "Synthetic, non-production example",
            "scope": "Illustrative course delivery on AWS and insights on Google Cloud",
        },
        "people": [
            {"name": "Learner", "description": "Takes courses and watches lessons", "evidence": BRIEF},
            {"name": "Instructor", "description": "Writes and publishes courses", "evidence": BRIEF},
            {"name": "Data Analyst", "description": "Studies engagement and course completion",
             "evidence": BRIEF},
        ],
        "external_systems": [
            {"name": "Payment Provider", "description": "Charges learner subscriptions",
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


README = """# Quillmoor Learning: courses on AWS, insights on Google Cloud (fictional)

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
"""


def run(*args, label):
    result = subprocess.run([str(CLI), *map(str, args)], capture_output=True, text=True)
    if result.returncode:
        raise SystemExit(f"{label} failed\n{result.stdout}{result.stderr}")
    return result


def main():
    (OUT / "plans").mkdir(parents=True, exist_ok=True)
    plan_path = OUT / "plans" / "architecture-plan.md"
    plan_path.write_bytes(render_plan(multicloud_plan()).encode("utf-8"))
    run("plan-lint", "--plan", plan_path, "--strict", label="plan-lint")
    diagrams = OUT / "diagrams"
    if diagrams.exists():
        shutil.rmtree(diagrams)
    run("plan-render", "--plan", plan_path, "--output", diagrams,
        "--format", "mermaid,drawio,png,svg,plantuml", "--confirm-write", "--level", "all",
        "--overview-style", "executive", label="plan-render")
    (OUT / "README.md").write_bytes(README.encode("utf-8"))
    print(f"multicloud-learning: {sum(1 for p in OUT.rglob('*') if p.is_file())} files")


if __name__ == "__main__":
    main()
