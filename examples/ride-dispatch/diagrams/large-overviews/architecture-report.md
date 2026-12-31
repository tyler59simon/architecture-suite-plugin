# RidePulse

Synthetic, non-production example

Illustrative owned services running on Google Cloud

## Evidence

- evidence-1: fictional brief
- evidence-2: fictional infrastructure listing

## Assumptions

- All architecture and deployment facts in this example are fictional.

## Gaps


## Elements

| Name | Type | Technology | Cloud service | Description | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| Auth Middleware | component |  |  | Authenticates callers and enforces quotas |  | evidence-1 |
| AuthMiddleware | code |  |  | Illustrative implementation |  | evidence-1 |
| Dispatch Service | container | Java on Cloud Run | Cloud Run | Matches riders with nearby drivers and prices fares |  | evidence-1 |
| Driver | person |  |  | Accepts offers and drives trips |  | evidence-1 |
| ETA Model | container | Vertex AI endpoint | Vertex AI | Arrival time predictions |  | evidence-1 |
| Event Bus | container | Pub/Sub | Pubsub | Carries trip and location events |  | evidence-1 |
| Fare Pricer | component |  |  | Quotes surge-aware fares |  | evidence-1 |
| FarePricer | code |  |  | Illustrative implementation |  | evidence-1 |
| Fleet Time Series | container | Bigtable | Bigtable | High-rate telemetry history |  | evidence-1 |
| Location Archive | container | Object storage | Cloud Storage | Daily telemetry snapshots |  | evidence-1 |
| Location Cache | container | Redis | Memorystore | Latest driver positions |  | evidence-1 |
| Location Ingest | container | Rust on Cloud Run | Cloud Run | Accepts driver GPS pings at high volume |  | evidence-1 |
| Maps Provider | external software system |  |  | Routing and geocoding |  | evidence-1 |
| Matching Engine | component |  |  | Scores candidate drivers |  | evidence-1 |
| MatchingEngine | code |  |  | Illustrative implementation |  | evidence-1 |
| Notification Worker | container | Node.js | Cloud Functions | Sends push and SMS alerts |  | evidence-1 |
| Operations Analyst | person |  |  | Monitors fleet health and demand |  | evidence-1 |
| Payment Gateway | external software system |  |  | Card authorization and capture |  | evidence-1 |
| RidePulse | software system |  |  | Real-time ride dispatch and fleet telemetry platform |  |  |
| Rider | person |  |  | Requests and takes trips |  | evidence-1 |
| Rider Gateway | container | Go gRPC and HTTPS | Google Kubernetes Engine | Terminates rider and driver mobile traffic |  | evidence-1 |
| SMS Gateway | external software system |  |  | Text message delivery |  | evidence-1 |
| Telemetry Lake | container | BigQuery | BigQuery | Analytics warehouse |  | evidence-1 |
| Trip Controller | component |  |  | Accepts trip requests and publishes events |  | evidence-1 |
| Trip Store | container | Spanner | Cloud Spanner | Transactional trip and account records |  | evidence-1 |
| TripController | code |  |  | Illustrative implementation |  | evidence-1 |

## Flows

| From | To | Description | Technology | Status | Evidence |
| --- | --- | --- | --- | --- | --- |
| AuthMiddleware | Trip Store | Verifies rider accounts | Spanner API |  | evidence-1 |
| FarePricer | Trip Store | 5. Records the assignment | Spanner API |  | evidence-1 |
| Event Bus | MatchingEngine | 3. Delivers trip events | push subscription |  | evidence-1 |
| MatchingEngine | Location Cache | 4. Finds nearby drivers | Redis |  | evidence-1 |
| MatchingEngine | ETA Model | Requests arrival estimates | HTTPS |  | evidence-1 |
| MatchingEngine | Maps Provider | Fetches road routes | HTTPS |  | evidence-1 |
| TripController | Event Bus | 2. Publishes trip requests | Pub/Sub |  | evidence-1 |
| TripController | Payment Gateway | Charges completed trips | HTTPS |  | evidence-1 |
| Matching Engine | Event Bus | 6. Publishes driver assignments | Pub/Sub |  | evidence-1 |
| Rider | Trip Controller | 1. Requests a trip | HTTPS |  | evidence-1 |
| Driver | Trip Controller | Accepts trip offers | gRPC |  | evidence-1 |
| Location Ingest | Location Cache | Updates driver position | Redis |  | evidence-1 |
| Location Ingest | Fleet Time Series | Appends telemetry samples | Bigtable API |  | evidence-1 |
| Location Ingest | Event Bus | Publishes location samples | Pub/Sub |  | evidence-1 |
| Event Bus | Notification Worker | 7. Delivers assignment events | event |  | evidence-1 |
| Notification Worker | SMS Gateway | 8. Alerts rider and driver | HTTPS |  | evidence-1 |
| Event Bus | Telemetry Lake | Streams events for analytics | BigQuery subscription |  | evidence-1 |
| Fleet Time Series | Location Archive | Exports daily snapshots | Dataflow template |  | evidence-1 |
| Driver | Location Ingest | Streams GPS pings | HTTPS |  | evidence-1 |
| Operations Analyst | Telemetry Lake | Runs fleet reports | SQL |  | evidence-1 |

## Layout verification

```json
{
  "ok": true,
  "diagrams": {
    "05-overview/overview-small-multiples": {
      "findings": [],
      "warnings": [
        {
          "code": "readability-text-too-small",
          "elements": [],
          "value": 9.7
        }
      ],
      "crossings": 3,
      "bends": 58,
      "detour_excess_max": 139,
      "label_reach_max": 553,
      "aspect_ratio": 1.324,
      "name_px_on_screen": 9.7,
      "score": 527.009320481778,
      "advisories": [
        "Dense view; split by scope or use small-multiples"
      ]
    },
    "05-overview/overview-complete": {
      "findings": [],
      "warnings": [],
      "crossings": 3,
      "bends": 32,
      "detour_excess_max": 88,
      "label_reach_max": 609,
      "aspect_ratio": 2.13,
      "name_px_on_screen": 10.9,
      "score": 398.12963891675025,
      "advisories": []
    }
  }
}
```
