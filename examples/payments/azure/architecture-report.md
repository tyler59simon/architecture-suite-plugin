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

## Deployment views

- `06-deployment-dr/`: DR (Azure)
- `06-deployment-production/`: Production (Azure)

## Where each part runs

| Environment | Part | Runs in | Status | Source |
| --- | --- | --- | --- | --- |
| DR | Payments API | Microsoft Azure > PayStream DR subscription > rg-paystream-dr > westeurope > dr-vnet > dr-apps-subnet (Container Apps) |  | fictional infrastructure listing |
| DR | Payments Database | Microsoft Azure > PayStream DR subscription > rg-paystream-dr > westeurope > dr-vnet > dr-postgres-subnet (delegated) |  | fictional infrastructure listing |
| Production | Card Vault | Microsoft Azure > PayStream production subscription > rg-paystream-prod > northeurope > payments-vnet > cde-subnet (cardholder data) > zone 1 |  | fictional infrastructure listing |
| Production | Card Vault | Microsoft Azure > PayStream production subscription > rg-paystream-prod > northeurope > payments-vnet > cde-subnet (cardholder data) > zone 2 |  | fictional infrastructure listing |
| Production | Checkout Web SDK | Shopper browser > Web browser |  | fictional infrastructure listing |
| Production | Fraud Scoring | Microsoft Azure > PayStream production subscription > rg-paystream-prod > northeurope |  | fictional infrastructure listing |
| Production | Idempotency Cache | Microsoft Azure > PayStream production subscription > rg-paystream-prod > northeurope |  | fictional infrastructure listing |
| Production | Ledger Service | Microsoft Azure > PayStream production subscription > rg-paystream-prod > northeurope > payments-vnet > apps-subnet (Container Apps) |  | fictional infrastructure listing |
| Production | Ledger Store | Microsoft Azure > PayStream production subscription > rg-paystream-prod > northeurope |  | fictional infrastructure listing |
| Production | Merchant Dashboard | Microsoft Azure > PayStream production subscription > rg-paystream-prod |  | fictional infrastructure listing |
| Production | Payment Event Stream | Microsoft Azure > PayStream production subscription > rg-paystream-prod > northeurope |  | fictional infrastructure listing |
| Production | Payment Orchestrator | Microsoft Azure > PayStream production subscription > rg-paystream-prod > northeurope > payments-vnet > aks-subnet > zone 1 > orchestrator-cluster (zone 1 pool) |  | fictional infrastructure listing |
| Production | Payment Orchestrator | Microsoft Azure > PayStream production subscription > rg-paystream-prod > northeurope > payments-vnet > aks-subnet > zone 2 > orchestrator-cluster (zone 2 pool) |  | fictional infrastructure listing |
| Production | Payments API | Microsoft Azure > PayStream production subscription > rg-paystream-prod > northeurope > payments-vnet > apps-subnet (Container Apps) |  | fictional infrastructure listing |
| Production | Payments Database | Microsoft Azure > PayStream production subscription > rg-paystream-prod > northeurope > payments-vnet > postgres-subnet (delegated) > zone 1 |  | fictional infrastructure listing |
| Production | Payments Database | Microsoft Azure > PayStream production subscription > rg-paystream-prod > northeurope > payments-vnet > postgres-subnet (delegated) > zone 2 |  | fictional infrastructure listing |
| Production | Reporting Warehouse | Microsoft Azure > PayStream production subscription > rg-paystream-prod > northeurope |  | fictional infrastructure listing |
| Production | Settlement Archive | Microsoft Azure > PayStream production subscription > rg-paystream-prod > northeurope |  | fictional infrastructure listing |
| Production | Settlement Worker | Microsoft Azure > PayStream production subscription > rg-paystream-prod > northeurope |  | fictional infrastructure listing |
| Production | Vault Key Store | Microsoft Azure > PayStream production subscription > rg-paystream-prod > northeurope |  | fictional infrastructure listing |
| Production | Webhook Dispatcher | Microsoft Azure > PayStream production subscription > rg-paystream-prod > northeurope |  | fictional infrastructure listing |
| DR | DR Application Gateway | Microsoft Azure > PayStream DR subscription > rg-paystream-dr > westeurope > dr-vnet |  | fictional infrastructure listing |
| Production | Application Gateway | Microsoft Azure > PayStream production subscription > rg-paystream-prod > northeurope > payments-vnet |  | fictional infrastructure listing |
| Production | Azure DNS | Microsoft Azure > PayStream production subscription > rg-paystream-prod |  | fictional infrastructure listing |
| Production | Front Door | Microsoft Azure > PayStream production subscription > rg-paystream-prod |  | fictional infrastructure listing |
| Production | Front Door WAF | Microsoft Azure > PayStream production subscription > rg-paystream-prod |  | fictional infrastructure listing |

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
      "label_reach_max": 451,
      "aspect_ratio": 1.103,
      "name_px_on_screen": 15.4,
      "score": 333.10338137472286,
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
      "score": 7.254641909814324,
      "advisories": []
    },
    "03-components/component-fraud-scoring": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 4,
      "detour_excess_max": 0,
      "label_reach_max": 70,
      "aspect_ratio": 1.142,
      "name_px_on_screen": 16,
      "score": 13.141796585003712,
      "advisories": []
    },
    "03-components/component-ledger-service": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 4,
      "detour_excess_max": 0,
      "label_reach_max": 69,
      "aspect_ratio": 1.258,
      "name_px_on_screen": 16,
      "score": 13.258457374830853,
      "advisories": []
    },
    "03-components/component-payment-orchestrator": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 14,
      "detour_excess_max": 507,
      "label_reach_max": 78,
      "aspect_ratio": 1.468,
      "name_px_on_screen": 16,
      "score": 43.468074656188605,
      "advisories": []
    },
    "03-components/component-payments-api": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 12,
      "detour_excess_max": 0,
      "label_reach_max": 78,
      "aspect_ratio": 1.089,
      "name_px_on_screen": 16,
      "score": 37.08929771505376,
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
      "aspect_ratio": 1.267,
      "name_px_on_screen": 16,
      "score": 1.2673521850899743,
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
      "label_reach_max": 97,
      "aspect_ratio": 1.747,
      "name_px_on_screen": 16,
      "score": 1.7471502590673575,
      "advisories": []
    },
    "06-deployment-production/deployment-production": {
      "findings": [],
      "warnings": [
        {
          "code": "readability-text-too-small",
          "elements": [],
          "value": 9.2
        },
        {
          "code": "readability-title-crossed",
          "elements": [
            "paystream-prod",
            "production-d33"
          ]
        }
      ],
      "crossings": 6,
      "bends": 50,
      "detour_excess_max": 1394,
      "label_reach_max": 764,
      "aspect_ratio": 1.279,
      "name_px_on_screen": 9.2,
      "score": 872.5553623244336,
      "advisories": [
        "Dense view; split by scope or use small-multiples"
      ]
    }
  }
}
```
