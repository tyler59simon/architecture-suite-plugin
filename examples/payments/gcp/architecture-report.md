# PayStream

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
| 3-D Secure Directory Server | external software system (vendor) |  |  | Card network cardholder authentication |  | evidence-1 |
| 3DS Handler | component | Java |  | Runs 3-D Secure cardholder authentication |  | evidence-1 |
| Acquirer Processor | external software system (vendor) |  |  | Card authorization, capture and settlement |  | evidence-1 |
| Acquirer Router | component | Java |  | Chooses the acquiring connection by card and region |  | evidence-1 |
| AcquirerRouter | code |  |  | Illustrative implementation |  | evidence-1 |
| ApiKeyAuthenticator | code |  |  | Illustrative implementation |  | evidence-1 |
| Balance Calculator | component | Kotlin |  | Computes available and pending merchant balances |  | evidence-1 |
| BalanceCalculator | code |  |  | Illustrative implementation |  | evidence-1 |
| Bank Payout Rail | external software system (partner) |  |  | Bank transfers for merchant payouts |  | evidence-1 |
| Card Tokenizer | component | Rust |  | Swaps card numbers for single-purpose tokens |  | evidence-1 |
| Card Vault | container | Rust | Google Kubernetes Engine | Tokenizes card numbers inside the cardholder data environment |  | evidence-1 |
| CardTokenizer | code |  |  | Illustrative implementation |  | evidence-1 |
| Checkout Web SDK | container | TypeScript in the shopper's browser |  | Hosted payment fields embedded in merchant checkout pages |  | evidence-1 |
| Daily settlement run | trigger |  |  | Starts after the card networks close the day |  | evidence-1 |
| Envelope Encryptor | component | Rust |  | Encrypts card data with per-record data keys |  | evidence-1 |
| EnvelopeEncryptor | code |  |  | Illustrative implementation |  | evidence-1 |
| Finance Operations | person |  |  | Reconciles settlements and payouts |  | evidence-1 |
| Fraud Scoring | container | Python ML model | Vertex AI | Scores each payment for fraud risk before authorization |  | evidence-1 |
| Idempotency Cache | container | Redis | Memorystore | Short-lived idempotency keys and responses |  | evidence-1 |
| Idempotency Guard | component | Go |  | Makes retried requests return the original result |  | evidence-1 |
| IdempotencyGuard | code |  |  | Illustrative implementation |  | evidence-1 |
| Journal Writer | component | Kotlin |  | Posts balanced journal entries for money movements |  | evidence-1 |
| JournalWriter | code |  |  | Illustrative implementation |  | evidence-1 |
| Ledger Service | container | Kotlin | Cloud Run | Double-entry ledger of balances, fees and payouts |  | evidence-1 |
| Ledger Store | container | Distributed SQL | Cloud Spanner | Strongly consistent journal and balance records |  | evidence-1 |
| Merchant | person |  |  | Accepts payments and receives payouts |  | evidence-1 |
| Merchant Authenticator | component | Go |  | Validates secret API keys and scopes |  | evidence-1 |
| Merchant Dashboard | container | React single-page app | Cloud Cdn | Payments, refunds, disputes and payouts for merchants |  | evidence-1 |
| Merchant Webhook Endpoint | external software system |  |  | Merchant back-end that calls the API and receives events |  | evidence-1 |
| Payment Event Stream | container | Event bus | Pubsub | Ordered payment lifecycle events |  | evidence-1 |
| Payment Intents Controller | component | Go |  | Creates and confirms payment intents |  | evidence-1 |
| Payment Orchestrator | container | Java | Google Kubernetes Engine | Drives each payment through authorization, capture and refund |  | evidence-1 |
| Payment State Machine | component | Java |  | Owns payment state transitions and retries |  | evidence-1 |
| PaymentIntentController | code |  |  | Illustrative implementation |  | evidence-1 |
| Payments API | container | Go | Cloud Run | Public REST API for payment intents, captures and refunds |  | evidence-1 |
| Payments Database | container | PostgreSQL | Cloud SQL | Payment intents, merchants and API keys |  | evidence-1 |
| PaymentState | code |  |  | Illustrative implementation |  | evidence-1 |
| PaymentStateMachine | code |  |  | Illustrative implementation |  | evidence-1 |
| PayStream | software system |  |  | Online payments platform: checkout, card processing, ledger and payouts |  |  |
| Reporting Warehouse | container | Columnar warehouse | BigQuery | Reconciliation and finance analytics |  | evidence-1 |
| Risk Analyst | person |  |  | Reviews flagged payments and fraud rules |  | evidence-1 |
| Risk Scorer | component | Python |  | Returns a risk score from the hosted model |  | evidence-1 |
| RiskScorer | code |  |  | Illustrative implementation |  | evidence-1 |
| Rules Engine | component | Python |  | Applies merchant and platform block rules |  | evidence-1 |
| RuleSet | code |  |  | Illustrative implementation |  | evidence-1 |
| Settlement Archive | container | Object storage | Cloud Storage | Raw acquirer settlement files |  | evidence-1 |
| Settlement Worker | container | Python batch jobs | Batch | Reconciles acquirer settlement files and initiates payouts |  | evidence-1 |
| Shopper | person |  |  | Pays for orders at merchant checkouts |  | evidence-1 |
| ThreeDSecureClient | code |  |  | Illustrative implementation |  | evidence-1 |
| Vault Key Store | container | Managed KMS | Key Management Service | Key-encryption keys for the card vault |  | evidence-1 |
| Webhook Dispatcher | container | Node.js | Cloud Functions | Signs and delivers payment events to merchants, with retries |  | evidence-1 |

## Flows

| From | To | Description | Technology | Status | Evidence |
| --- | --- | --- | --- | --- | --- |
| PaymentStateMachine | PaymentState | Delegates each state change | in-process |  | evidence-1 |
| Checkout Web SDK | Card Tokenizer | 2. Exchanges the card for a token | HTTPS |  | evidence-1 |
| Payment Orchestrator | Card Tokenizer | Reads the card number | mTLS |  | evidence-1 |
| Card Tokenizer | Envelope Encryptor | Encrypts card records | in-process |  | evidence-1 |
| Envelope Encryptor | Vault Key Store | Wraps data keys | KMS API |  | evidence-1 |
| Payment Orchestrator | Risk Scorer | 5. Requests a fraud score | gRPC |  | evidence-1 |
| Risk Scorer | Rules Engine | Applies block and review rules | in-process |  | evidence-1 |
| Risk Analyst | Rules Engine | Tunes the fraud rules | HTTPS |  | evidence-1 |
| Payment Event Stream | Journal Writer | Delivers payment events | events |  | evidence-1 |
| Journal Writer | Ledger Store | Posts journal entries | SQL |  | evidence-1 |
| Journal Writer | Reporting Warehouse | Streams journal entries | batch export |  | evidence-1 |
| Settlement Worker | Balance Calculator | Reconciles balances | gRPC |  | evidence-1 |
| Payments API | Payment State Machine | 4. Starts authorization | gRPC |  | evidence-1 |
| Payment State Machine | 3DS Handler | Requests cardholder authentication | in-process |  | evidence-1 |
| 3DS Handler | 3-D Secure Directory Server | Authenticates the cardholder | EMV 3DS over HTTPS |  | evidence-1 |
| Payment State Machine | Acquirer Router | Sends authorization and capture | in-process |  | evidence-1 |
| Acquirer Router | Acquirer Processor | 6. Authorizes and captures | ISO 8583 over TLS |  | evidence-1 |
| Payment State Machine | Payment Event Stream | 7. Publishes payment events | events |  | evidence-1 |
| Checkout Web SDK | Payment Intents Controller | 3. Confirms the payment | HTTPS |  | evidence-1 |
| Merchant Dashboard | Payment Intents Controller | Lists and refunds payments | HTTPS |  | evidence-1 |
| Merchant Webhook Endpoint | Merchant Authenticator | Calls the API | HTTPS |  | evidence-1 |
| Merchant Authenticator | Payments Database | Checks API keys | SQL |  | evidence-1 |
| Payment Intents Controller | Idempotency Guard | Reserves the idempotency key | in-process |  | evidence-1 |
| Idempotency Guard | Idempotency Cache | Stores request keys | Redis |  | evidence-1 |
| Payment Intents Controller | Payments Database | Saves payments | SQL |  | evidence-1 |
| Shopper | Checkout Web SDK | 1. Enters card details | HTTPS |  | evidence-1 |
| Payment Event Stream | Webhook Dispatcher | 8. Delivers merchant events | events |  | evidence-1 |
| Webhook Dispatcher | Merchant Webhook Endpoint | 9. Delivers signed webhooks | HTTPS |  | evidence-1 |
| Daily settlement run | Settlement Worker | Starts settlement | schedule |  | evidence-1 |
| Settlement Worker | Acquirer Processor | Downloads settlement files | SFTP |  | evidence-1 |
| Settlement Worker | Settlement Archive | Archives settlement files | object API |  | evidence-1 |
| Settlement Worker | Bank Payout Rail | Starts payouts | ISO 20022 |  | evidence-1 |
| Finance Operations | Reporting Warehouse | Runs payout reports | SQL |  | evidence-1 |
| Merchant | Merchant Dashboard | Reviews payments and payouts | HTTPS |  | evidence-1 |

## Deployment views

- `06-deployment-dr/`: DR (Google Cloud)
- `06-deployment-production/`: Production (Google Cloud)

## Where each part runs

| Environment | Part | Runs in | Status | Source |
| --- | --- | --- | --- | --- |
| DR | Payments API | Google Cloud > paystream-dr > europe-west4 |  | fictional infrastructure listing |
| DR | Payments Database | Google Cloud > paystream-dr > europe-west4 |  | fictional infrastructure listing |
| Production | Card Vault | Google Cloud > paystream-prod > payments-vpc > cde-subnet (europe-west1, cardholder data) > vault-cluster |  | fictional infrastructure listing |
| Production | Checkout Web SDK | Shopper browser > Web browser |  | fictional infrastructure listing |
| Production | Fraud Scoring | Google Cloud > paystream-prod > europe-west1 |  | fictional infrastructure listing |
| Production | Idempotency Cache | Google Cloud > paystream-prod > europe-west1 |  | fictional infrastructure listing |
| Production | Ledger Service | Google Cloud > paystream-prod > europe-west1 |  | fictional infrastructure listing |
| Production | Ledger Store | Google Cloud > paystream-prod > europe-west1 |  | fictional infrastructure listing |
| Production | Merchant Dashboard | Google Cloud > paystream-prod |  | fictional infrastructure listing |
| Production | Payment Event Stream | Google Cloud > paystream-prod > europe-west1 |  | fictional infrastructure listing |
| Production | Payment Orchestrator | Google Cloud > paystream-prod > payments-vpc > app-subnet (europe-west1) > orchestrator-cluster |  | fictional infrastructure listing |
| Production | Payments API | Google Cloud > paystream-prod > europe-west1 |  | fictional infrastructure listing |
| Production | Payments Database | Google Cloud > paystream-prod > europe-west1 |  | fictional infrastructure listing |
| Production | Reporting Warehouse | Google Cloud > paystream-prod > europe-west1 |  | fictional infrastructure listing |
| Production | Settlement Archive | Google Cloud > paystream-prod > europe-west1 |  | fictional infrastructure listing |
| Production | Settlement Worker | Google Cloud > paystream-prod > europe-west1 |  | fictional infrastructure listing |
| Production | Vault Key Store | Google Cloud > paystream-prod > europe-west1 |  | fictional infrastructure listing |
| Production | Webhook Dispatcher | Google Cloud > paystream-prod > europe-west1 |  | fictional infrastructure listing |
| Production | Cloud Armor | Google Cloud > paystream-prod |  | fictional infrastructure listing |
| Production | Cloud CDN | Google Cloud > paystream-prod |  | fictional infrastructure listing |
| Production | Cloud DNS | Google Cloud > paystream-prod |  | fictional infrastructure listing |
| Production | Global external load balancer | Google Cloud > paystream-prod |  | fictional infrastructure listing |

## Layout verification

```json
{
  "ok": true,
  "diagrams": {
    "01-system-context/system-context": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 16,
      "detour_excess_max": 0,
      "label_reach_max": 146,
      "aspect_ratio": 1.251,
      "name_px_on_screen": 16,
      "score": 49.25124378109453,
      "advisories": []
    },
    "02-containers/containers": {
      "findings": [],
      "warnings": [],
      "crossings": 2,
      "bends": 44,
      "detour_excess_max": 254,
      "label_reach_max": 415,
      "aspect_ratio": 1.165,
      "name_px_on_screen": 15.4,
      "score": 333.16540256709453,
      "advisories": []
    },
    "03-components/component-card-vault": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 2,
      "detour_excess_max": 0,
      "label_reach_max": 78,
      "aspect_ratio": 1.255,
      "name_px_on_screen": 16,
      "score": 7.255474452554744,
      "advisories": []
    },
    "03-components/component-fraud-scoring": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 4,
      "detour_excess_max": 0,
      "label_reach_max": 70,
      "aspect_ratio": 1.143,
      "name_px_on_screen": 16,
      "score": 13.142644873699851,
      "advisories": []
    },
    "03-components/component-ledger-service": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 4,
      "detour_excess_max": 0,
      "label_reach_max": 69,
      "aspect_ratio": 1.185,
      "name_px_on_screen": 16,
      "score": 13.184890656063619,
      "advisories": []
    },
    "03-components/component-payment-orchestrator": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 14,
      "detour_excess_max": 507,
      "label_reach_max": 78,
      "aspect_ratio": 1.42,
      "name_px_on_screen": 16,
      "score": 43.42,
      "advisories": []
    },
    "03-components/component-payments-api": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 12,
      "detour_excess_max": 0,
      "label_reach_max": 78,
      "aspect_ratio": 1.109,
      "name_px_on_screen": 16,
      "score": 37.1089151266256,
      "advisories": []
    },
    "04-code/code-3ds-handler": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.941,
      "name_px_on_screen": 16,
      "score": 1.9411764705882353,
      "advisories": []
    },
    "04-code/code-acquirer-router": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.941,
      "name_px_on_screen": 16,
      "score": 1.9411764705882353,
      "advisories": []
    },
    "04-code/code-balance-calculator": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.941,
      "name_px_on_screen": 16,
      "score": 1.9411764705882353,
      "advisories": []
    },
    "04-code/code-card-tokenizer": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.844,
      "name_px_on_screen": 16,
      "score": 1.8435754189944134,
      "advisories": []
    },
    "04-code/code-envelope-encryptor": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.844,
      "name_px_on_screen": 16,
      "score": 1.8435754189944134,
      "advisories": []
    },
    "04-code/code-idempotency-guard": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.844,
      "name_px_on_screen": 16,
      "score": 1.8435754189944134,
      "advisories": []
    },
    "04-code/code-journal-writer": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.941,
      "name_px_on_screen": 16,
      "score": 1.9411764705882353,
      "advisories": []
    },
    "04-code/code-merchant-authenticator": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.844,
      "name_px_on_screen": 16,
      "score": 1.8435754189944134,
      "advisories": []
    },
    "04-code/code-payment-intents-controller": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.755,
      "name_px_on_screen": 16,
      "score": 1.7553191489361701,
      "advisories": []
    },
    "04-code/code-payment-state-machine": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 42,
      "aspect_ratio": 1.218,
      "name_px_on_screen": 16,
      "score": 1.2177121771217712,
      "advisories": []
    },
    "04-code/code-risk-scorer": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.941,
      "name_px_on_screen": 16,
      "score": 1.9411764705882353,
      "advisories": []
    },
    "04-code/code-rules-engine": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.941,
      "name_px_on_screen": 16,
      "score": 1.9411764705882353,
      "advisories": []
    },
    "05-overview/overview-executive": {
      "findings": [],
      "warnings": [],
      "crossings": 3,
      "bends": 50,
      "detour_excess_max": 486,
      "label_reach_max": 161,
      "aspect_ratio": 1.074,
      "name_px_on_screen": 16,
      "score": 451.07418524871355,
      "advisories": []
    },
    "05-overview/overview-hierarchy": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.249,
      "name_px_on_screen": 16,
      "score": 1.2488803582853487,
      "advisories": [
        "Dense view; split by scope or use small-multiples"
      ]
    },
    "06-deployment-dr/deployment-dr": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 69,
      "aspect_ratio": 1.377,
      "name_px_on_screen": 16,
      "score": 1.3772727272727272,
      "advisories": []
    },
    "06-deployment-production/deployment-production": {
      "findings": [],
      "warnings": [
        {
          "code": "readability-long-detour",
          "elements": [
            "production-d22"
          ],
          "value": 2196
        }
      ],
      "crossings": 4,
      "bends": 52,
      "detour_excess_max": 2196,
      "label_reach_max": 529,
      "aspect_ratio": 1.603,
      "name_px_on_screen": 10.9,
      "score": 557.602536461636,
      "advisories": [
        "Dense view; split by scope or use small-multiples"
      ]
    }
  }
}
```
