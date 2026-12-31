# Architecture plan

Drafted by bounded static analysis. Review candidate boundaries and gaps before publishing.

```yaml
schema_version: architecture-plan/v1
system:
  name: PayStream
  description: 'Online payments platform: checkout, card processing, ledger and payouts'
  classification: Synthetic, non-production example
  scope: Illustrative owned services running on Google Cloud
people:
- name: Shopper
  description: Pays for orders at merchant checkouts
  evidence: fictional brief
- name: Merchant
  description: Accepts payments and receives payouts
  evidence: fictional brief
- name: Risk Analyst
  description: Reviews flagged payments and fraud rules
  evidence: fictional brief
- name: Finance Operations
  description: Reconciles settlements and payouts
  evidence: fictional brief
triggers:
- name: Daily settlement run
  kind: schedule
  description: Starts after the card networks close the day
  evidence: fictional brief
external_systems:
- name: Acquirer Processor
  kind: vendor
  description: Card authorization, capture and settlement
  evidence: fictional brief
- name: 3-D Secure Directory Server
  kind: vendor
  description: Card network cardholder authentication
  evidence: fictional brief
- name: Bank Payout Rail
  kind: partner
  description: Bank transfers for merchant payouts
  evidence: fictional brief
- name: Merchant Webhook Endpoint
  description: Merchant back-end that calls the API and receives events
  evidence: fictional brief
containers:
- name: Checkout Web SDK
  description: Hosted payment fields embedded in merchant checkout pages
  technology: TypeScript in the shopper's browser
  evidence: fictional brief
  group: Checkout
- name: Merchant Dashboard
  description: Payments, refunds, disputes and payouts for merchants
  technology: React single-page app
  evidence: fictional brief
  group: Merchant tools
  gcp_service: Cloud CDN
- name: Payments API
  description: Public REST API for payment intents, captures and refunds
  technology: Go
  evidence: fictional brief
  group: Payment processing
  gcp_service: Cloud Run
  components:
  - name: Merchant Authenticator
    description: Validates secret API keys and scopes
    technology: Go
    evidence: fictional brief
    code:
    - name: ApiKeyAuthenticator
      description: Illustrative implementation
      kind: class
      members:
      - '+authenticate(apiKey): Merchant'
      - +requireScope(merchant, scope)
      evidence: fictional brief
  - name: Idempotency Guard
    description: Makes retried requests return the original result
    technology: Go
    evidence: fictional brief
    code:
    - name: IdempotencyGuard
      description: Illustrative implementation
      kind: class
      members:
      - '+reserve(key, requestHash): Reservation'
      - +complete(key, response)
      evidence: fictional brief
  - name: Payment Intents Controller
    description: Creates and confirms payment intents
    technology: Go
    evidence: fictional brief
    code:
    - name: PaymentIntentController
      description: Illustrative implementation
      kind: class
      members:
      - '+create(request): PaymentIntent'
      - '+confirm(id, cardToken): PaymentIntent'
      - '+refund(id, amount): Refund'
      evidence: fictional brief
- name: Card Vault
  description: Tokenizes card numbers inside the cardholder data environment
  technology: Rust
  evidence: fictional brief
  group: Checkout
  gcp_service: Google Kubernetes Engine
  components:
  - name: Card Tokenizer
    description: Swaps card numbers for single-purpose tokens
    technology: Rust
    evidence: fictional brief
    code:
    - name: CardTokenizer
      description: Illustrative implementation
      kind: class
      members:
      - '+tokenize(pan, expiry): CardToken'
      - '+detokenize(token): CardData'
      evidence: fictional brief
  - name: Envelope Encryptor
    description: Encrypts card data with per-record data keys
    technology: Rust
    evidence: fictional brief
    code:
    - name: EnvelopeEncryptor
      description: Illustrative implementation
      kind: class
      members:
      - '+encrypt(plaintext, keyId): Ciphertext'
      - '+decrypt(ciphertext): Bytes'
      evidence: fictional brief
- name: Payment Orchestrator
  description: Drives each payment through authorization, capture and refund
  technology: Java
  evidence: fictional brief
  group: Payment processing
  gcp_service: Google Kubernetes Engine
  components:
  - name: Payment State Machine
    description: Owns payment state transitions and retries
    technology: Java
    evidence: fictional brief
    code:
    - name: PaymentStateMachine
      description: Illustrative implementation
      kind: class
      members:
      - '+authorize(payment): Authorization'
      - '+capture(payment, amount): Capture'
      - '+refund(payment, amount): Refund'
      evidence: fictional brief
    - name: PaymentState
      description: Illustrative implementation
      kind: interface
      members:
      - '+next(event): PaymentState'
      evidence: fictional brief
  - name: Acquirer Router
    description: Chooses the acquiring connection by card and region
    technology: Java
    evidence: fictional brief
    code:
    - name: AcquirerRouter
      description: Illustrative implementation
      kind: class
      members:
      - '+route(payment): AcquirerConnection'
      evidence: fictional brief
  - name: 3DS Handler
    description: Runs 3-D Secure cardholder authentication
    technology: Java
    evidence: fictional brief
    code:
    - name: ThreeDSecureClient
      description: Illustrative implementation
      kind: class
      members:
      - '+authenticate(payment): AuthenticationResult'
      evidence: fictional brief
- name: Fraud Scoring
  description: Scores each payment for fraud risk before authorization
  technology: Python ML model
  evidence: fictional brief
  group: Payment processing
  gcp_service: Vertex AI
  components:
  - name: Risk Scorer
    description: Returns a risk score from the hosted model
    technology: Python
    evidence: fictional brief
    code:
    - name: RiskScorer
      description: Illustrative implementation
      kind: class
      members:
      - '+score(payment): RiskScore'
      evidence: fictional brief
  - name: Rules Engine
    description: Applies merchant and platform block rules
    technology: Python
    evidence: fictional brief
    code:
    - name: RuleSet
      description: Illustrative implementation
      kind: class
      members:
      - '+evaluate(payment, score): Decision'
      evidence: fictional brief
- name: Ledger Service
  description: Double-entry ledger of balances, fees and payouts
  technology: Kotlin
  evidence: fictional brief
  group: Ledger and reports
  gcp_service: Cloud Run
  components:
  - name: Journal Writer
    description: Posts balanced journal entries for money movements
    technology: Kotlin
    evidence: fictional brief
    code:
    - name: JournalWriter
      description: Illustrative implementation
      kind: class
      members:
      - '+post(entries): JournalId'
      evidence: fictional brief
  - name: Balance Calculator
    description: Computes available and pending merchant balances
    technology: Kotlin
    evidence: fictional brief
    code:
    - name: BalanceCalculator
      description: Illustrative implementation
      kind: class
      members:
      - '+balance(merchantId, currency): Balance'
      evidence: fictional brief
- name: Webhook Dispatcher
  description: Signs and delivers payment events to merchants, with retries
  technology: Node.js
  evidence: fictional brief
  group: Merchant tools
  gcp_service: Cloud Functions
- name: Settlement Worker
  description: Reconciles acquirer settlement files and initiates payouts
  technology: Python batch jobs
  evidence: fictional brief
  group: Payouts
  gcp_service: Batch
- name: Payments Database
  description: Payment intents, merchants and API keys
  technology: PostgreSQL
  evidence: fictional brief
  group: Payment processing
  gcp_service: Cloud SQL
- name: Ledger Store
  description: Strongly consistent journal and balance records
  technology: Distributed SQL
  evidence: fictional brief
  group: Ledger and reports
  gcp_service: Cloud Spanner
- name: Idempotency Cache
  description: Short-lived idempotency keys and responses
  technology: Redis
  evidence: fictional brief
  group: Payment processing
  gcp_service: Memorystore
- name: Payment Event Stream
  description: Ordered payment lifecycle events
  technology: Event bus
  evidence: fictional brief
  group: Merchant tools
  gcp_service: Pub/Sub
- name: Vault Key Store
  description: Key-encryption keys for the card vault
  technology: Managed KMS
  evidence: fictional brief
  group: Checkout
  gcp_service: Key Management Service
- name: Reporting Warehouse
  description: Reconciliation and finance analytics
  technology: Columnar warehouse
  evidence: fictional brief
  group: Ledger and reports
  gcp_service: BigQuery
- name: Settlement Archive
  description: Raw acquirer settlement files
  technology: Object storage
  evidence: fictional brief
  group: Payouts
  gcp_service: Cloud Storage
flows:
- from: Shopper
  to: Checkout Web SDK
  description: Enters card details
  technology: HTTPS
  evidence: fictional brief
  order: 1
- from: Checkout Web SDK
  to: Card Tokenizer
  description: Exchanges the card for a token
  technology: HTTPS
  evidence: fictional brief
  order: 2
- from: Checkout Web SDK
  to: Payment Intents Controller
  description: Confirms the payment
  technology: HTTPS
  evidence: fictional brief
  order: 3
- from: Merchant
  to: Merchant Dashboard
  description: Reviews payments and payouts
  technology: HTTPS
  evidence: fictional brief
- from: Merchant Dashboard
  to: Payment Intents Controller
  description: Lists and refunds payments
  technology: HTTPS
  evidence: fictional brief
- from: Merchant Webhook Endpoint
  to: Merchant Authenticator
  description: Calls the API
  technology: HTTPS
  evidence: fictional brief
- from: Merchant Authenticator
  to: Payments Database
  description: Checks API keys
  technology: SQL
  evidence: fictional brief
- from: Payment Intents Controller
  to: Idempotency Guard
  description: Reserves the idempotency key
  technology: in-process
  evidence: fictional brief
- from: Idempotency Guard
  to: Idempotency Cache
  description: Stores request keys
  technology: Redis
  evidence: fictional brief
- from: Payment Intents Controller
  to: Payments Database
  description: Saves payments
  technology: SQL
  evidence: fictional brief
- from: Payment Intents Controller
  to: Payment State Machine
  description: Starts authorization
  technology: gRPC
  evidence: fictional brief
  order: 4
- from: Payment State Machine
  to: Risk Scorer
  description: Requests a fraud score
  technology: gRPC
  evidence: fictional brief
  order: 5
- from: PaymentStateMachine
  to: PaymentState
  description: Delegates each state change
  technology: in-process
  evidence: fictional brief
- from: Risk Scorer
  to: Rules Engine
  description: Applies block and review rules
  technology: in-process
  evidence: fictional brief
- from: Risk Analyst
  to: Rules Engine
  description: Tunes the fraud rules
  technology: HTTPS
  evidence: fictional brief
- from: Payment State Machine
  to: 3DS Handler
  description: Requests cardholder authentication
  technology: in-process
  evidence: fictional brief
- from: 3DS Handler
  to: 3-D Secure Directory Server
  description: Authenticates the cardholder
  technology: EMV 3DS over HTTPS
  evidence: fictional brief
- from: Payment State Machine
  to: Acquirer Router
  description: Sends authorization and capture
  technology: in-process
  evidence: fictional brief
- from: Acquirer Router
  to: Card Tokenizer
  description: Reads the card number
  technology: mTLS
  evidence: fictional brief
- from: Acquirer Router
  to: Acquirer Processor
  description: Authorizes and captures
  technology: ISO 8583 over TLS
  evidence: fictional brief
  order: 6
- from: Card Tokenizer
  to: Envelope Encryptor
  description: Encrypts card records
  technology: in-process
  evidence: fictional brief
- from: Envelope Encryptor
  to: Vault Key Store
  description: Wraps data keys
  technology: KMS API
  evidence: fictional brief
- from: Payment State Machine
  to: Payment Event Stream
  description: Publishes payment events
  technology: events
  evidence: fictional brief
  order: 7
- from: Payment Event Stream
  to: Journal Writer
  description: Delivers payment events
  technology: events
  evidence: fictional brief
- from: Journal Writer
  to: Ledger Store
  description: Posts journal entries
  technology: SQL
  evidence: fictional brief
- from: Journal Writer
  to: Reporting Warehouse
  description: Streams journal entries
  technology: batch export
  evidence: fictional brief
- from: Payment Event Stream
  to: Webhook Dispatcher
  description: Delivers merchant events
  technology: events
  evidence: fictional brief
  order: 8
- from: Webhook Dispatcher
  to: Merchant Webhook Endpoint
  description: Delivers signed webhooks
  technology: HTTPS
  evidence: fictional brief
  order: 9
- from: Daily settlement run
  to: Settlement Worker
  description: Starts settlement
  technology: schedule
  evidence: fictional brief
- from: Settlement Worker
  to: Acquirer Processor
  description: Downloads settlement files
  technology: SFTP
  evidence: fictional brief
- from: Settlement Worker
  to: Settlement Archive
  description: Archives settlement files
  technology: object API
  evidence: fictional brief
- from: Settlement Worker
  to: Balance Calculator
  description: Reconciles balances
  technology: gRPC
  evidence: fictional brief
- from: Settlement Worker
  to: Bank Payout Rail
  description: Starts payouts
  technology: ISO 20022
  evidence: fictional brief
- from: Finance Operations
  to: Reporting Warehouse
  description: Runs payout reports
  technology: SQL
  evidence: fictional brief
assumptions:
- All architecture and deployment facts in this example are fictional.
gaps: []
deployment:
  evidence: fictional infrastructure listing
  environments:
  - name: Production
    id: production
    nodes:
    - id: paystream-prod
      name: paystream-prod
      type: project
      provider: gcp
      infrastructure:
      - name: Cloud DNS
        role: dns
        gcp_service: Cloud DNS
      - name: Cloud CDN
        role: cdn
        gcp_service: Cloud CDN
      - name: Cloud Armor
        role: waf
        gcp_service: Cloud Armor
      - name: Global external load balancer
        role: load-balancer
        gcp_service: Cloud Load Balancing
      children:
      - id: primary-region
        name: europe-west1
        type: region
      - id: payments-vpc
        name: payments-vpc
        type: vpc
        children:
        - id: app-subnet
          name: app-subnet (europe-west1)
          type: subnet
          children:
          - id: orchestrator-cluster
            name: orchestrator-cluster
            type: cluster
        - id: cde-subnet
          name: cde-subnet (europe-west1, cardholder data)
          type: subnet
          children:
          - id: vault-cluster
            name: vault-cluster
            type: cluster
    - id: shopper-browser
      name: Shopper browser
      type: device
      children:
      - id: browser-runtime
        name: Web browser
        type: execution-environment
    placements:
    - element: Checkout Web SDK
      node: browser-runtime
    - element: Merchant Dashboard
      node: paystream-prod
    - element: Payments API
      node: primary-region
      groups:
      - europe-west1
    - element: Ledger Service
      node: primary-region
      groups:
      - europe-west1
    - element: Payments Database
      node: primary-region
      groups:
      - europe-west1
    - element: Idempotency Cache
      node: primary-region
      groups:
      - europe-west1
    - element: Payment Orchestrator
      node: orchestrator-cluster
      groups:
      - europe-west1
    - element: Card Vault
      node: vault-cluster
      groups:
      - europe-west1
    - element: Fraud Scoring
      node: primary-region
      groups:
      - europe-west1
    - element: Webhook Dispatcher
      node: primary-region
      groups:
      - europe-west1
    - element: Settlement Worker
      node: primary-region
      groups:
      - europe-west1
    - element: Payment Event Stream
      node: primary-region
      groups:
      - europe-west1
    - element: Vault Key Store
      node: primary-region
      groups:
      - europe-west1
    - element: Settlement Archive
      node: primary-region
      groups:
      - europe-west1
    - element: Ledger Store
      node: primary-region
      groups:
      - europe-west1
    - element: Reporting Warehouse
      node: primary-region
      groups:
      - europe-west1
    links:
    - from: Cloud DNS
      to: Cloud CDN
      description: Resolves pay.paystream.example
      technology: DNS
    - from: Checkout Web SDK
      to: Cloud CDN
      description: Sends payments
      technology: HTTPS
    - from: Merchant
      to: Cloud CDN
      description: Opens the dashboard
      technology: HTTPS
    - from: Merchant Webhook Endpoint
      to: Cloud CDN
      description: Calls the API
      technology: HTTPS
    - from: Cloud CDN
      to: Merchant Dashboard
      description: Serves the dashboard app
      technology: HTTPS
    - from: Merchant Dashboard
      to: Cloud CDN
      description: Calls the API
      technology: HTTPS
    - from: Cloud CDN
      to: Cloud Armor
      description: Forwards API traffic
      technology: HTTPS
    - from: Cloud Armor
      to: Global external load balancer
      description: Passes allowed requests
      technology: HTTPS
    - from: Global external load balancer
      to: Payments API
      description: Forwards API requests
      technology: HTTPS
    - from: Global external load balancer
      to: Card Vault
      description: Forwards tokenization requests
      technology: HTTPS
  - name: DR
    id: dr
    nodes:
    - id: paystream-dr
      name: paystream-dr
      type: project
      provider: gcp
      children:
      - id: dr-region
        name: europe-west4
        type: region
    placements:
    - element: Payments API
      node: dr-region
    - element: Payments Database
      node: dr-region
gcp_icon_style: auto
```
