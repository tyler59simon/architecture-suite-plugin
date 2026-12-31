"""Fictional reproducible examples, never analysis defaults."""

from copy import deepcopy
from .plan import compile_plan

SCENARIOS = (
    {
        "id": "order-platform",
        "name": "Order Platform",
        "purpose": "Takes customer orders, charges for them and fulfils them",
    },
    {
        "id": "research-portal",
        "name": "Research Portal",
        "purpose": "Takes paid research requests and answers them in the background",
    },
    {
        "id": "telemetry-platform",
        "name": "Telemetry Platform",
        "purpose": "Takes paid telemetry jobs and processes them in the background",
    },
)


def example_plan(index: int = 0) -> dict:
    scenario = SCENARIOS[index]

    def code(name, member):
        return {
            "name": name,
            "description": "Illustrative implementation",
            "kind": "class",
            "members": [member],
            "evidence": "fictional brief",
        }

    plan = {
        "schema_version": "architecture-plan/v1",
        "system": {
            "name": scenario["name"],
            "description": scenario["purpose"],
            "classification": "Synthetic, non-production example",
            "scope": "Illustrative owned applications",
        },
        "people": [
            {
                "name": "Customer",
                "description": "Submits requests",
                "evidence": "fictional brief",
            }
        ],
        "external_systems": [
            {
                "name": "Payment Provider",
                "description": "Authorizes payments",
                "evidence": "fictional brief",
            }
        ],
        "containers": [
            {
                "name": "API",
                "description": "Accepts customer requests",
                "technology": "Python HTTPS",
                "aws_service": "Amazon ECS",
                "evidence": "fictional brief",
                "components": [
                    {
                        "name": "Request Controller",
                        "description": "Validates and routes requests",
                        "evidence": "fictional brief",
                        "code": [
                            code("RequestHandler", "+handle(request): Response"),
                            code("RequestValidator", "+validate(request): bool"),
                        ],
                    },
                    {
                        "name": "Payment Adapter",
                        "description": "Calls payment provider",
                        "evidence": "fictional brief",
                        "code": [code("PaymentClient", "+authorize(order): Result")],
                    },
                ],
            },
            {
                "name": "Worker",
                "description": "Processes queued requests",
                "technology": "Go",
                "aws_service": "AWS Lambda",
                "evidence": "fictional brief",
                "components": [
                    {
                        "name": "Fulfillment",
                        "description": "Dispatches fulfillment work",
                        "evidence": "fictional brief",
                        "code": [code("FulfillmentJob", "+run(order): Result")],
                    }
                ],
            },
            {
                "name": "Order Queue",
                "description": "Buffers accepted work",
                "technology": "SQS",
                "aws_service": "Amazon SQS",
                "evidence": "fictional brief",
            },
            {
                "name": "Order Store",
                "description": "Persists request state",
                "technology": "DynamoDB",
                "aws_service": "Amazon DynamoDB",
                "evidence": "fictional brief",
            },
        ],
        "flows": [
            {
                "from": a,
                "to": b,
                "description": d,
                "technology": t,
                "evidence": "fictional brief",
                **({"order": n[0]} if n else {}),
            }
            for a, b, d, t, *n in [
                ("Customer", "RequestHandler", "Submits request", "HTTPS", 1),
                ("RequestHandler", "RequestValidator", "Validates input", "method"),
                ("RequestHandler", "PaymentClient", "Requests authorization", "method"),
                ("PaymentClient", "Payment Provider", "Authorizes payment", "HTTPS", 2),
                ("RequestHandler", "Order Queue", "Queues accepted work", "SQS", 3),
                ("Order Queue", "FulfillmentJob", "Delivers work", "event", 4),
                ("FulfillmentJob", "Order Store", "Stores result", "DynamoDB", 5),
            ]
        ],
        "assumptions": [
            "All architecture and deployment facts in this example are fictional."
        ],
        "gaps": [],
        "deployment": {
            "evidence": "fictional infrastructure listing",
            "nodes": [
                {
                    "name": "Example Account",
                    "type": "account",
                    "children": [
                        {
                            "name": "us-east-1",
                            "type": "region",
                            "children": [
                                {
                                    "name": "Application VPC",
                                    "type": "vpc",
                                    "infrastructure": [
                                        {
                                            "name": "Public Load Balancer",
                                            "role": "load-balancer",
                                            "aws_service": "Elastic Load Balancing",
                                        }
                                    ],
                                    "children": [
                                        {"name": "Private Subnet", "type": "subnet"}
                                    ],
                                }
                            ],
                        }
                    ],
                }
            ],
            "placements": [
                {
                    "element": name,
                    "node": "Private Subnet" if name == "API" else "us-east-1",
                }
                for name in ("API", "Worker", "Order Queue", "Order Store")
            ],
            "links": [
                {
                    "from": "Customer",
                    "to": "Public Load Balancer",
                    "description": "Submits request",
                    "technology": "HTTPS",
                },
                {
                    "from": "Public Load Balancer",
                    "to": "API",
                    "description": "Forwards requests",
                    "technology": "HTTPS",
                },
            ],
        },
    }
    return deepcopy(plan)


def example_model(index: int = 0) -> dict:
    return compile_plan(example_plan(index))[0]
