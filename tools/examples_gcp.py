"""Fictional Google Cloud example: RidePulse, a real-time ride dispatch platform."""

from copy import deepcopy
from architecture_suite.plan import compile_plan

SYSTEM_ID = "ridepulse"
BRIEF = "fictional brief"
BALANCER = "Global external load balancer"


def _code(name, member):
    return {
        "name": name,
        "description": "Illustrative implementation",
        "kind": "class",
        "members": [member],
        "evidence": BRIEF,
    }


def _component(name, description, *code):
    return {
        "name": name,
        "description": description,
        "evidence": BRIEF,
        "code": list(code),
    }


def _container(name, description, technology, service, *components):
    item = {
        "name": name,
        "description": description,
        "technology": technology,
        "gcp_service": service,
        "evidence": BRIEF,
    }
    if name in CAPABILITIES:
        item["group"] = CAPABILITIES[name]
    if components:
        item["components"] = list(components)
    return item


FLOWS = [
    ("Rider", "Trip Controller", "Requests a trip", "HTTPS"),
    ("Driver", "Trip Controller", "Accepts trip offers", "gRPC"),
    ("Driver", "Location Ingest", "Streams GPS pings", "HTTPS"),
    ("Operations Analyst", "Telemetry Lake", "Runs fleet reports", "SQL"),
    ("AuthMiddleware", "Trip Store", "Verifies rider accounts", "Spanner API"),
    ("TripController", "Event Bus", "Publishes trip requests", "Pub/Sub"),
    ("TripController", "Payment Gateway", "Charges completed trips", "HTTPS"),
    ("Event Bus", "MatchingEngine", "Delivers trip events", "push subscription"),
    ("MatchingEngine", "Location Cache", "Finds nearby drivers", "Redis"),
    ("MatchingEngine", "ETA Model", "Requests arrival estimates", "HTTPS"),
    ("MatchingEngine", "Maps Provider", "Fetches road routes", "HTTPS"),
    ("FarePricer", "Trip Store", "Records the assignment", "Spanner API"),
    ("Matching Engine", "Event Bus", "Publishes driver assignments", "Pub/Sub"),
    ("Location Ingest", "Location Cache", "Updates driver position", "Redis"),
    ("Location Ingest", "Fleet Time Series", "Appends telemetry samples", "Bigtable API"),
    ("Location Ingest", "Event Bus", "Publishes location samples", "Pub/Sub"),
    ("Event Bus", "Notification Worker", "Delivers assignment events", "event"),
    ("Notification Worker", "SMS Gateway", "Alerts rider and driver", "HTTPS"),
    ("Event Bus", "Telemetry Lake", "Streams events for analytics", "BigQuery subscription"),
    ("Fleet Time Series", "Location Archive", "Exports daily snapshots", "Dataflow template"),
]
# The numbered main path, and what the system does (one card for each in the executive overview).
MAIN_PATH = [
    ("Rider", "Trip Controller"),
    ("TripController", "Event Bus"),
    ("Event Bus", "MatchingEngine"),
    ("MatchingEngine", "Location Cache"),
    ("FarePricer", "Trip Store"),
    ("Matching Engine", "Event Bus"),
    ("Event Bus", "Notification Worker"),
    ("Notification Worker", "SMS Gateway"),
]
CAPABILITIES = {
    "Rider Gateway": "Trips", "Trip Store": "Trips",
    "Event Bus": "Driver matching", "Dispatch Service": "Driver matching", "ETA Model": "Driver matching",
    "Location Ingest": "Live locations", "Location Cache": "Live locations",
    "Fleet Time Series": "Fleet analytics", "Telemetry Lake": "Fleet analytics",
    "Location Archive": "Fleet analytics",
}


def ridepulse_plan() -> dict:
    plan = {
        "schema_version": "architecture-plan/v1",
        "gcp_icon_style": "auto",
        "system": {
            "name": "RidePulse",
            "description": "Real-time ride dispatch and fleet telemetry platform",
            "classification": "Synthetic, non-production example",
            "scope": "Illustrative owned services running on Google Cloud",
        },
        "people": [
            {"name": "Rider", "description": "Requests and takes trips", "evidence": BRIEF},
            {"name": "Driver", "description": "Accepts offers and drives trips", "evidence": BRIEF},
            {
                "name": "Operations Analyst",
                "description": "Monitors fleet health and demand",
                "evidence": BRIEF,
            },
        ],
        "external_systems": [
            {"name": "Maps Provider", "description": "Routing and geocoding", "evidence": BRIEF},
            {"name": "Payment Gateway", "description": "Card authorization and capture", "evidence": BRIEF},
            {"name": "SMS Gateway", "description": "Text message delivery", "evidence": BRIEF},
        ],
        "containers": [
            _container(
                "Rider Gateway",
                "Terminates rider and driver mobile traffic",
                "Go gRPC and HTTPS",
                "Google Kubernetes Engine",
                _component(
                    "Auth Middleware",
                    "Authenticates callers and enforces quotas",
                    _code("AuthMiddleware", "+authenticate(token): Principal"),
                ),
                _component(
                    "Trip Controller",
                    "Accepts trip requests and publishes events",
                    _code("TripController", "+requestTrip(request): TripId"),
                ),
            ),
            _container(
                "Dispatch Service",
                "Matches riders with nearby drivers and prices fares",
                "Java on Cloud Run",
                "Cloud Run",
                _component(
                    "Matching Engine",
                    "Scores candidate drivers",
                    _code("MatchingEngine", "+match(trip): Assignment"),
                ),
                _component(
                    "Fare Pricer",
                    "Quotes surge-aware fares",
                    _code("FarePricer", "+quote(trip): Fare"),
                ),
            ),
            _container(
                "Location Ingest",
                "Accepts driver GPS pings at high volume",
                "Rust on Cloud Run",
                "Cloud Run",
            ),
            _container(
                "Notification Worker",
                "Sends push and SMS alerts",
                "Node.js",
                "Cloud Functions",
            ),
            _container("Event Bus", "Carries trip and location events", "Pub/Sub", "Pub/Sub"),
            _container("Trip Store", "Transactional trip and account records", "Spanner", "Cloud Spanner"),
            _container("Location Cache", "Latest driver positions", "Redis", "Memorystore"),
            _container("Fleet Time Series", "High-rate telemetry history", "Bigtable", "Bigtable"),
            _container("Telemetry Lake", "Analytics warehouse", "BigQuery", "BigQuery"),
            _container("Location Archive", "Daily telemetry snapshots", "Object storage", "Cloud Storage"),
            _container("ETA Model", "Arrival time predictions", "Vertex AI endpoint", "Vertex AI"),
        ],
        "flows": [
            {
                "from": a,
                "to": b,
                "description": d,
                "technology": t,
                "evidence": BRIEF,
                **({"order": MAIN_PATH.index((a, b)) + 1} if (a, b) in MAIN_PATH else {}),
            }
            for a, b, d, t in FLOWS
        ],
        "assumptions": ["All architecture and deployment facts in this example are fictional."],
        "gaps": [],
        "deployment": {
            "provider": "gcp",
            "evidence": "fictional infrastructure listing",
            "nodes": [
                {
                    "name": "Example Organization",
                    "type": "organization",
                    "children": [
                        {
                            "name": "ridepulse-prod",
                            "type": "project",
                            "infrastructure": [
                                {
                                    "name": BALANCER,
                                    "role": "load-balancer",
                                    "gcp_service": "Cloud Load Balancing",
                                }
                            ],
                            "children": [
                                {
                                    "name": "us-central1",
                                    "type": "region",
                                    "children": [
                                        {
                                            "name": "ridepulse-vpc",
                                            "type": "vpc",
                                            "children": [
                                                {"name": "app-subnet", "type": "subnet"},
                                                {"name": "data-subnet", "type": "subnet"},
                                            ],
                                        }
                                    ],
                                }
                            ],
                        }
                    ],
                }
            ],
            "placements": [
                {"element": e, "node": n}
                for e, n in [
                    ("Rider Gateway", "app-subnet"),
                    ("Dispatch Service", "us-central1"),
                    ("Location Ingest", "us-central1"),
                    ("Notification Worker", "us-central1"),
                    ("ETA Model", "us-central1"),
                    ("Location Cache", "data-subnet"),
                    ("Event Bus", "ridepulse-prod"),
                    ("Trip Store", "ridepulse-prod"),
                    ("Fleet Time Series", "ridepulse-prod"),
                    ("Telemetry Lake", "ridepulse-prod"),
                    ("Location Archive", "ridepulse-prod"),
                ]
            ],
            "links": [
                {"from": a, "to": b, "description": d, "technology": t}
                for a, b, d, t in [
                    ("Rider", BALANCER, "Requests a trip", "HTTPS"),
                    ("Driver", BALANCER, "Accepts offers, streams GPS pings", "gRPC, HTTPS"),
                    (BALANCER, "Rider Gateway", "Forwards app traffic", "HTTPS, gRPC"),
                    (BALANCER, "Location Ingest", "Forwards GPS pings", "HTTPS"),
                ]
            ],
        },
    }
    return deepcopy(plan)


def ridepulse_model(gcp_icon_style: str | None = None) -> dict:
    return compile_plan(ridepulse_plan(), gcp_icon_style)[0]


DYNAMIC_SEQUENCE = """%% Illustrative scenario; authored separately from the C4 views.
sequenceDiagram
  actor Rider
  participant Gateway as Rider Gateway
  participant Bus as Event Bus
  participant Dispatch as Dispatch Service
  participant Cache as Location Cache
  participant ETA as ETA Model
  participant Store as Trip Store
  actor Driver
  Rider->>Gateway: Request trip (HTTPS)
  Gateway->>Bus: Publish trip requested
  Bus->>Dispatch: Deliver trip event
  Dispatch->>Cache: Find nearby drivers
  Dispatch->>ETA: Predict arrival times
  Dispatch->>Store: Record assignment
  Dispatch->>Bus: Publish driver assignment
  Bus-->>Gateway: Deliver assignment
  Gateway-->>Driver: Offer trip (gRPC)
  Driver-->>Gateway: Accept
  Gateway-->>Rider: Driver on the way
"""
