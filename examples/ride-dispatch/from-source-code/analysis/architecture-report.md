# Ridepulse Repo

Inherited from source repository

Repository boundary; runtime ownership unconfirmed

## Evidence

- evidence-1: dispatch/pyproject.toml:1 — [project]
- evidence-10: notifier/main.go:1 — package main
- evidence-11: notifier/main.go:6 — func main() {
- evidence-12: infra/main.tf:39 — resource "google_storage_bucket" "archive" {
- evidence-13: infra/main.tf:7 — resource "google_cloud_run_v2_service" "dispatch" {
- evidence-14: infra/main.tf:12 — resource "google_cloud_run_v2_service" "ingest" {
- evidence-15: infra/main.tf:17 — resource "google_pubsub_topic" "events" {
- evidence-16: infra/main.tf:21 — resource "google_spanner_instance" "trips" {
- evidence-17: infra/main.tf:35 — resource "google_bigquery_dataset" "lake" {
- evidence-18: infra/main.tf:31 — resource "google_bigtable_instance" "telemetry" {
- evidence-19: infra/main.tf:2 — resource "google_container_cluster" "gateway" {
- evidence-2: dispatch/dispatch/__init__.py:1
- evidence-20: infra/main.tf:26 — resource "google_redis_instance" "locations" {
- evidence-21: dispatch/dispatch/matching.py:4 — from dispatch import pricing
- evidence-3: dispatch/dispatch/matching.py:1 — """Scores candidate drivers for a trip."""
- evidence-4: dispatch/dispatch/matching.py:7 — class MatchingEngine:
- evidence-5: dispatch/dispatch/pricing.py:1 — """Quotes surge-aware fares."""
- evidence-6: dispatch/dispatch/pricing.py:5 — class FarePricer:
- evidence-7: ingest/package.json:1 — { "name": "ridepulse-ingest", "version": "0.1.0" }
- evidence-8: ingest/handler.js:1 — // Accepts driver GPS pings and appends them to Bigtable.
- evidence-9: notifier/go.mod:1 — module example.invalid/ridepulse/notifier

## Assumptions

- Manifest roots are candidate runtime containers; confirm independent deployability and ownership.

## Gaps

- GCP project, region, VPC, zone, subnet and placements require explicit evidence; none invented.
- Static analysis does not establish users, runtime call graphs, or deployment placement.
- dispatch/dispatch/matching.py:2: SDK usage of GCP-Legacy-pubsub; deployment and call semantics unconfirmed.
- dispatch/dispatch/pricing.py:2: SDK usage of GCP-Cloud-Spanner; deployment and call semantics unconfirmed.
- ingest/handler.js:2: SDK usage of GCP-Legacy-bigtable; deployment and call semantics unconfirmed.

## Elements

| Name | Type | Technology | Cloud service | Description | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| archive | container |  | Cloud Storage | Infrastructure resource declaration; runtime ownership requires review | inferred | evidence-12 |
| dispatch | container | Python |  | Candidate Python application from dispatch/pyproject.toml | inferred | evidence-1 |
| dispatch (Cloud Run) | container |  | Cloud Run | Infrastructure resource declaration; runtime ownership requires review | inferred | evidence-13 |
| events | container |  | Pubsub | Infrastructure resource declaration; runtime ownership requires review | inferred | evidence-15 |
| FarePricer | code |  |  | Declared class FarePricer | observed | evidence-6 |
| gateway | container |  | Google Kubernetes Engine | Infrastructure resource declaration; runtime ownership requires review | inferred | evidence-19 |
| handler.js | component | Node |  | Source module ingest/handler.js; responsibility requires review | inferred | evidence-8 |
| ingest | container | Node |  | Candidate Node application from ingest/package.json | inferred | evidence-7 |
| ingest (Cloud Run) | container |  | Cloud Run | Infrastructure resource declaration; runtime ownership requires review | inferred | evidence-14 |
| __init__.py | component | Python |  | Source module dispatch/dispatch/__init__.py; responsibility requires review | inferred | evidence-2 |
| lake | container |  | BigQuery | Infrastructure resource declaration; runtime ownership requires review | inferred | evidence-17 |
| locations | container |  | Memorystore | Infrastructure resource declaration; runtime ownership requires review | inferred | evidence-20 |
| main | code |  |  | Declared function main | observed | evidence-11 |
| main.go | component | Go |  | Source module notifier/main.go; responsibility requires review | inferred | evidence-10 |
| matching.py | component | Python |  | Source module dispatch/dispatch/matching.py; responsibility requires review | inferred | evidence-3 |
| MatchingEngine | code |  |  | Declared class MatchingEngine | observed | evidence-4 |
| notifier | container | Go |  | Candidate Go application from notifier/go.mod | inferred | evidence-9 |
| pricing.py | component | Python |  | Source module dispatch/dispatch/pricing.py; responsibility requires review | inferred | evidence-5 |
| Ridepulse Repo | software system |  |  | Source repository under static analysis |  |  |
| telemetry | container |  | Bigtable | Infrastructure resource declaration; runtime ownership requires review | inferred | evidence-18 |
| trips | container |  | Cloud Spanner | Infrastructure resource declaration; runtime ownership requires review | inferred | evidence-16 |

## Flows

| From | To | Description | Technology | Status | Evidence |
| --- | --- | --- | --- | --- | --- |
| matching.py | pricing.py | Imports source module | static dependency | inferred | evidence-21 |

## Product logos

- "Python" and the Python logos are trademarks or registered trademarks of the Python Software Foundation.

## Claim status

- observed: 3 elements, 0 relationships (counted per view; a flow can appear at several levels)
- inferred: 17 elements, 1 relationships (counted per view; a flow can appear at several levels)
- not stated: 1 elements, 0 relationships (counted per view; a flow can appear at several levels)

## Layout verification

```json
{
  "ok": true,
  "diagrams": {
    "01-system-context/system-context": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 2.185,
      "name_px_on_screen": 16,
      "score": 2.185430463576159,
      "advisories": []
    },
    "02-containers/containers": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.031,
      "name_px_on_screen": 16,
      "score": 1.03125,
      "advisories": []
    },
    "03-components/component-dispatch": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 33,
      "aspect_ratio": 1.387,
      "name_px_on_screen": 16,
      "score": 1.3865546218487395,
      "advisories": []
    },
    "03-components/component-ingest": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.864,
      "name_px_on_screen": 16,
      "score": 1.8644067796610169,
      "advisories": []
    },
    "03-components/component-notifier": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.864,
      "name_px_on_screen": 16,
      "score": 1.8644067796610169,
      "advisories": []
    },
    "04-code/code-main-go": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.579,
      "name_px_on_screen": 16,
      "score": 1.5789473684210527,
      "advisories": []
    },
    "04-code/code-matching-py": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.65,
      "name_px_on_screen": 16,
      "score": 1.65,
      "advisories": []
    },
    "04-code/code-pricing-py": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.65,
      "name_px_on_screen": 16,
      "score": 1.65,
      "advisories": []
    },
    "05-overview/overview-progressive": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 98,
      "aspect_ratio": 1.197,
      "name_px_on_screen": 16,
      "score": 1.196911196911197,
      "advisories": []
    }
  }
}
```
