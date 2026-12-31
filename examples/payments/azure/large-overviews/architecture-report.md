# PayStream

Synthetic, non-production example

Illustrative owned services running on Azure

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
| Card Vault | container | Rust | Kubernetes Services | Tokenizes card numbers inside the cardholder data environment |  | evidence-1 |
| CardTokenizer | code |  |  | Illustrative implementation |  | evidence-1 |
| Checkout Web SDK | container | TypeScript in the shopper's browser |  | Hosted payment fields embedded in merchant checkout pages |  | evidence-1 |
| Daily settlement run | trigger |  |  | Starts after the card networks close the day |  | evidence-1 |
| Envelope Encryptor | component | Rust |  | Encrypts card data with per-record data keys |  | evidence-1 |
| EnvelopeEncryptor | code |  |  | Illustrative implementation |  | evidence-1 |
| Finance Operations | person |  |  | Reconciles settlements and payouts |  | evidence-1 |
| Fraud Scoring | container | Python ML model | Azure Machine Learning | Scores each payment for fraud risk before authorization |  | evidence-1 |
| Idempotency Cache | container | Redis | Azure Managed Redis | Short-lived idempotency keys and responses |  | evidence-1 |
| Idempotency Guard | component | Go |  | Makes retried requests return the original result |  | evidence-1 |
| IdempotencyGuard | code |  |  | Illustrative implementation |  | evidence-1 |
| Journal Writer | component | Kotlin |  | Posts balanced journal entries for money movements |  | evidence-1 |
| JournalWriter | code |  |  | Illustrative implementation |  | evidence-1 |
| Ledger Service | container | Kotlin | Container Apps Environments | Double-entry ledger of balances, fees and payouts |  | evidence-1 |
| Ledger Store | container | Distributed SQL | SQL Database | Strongly consistent journal and balance records |  | evidence-1 |
| Merchant | person |  |  | Accepts payments and receives payouts |  | evidence-1 |
| Merchant Authenticator | component | Go |  | Validates secret API keys and scopes |  | evidence-1 |
| Merchant Dashboard | container | React single-page app | Static Apps | Payments, refunds, disputes and payouts for merchants |  | evidence-1 |
| Merchant Webhook Endpoint | external software system |  |  | Merchant back-end that calls the API and receives events |  | evidence-1 |
| Payment Event Stream | container | Event bus | Azure Service Bus | Ordered payment lifecycle events |  | evidence-1 |
| Payment Intents Controller | component | Go |  | Creates and confirms payment intents |  | evidence-1 |
| Payment Orchestrator | container | Java | Kubernetes Services | Drives each payment through authorization, capture and refund |  | evidence-1 |
| Payment State Machine | component | Java |  | Owns payment state transitions and retries |  | evidence-1 |
| PaymentIntentController | code |  |  | Illustrative implementation |  | evidence-1 |
| Payments API | container | Go | Container Apps Environments | Public REST API for payment intents, captures and refunds |  | evidence-1 |
| Payments Database | container | PostgreSQL | Azure Database PostgreSQL Server | Payment intents, merchants and API keys |  | evidence-1 |
| PaymentState | code |  |  | Illustrative implementation |  | evidence-1 |
| PaymentStateMachine | code |  |  | Illustrative implementation |  | evidence-1 |
| PayStream | software system |  |  | Online payments platform: checkout, card processing, ledger and payouts |  |  |
| Reporting Warehouse | container | Columnar warehouse | Azure Synapse Analytics | Reconciliation and finance analytics |  | evidence-1 |
| Risk Analyst | person |  |  | Reviews flagged payments and fraud rules |  | evidence-1 |
| Risk Scorer | component | Python |  | Returns a risk score from the hosted model |  | evidence-1 |
| RiskScorer | code |  |  | Illustrative implementation |  | evidence-1 |
| Rules Engine | component | Python |  | Applies merchant and platform block rules |  | evidence-1 |
| RuleSet | code |  |  | Illustrative implementation |  | evidence-1 |
| Settlement Archive | container | Object storage | Storage Accounts | Raw acquirer settlement files |  | evidence-1 |
| Settlement Worker | container | Python batch jobs | Batch Accounts | Reconciles acquirer settlement files and initiates payouts |  | evidence-1 |
| Shopper | person |  |  | Pays for orders at merchant checkouts |  | evidence-1 |
| ThreeDSecureClient | code |  |  | Illustrative implementation |  | evidence-1 |
| Vault Key Store | container | Managed KMS | Key Vaults | Key-encryption keys for the card vault |  | evidence-1 |
| Webhook Dispatcher | container | Node.js | Function Apps | Signs and delivers payment events to merchants, with retries |  | evidence-1 |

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

## Layout verification

```json
{
  "ok": true,
  "diagrams": {
    "05-overview/overview-progressive": {
      "findings": [],
      "warnings": [],
      "crossings": 2,
      "bends": 56,
      "detour_excess_max": 407,
      "label_reach_max": 634,
      "aspect_ratio": 1.097,
      "name_px_on_screen": 13.1,
      "score": 369.0974462748675,
      "advisories": [
        "Dense view; split by scope or use small-multiples"
      ]
    },
    "05-overview/overview-small-multiples": {
      "findings": [],
      "warnings": [
        {
          "code": "readability-text-too-small",
          "elements": [],
          "value": 7.1
        }
      ],
      "crossings": 2,
      "bends": 96,
      "detour_excess_max": 507,
      "label_reach_max": 451,
      "aspect_ratio": 1.102,
      "name_px_on_screen": 7.1,
      "score": 917.8481697467294,
      "advisories": [
        "Dense view; split by scope or use small-multiples"
      ]
    },
    "05-overview/overview-complete": {
      "findings": [],
      "warnings": [
        {
          "code": "readability-text-too-small",
          "elements": [],
          "value": 9.3
        }
      ],
      "crossings": 2,
      "bends": 56,
      "detour_excess_max": 407,
      "label_reach_max": 794,
      "aspect_ratio": 1.562,
      "name_px_on_screen": 9.3,
      "score": 467.72359338035164,
      "advisories": [
        "Dense view; split by scope or use small-multiples"
      ]
    }
  }
}
```
