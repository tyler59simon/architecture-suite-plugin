# Architecture plan

Drafted by bounded static analysis. Review candidate boundaries and gaps before publishing.

```yaml
schema_version: architecture-plan/v1
gcp_icon_style: auto
system:
  name: RidePulse
  description: Real-time ride dispatch and fleet telemetry platform
  classification: Synthetic, non-production example
  scope: Illustrative owned services running on Google Cloud
people:
- name: Rider
  description: Requests and takes trips
  evidence: fictional brief
- name: Driver
  description: Accepts offers and drives trips
  evidence: fictional brief
- name: Operations Analyst
  description: Monitors fleet health and demand
  evidence: fictional brief
external_systems:
- name: Maps Provider
  description: Routing and geocoding
  evidence: fictional brief
- name: Payment Gateway
  description: Card authorization and capture
  evidence: fictional brief
- name: SMS Gateway
  description: Text message delivery
  evidence: fictional brief
containers:
- name: Rider Gateway
  description: Terminates rider and driver mobile traffic
  technology: Go gRPC and HTTPS
  gcp_service: Google Kubernetes Engine
  evidence: fictional brief
  group: Trips
  components:
  - name: Auth Middleware
    description: Authenticates callers and enforces quotas
    evidence: fictional brief
    code:
    - name: AuthMiddleware
      description: Illustrative implementation
      kind: class
      members:
      - '+authenticate(token): Principal'
      evidence: fictional brief
  - name: Trip Controller
    description: Accepts trip requests and publishes events
    evidence: fictional brief
    code:
    - name: TripController
      description: Illustrative implementation
      kind: class
      members:
      - '+requestTrip(request): TripId'
      evidence: fictional brief
- name: Dispatch Service
  description: Matches riders with nearby drivers and prices fares
  technology: Java on Cloud Run
  gcp_service: Cloud Run
  evidence: fictional brief
  group: Driver matching
  components:
  - name: Matching Engine
    description: Scores candidate drivers
    evidence: fictional brief
    code:
    - name: MatchingEngine
      description: Illustrative implementation
      kind: class
      members:
      - '+match(trip): Assignment'
      evidence: fictional brief
  - name: Fare Pricer
    description: Quotes surge-aware fares
    evidence: fictional brief
    code:
    - name: FarePricer
      description: Illustrative implementation
      kind: class
      members:
      - '+quote(trip): Fare'
      evidence: fictional brief
- name: Location Ingest
  description: Accepts driver GPS pings at high volume
  technology: Rust on Cloud Run
  gcp_service: Cloud Run
  evidence: fictional brief
  group: Live locations
- name: Notification Worker
  description: Sends push and SMS alerts
  technology: Node.js
  gcp_service: Cloud Functions
  evidence: fictional brief
- name: Event Bus
  description: Carries trip and location events
  technology: Pub/Sub
  gcp_service: Pub/Sub
  evidence: fictional brief
  group: Driver matching
- name: Trip Store
  description: Transactional trip and account records
  technology: Spanner
  gcp_service: Cloud Spanner
  evidence: fictional brief
  group: Trips
- name: Location Cache
  description: Latest driver positions
  technology: Redis
  gcp_service: Memorystore
  evidence: fictional brief
  group: Live locations
- name: Fleet Time Series
  description: High-rate telemetry history
  technology: Bigtable
  gcp_service: Bigtable
  evidence: fictional brief
  group: Fleet analytics
- name: Telemetry Lake
  description: Analytics warehouse
  technology: BigQuery
  gcp_service: BigQuery
  evidence: fictional brief
  group: Fleet analytics
- name: Location Archive
  description: Daily telemetry snapshots
  technology: Object storage
  gcp_service: Cloud Storage
  evidence: fictional brief
  group: Fleet analytics
- name: ETA Model
  description: Arrival time predictions
  technology: Vertex AI endpoint
  gcp_service: Vertex AI
  evidence: fictional brief
  group: Driver matching
flows:
- from: Rider
  to: Trip Controller
  description: Requests a trip
  technology: HTTPS
  evidence: fictional brief
  order: 1
- from: Driver
  to: Trip Controller
  description: Accepts trip offers
  technology: gRPC
  evidence: fictional brief
- from: Driver
  to: Location Ingest
  description: Streams GPS pings
  technology: HTTPS
  evidence: fictional brief
- from: Operations Analyst
  to: Telemetry Lake
  description: Runs fleet reports
  technology: SQL
  evidence: fictional brief
- from: AuthMiddleware
  to: Trip Store
  description: Verifies rider accounts
  technology: Spanner API
  evidence: fictional brief
- from: TripController
  to: Event Bus
  description: Publishes trip requests
  technology: Pub/Sub
  evidence: fictional brief
  order: 2
- from: TripController
  to: Payment Gateway
  description: Charges completed trips
  technology: HTTPS
  evidence: fictional brief
- from: Event Bus
  to: MatchingEngine
  description: Delivers trip events
  technology: push subscription
  evidence: fictional brief
  order: 3
- from: MatchingEngine
  to: Location Cache
  description: Finds nearby drivers
  technology: Redis
  evidence: fictional brief
  order: 4
- from: MatchingEngine
  to: ETA Model
  description: Requests arrival estimates
  technology: HTTPS
  evidence: fictional brief
- from: MatchingEngine
  to: Maps Provider
  description: Fetches road routes
  technology: HTTPS
  evidence: fictional brief
- from: FarePricer
  to: Trip Store
  description: Records the assignment
  technology: Spanner API
  evidence: fictional brief
  order: 5
- from: Matching Engine
  to: Event Bus
  description: Publishes driver assignments
  technology: Pub/Sub
  evidence: fictional brief
  order: 6
- from: Location Ingest
  to: Location Cache
  description: Updates driver position
  technology: Redis
  evidence: fictional brief
- from: Location Ingest
  to: Fleet Time Series
  description: Appends telemetry samples
  technology: Bigtable API
  evidence: fictional brief
- from: Location Ingest
  to: Event Bus
  description: Publishes location samples
  technology: Pub/Sub
  evidence: fictional brief
- from: Event Bus
  to: Notification Worker
  description: Delivers assignment events
  technology: event
  evidence: fictional brief
  order: 7
- from: Notification Worker
  to: SMS Gateway
  description: Alerts rider and driver
  technology: HTTPS
  evidence: fictional brief
  order: 8
- from: Event Bus
  to: Telemetry Lake
  description: Streams events for analytics
  technology: BigQuery subscription
  evidence: fictional brief
- from: Fleet Time Series
  to: Location Archive
  description: Exports daily snapshots
  technology: Dataflow template
  evidence: fictional brief
assumptions:
- All architecture and deployment facts in this example are fictional.
gaps: []
deployment:
  provider: gcp
  evidence: fictional infrastructure listing
  nodes:
  - name: Example Organization
    type: organization
    children:
    - name: ridepulse-prod
      type: project
      infrastructure:
      - name: Global external load balancer
        role: load-balancer
        gcp_service: Cloud Load Balancing
      children:
      - name: us-central1
        type: region
        children:
        - name: ridepulse-vpc
          type: vpc
          children:
          - name: app-subnet
            type: subnet
          - name: data-subnet
            type: subnet
  placements:
  - element: Rider Gateway
    node: app-subnet
  - element: Dispatch Service
    node: us-central1
  - element: Location Ingest
    node: us-central1
  - element: Notification Worker
    node: us-central1
  - element: ETA Model
    node: us-central1
  - element: Location Cache
    node: data-subnet
  - element: Event Bus
    node: ridepulse-prod
  - element: Trip Store
    node: ridepulse-prod
  - element: Fleet Time Series
    node: ridepulse-prod
  - element: Telemetry Lake
    node: ridepulse-prod
  - element: Location Archive
    node: ridepulse-prod
  links:
  - from: Rider
    to: Global external load balancer
    description: Requests a trip
    technology: HTTPS
  - from: Driver
    to: Global external load balancer
    description: Accepts offers, streams GPS pings
    technology: gRPC, HTTPS
  - from: Global external load balancer
    to: Rider Gateway
    description: Forwards app traffic
    technology: HTTPS, gRPC
  - from: Global external load balancer
    to: Location Ingest
    description: Forwards GPS pings
    technology: HTTPS
```
