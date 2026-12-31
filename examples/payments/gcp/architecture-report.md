# Wrenfield Business Banking

Synthetic, non-production example

Illustrative disbursement and alert systems of one bank on Google Cloud

## Evidence

- evidence-1: fictional brief
- evidence-2: fictional infrastructure listing

## Assumptions

- All architecture and deployment facts in this example are fictional.

## Gaps


## Elements

| Name | Type | Technology | Cloud service | Description | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| Account Validation Service | external software system (vendor) |  |  | Confirms that a payee owns a bank account |  | evidence-1 |
| ACH Batch Job | container | Java, Spring Batch | Cloud Run | Builds ACH files and reads returns |  | evidence-1 |
| ACH File Store | container | Object storage | Cloud Storage | ACH files sent and returns received |  | evidence-1 |
| ACH Operator | external software system (partner) |  |  | Clears ACH files and returns |  | evidence-1 |
| ACH window closes | trigger |  |  | Cutoff time of each ACH window |  | evidence-1 |
| Alert API | container | Java, Spring Boot | Cloud Run | Serves alert preferences and history |  | evidence-1 |
| Alert Center | container | React single-page app | Cloud Cdn | Sets alert preferences and shows sent alerts |  | evidence-1 |
| Alert Intake | container | Queue | Pubsub | Holds disbursement events and account activity |  | evidence-1 |
| Alert Listener | component | Spring message listener |  | Takes alerts from the queue |  | evidence-1 |
| Alert Processor | container | Java, Spring Boot | Cloud Run | Matches events to each customer's alert rules |  | evidence-1 |
| Alert Queue | container | Queue | Pubsub | Holds alerts that are ready to send |  | evidence-1 |
| Alert Store | container | NoSQL store | Bigtable | Preferences, recent activity and delivery history |  | evidence-1 |
| AlertListener | code |  |  | Illustrative implementation |  | evidence-1 |
| AlertRule | code |  |  | Illustrative implementation |  | evidence-1 |
| Approval Policy | component | Spring service |  | Requires a second person and enforces user limits |  | evidence-1 |
| ApprovalPolicy | code |  |  | Illustrative implementation |  | evidence-1 |
| Bank Identity Provider | external software system (internal) |  |  | Sign-in for customers and staff |  | evidence-1 |
| Banking Customer | person |  |  | Chooses alerts and receives them by email, SMS or push |  | evidence-1 |
| Channel Router | component | Spring service |  | Sends an alert on each chosen channel |  | evidence-1 |
| ChannelRouter | code |  |  | Illustrative implementation |  | evidence-1 |
| Check Order Client | component | Spring HTTP client |  | Orders printed checks |  | evidence-1 |
| Check Print Vendor | external software system (vendor) |  |  | Prints and mails checks |  | evidence-1 |
| CheckOrderClient | code |  |  | Illustrative implementation |  | evidence-1 |
| Core Banking System | external software system (internal) |  |  | Accounts, balances and account activity |  | evidence-1 |
| Delivery Recorder | component | Spring service |  | Saves the result of each delivery |  | evidence-1 |
| DeliveryRecorder | code |  |  | Illustrative implementation |  | evidence-1 |
| Disbursement API | container | Java, Spring Boot | Cloud Run | Checks, stores and approves disbursements |  | evidence-1 |
| Disbursement Controller | component | Spring MVC controller |  | Accepts and submits disbursements |  | evidence-1 |
| Disbursement Database | container | PostgreSQL | AlloyDB | Disbursements, payees, approvals and outbox |  | evidence-1 |
| Disbursement Events | container | Topic | Pubsub | Topic of disbursement status changes |  | evidence-1 |
| Disbursement Portal | container | React single-page app | Cloud Cdn | Creates, approves and tracks supplier payments |  | evidence-1 |
| DisbursementController | code |  |  | Illustrative implementation |  | evidence-1 |
| Duplicate Filter | component | Spring service |  | Drops events that are already handled |  | evidence-1 |
| DuplicateFilter | code |  |  | Illustrative implementation |  | evidence-1 |
| Email Delivery Service | external software system (vendor) |  |  | Delivers email to customers |  | evidence-1 |
| Event Listener | component | Spring message listener |  | Takes events from the intake |  | evidence-1 |
| EventListener | code |  |  | Illustrative implementation |  | evidence-1 |
| Instant Payment Client | component | Spring HTTP client |  | Sends payments that settle in seconds |  | evidence-1 |
| Instant Payment Networks | external software system (partner) |  |  | RTP and FedNow payments in seconds |  | evidence-1 |
| InstantPaymentClient | code |  |  | Illustrative implementation |  | evidence-1 |
| Mobile Push Service | external software system (vendor) |  |  | Delivers push messages to the bank's app |  | evidence-1 |
| Notification Sender | container | Java, Spring Boot | Cloud Run | Sends alerts by email, SMS and push |  | evidence-1 |
| Outbox Publisher | component | Spring scheduler |  | Publishes each saved status change |  | evidence-1 |
| OutboxPublisher | code |  |  | Illustrative implementation |  | evidence-1 |
| Payee Validator | component | Spring service |  | Confirms that the payee owns the bank account |  | evidence-1 |
| PayeeValidator | code |  |  | Illustrative implementation |  | evidence-1 |
| Payment Approver | person |  |  | Approves payments that a colleague created |  | evidence-1 |
| Payment Operations | person |  |  | Bank staff who work returned payments |  | evidence-1 |
| Payment Preparer | person |  |  | Creates supplier payments for a business |  | evidence-1 |
| Payment Router | container | Java, Spring Boot | Cloud Run | Sends each approved disbursement to its payment rail |  | evidence-1 |
| Rail Selector | component | Spring service |  | Chooses ACH, instant payment or check |  | evidence-1 |
| RailClient | code |  |  | Illustrative implementation |  | evidence-1 |
| RailSelector | code |  |  | Illustrative implementation |  | evidence-1 |
| Release Listener | component | Spring message listener |  | Takes approved disbursements from the queue |  | evidence-1 |
| Release Queue | container | Queue | Pubsub | Holds approved disbursements for the router |  | evidence-1 |
| ReleaseListener | code |  |  | Illustrative implementation |  | evidence-1 |
| Rule Evaluator | component | Spring service |  | Applies the customer's rules and preferences |  | evidence-1 |
| RuleEvaluator | code |  |  | Illustrative implementation |  | evidence-1 |
| SMS Gateway | external software system (vendor) |  |  | Delivers text messages to customers |  | evidence-1 |
| Wrenfield Business Banking | software system |  |  | Pays the suppliers of business customers and alerts bank customers to account activity |  |  |

## Flows

| From | To | Description | Technology | Status | Evidence |
| --- | --- | --- | --- | --- | --- |
| RailSelector | RailClient | Returns the client to use | in-process |  | evidence-1 |
| RuleEvaluator | AlertRule | Tests each rule | in-process |  | evidence-1 |
| Alert Intake | Event Listener | 5. Delivers events | events |  | evidence-1 |
| Event Listener | Duplicate Filter | Drops repeated events | in-process |  | evidence-1 |
| Duplicate Filter | Alert Store | Claims each event | row API |  | evidence-1 |
| Event Listener | Rule Evaluator | Passes new events | in-process |  | evidence-1 |
| Rule Evaluator | Alert Store | Reads rules, updates activity | row API |  | evidence-1 |
| Rule Evaluator | Alert Queue | 6. Queues alerts | events |  | evidence-1 |
| Disbursement Portal | Disbursement Controller | 2. Submits and approves | HTTPS |  | evidence-1 |
| Disbursement Controller | Payee Validator | Checks the payee | in-process |  | evidence-1 |
| Payee Validator | Account Validation Service | Confirms the payee account | HTTPS |  | evidence-1 |
| Disbursement Controller | Approval Policy | Requires a second person | in-process |  | evidence-1 |
| Approval Policy | Disbursement Database | Records approvals | SQL |  | evidence-1 |
| Disbursement Controller | Core Banking System | Debits the business account | HTTPS |  | evidence-1 |
| Disbursement Controller | Disbursement Database | Saves disbursements | SQL |  | evidence-1 |
| Outbox Publisher | Disbursement Database | Reads the outbox | SQL |  | evidence-1 |
| Outbox Publisher | Disbursement Events | 3. Publishes status changes | events |  | evidence-1 |
| Alert Queue | Alert Listener | 7. Delivers alerts | events |  | evidence-1 |
| Alert Listener | Channel Router | Passes the alert | in-process |  | evidence-1 |
| Channel Router | Email Delivery Service | 8. Sends email | HTTPS |  | evidence-1 |
| Channel Router | SMS Gateway | Sends text messages | HTTPS |  | evidence-1 |
| Channel Router | Mobile Push Service | Sends push messages | HTTPS |  | evidence-1 |
| Channel Router | Delivery Recorder | Reports each result | in-process |  | evidence-1 |
| Delivery Recorder | Alert Store | Saves delivery history | row API |  | evidence-1 |
| Release Queue | Release Listener | Delivers approvals | events |  | evidence-1 |
| Release Listener | Rail Selector | Passes the disbursement | in-process |  | evidence-1 |
| Rail Selector | Disbursement Database | Records rail and status | SQL |  | evidence-1 |
| Rail Selector | Instant Payment Client | Sends urgent payments | in-process |  | evidence-1 |
| Rail Selector | Check Order Client | Orders checks | in-process |  | evidence-1 |
| Instant Payment Client | Instant Payment Networks | Sends instant payments | ISO 20022 |  | evidence-1 |
| Check Order Client | Check Print Vendor | Orders printed checks | HTTPS |  | evidence-1 |
| Payment Preparer | Disbursement Portal | 1. Creates disbursements | HTTPS |  | evidence-1 |
| Disbursement Events | Release Queue | Delivers approvals | events |  | evidence-1 |
| ACH window closes | ACH Batch Job | Starts the ACH batch | schedule |  | evidence-1 |
| ACH Batch Job | Disbursement Database | Updates ACH payments | SQL |  | evidence-1 |
| ACH Batch Job | ACH File Store | Archives files and returns | object API |  | evidence-1 |
| ACH Batch Job | ACH Operator | Exchanges ACH files | SFTP |  | evidence-1 |
| Disbursement Events | Alert Intake | 4. Delivers status changes | events |  | evidence-1 |
| Payment Approver | Disbursement Portal | Approves disbursements | HTTPS |  | evidence-1 |
| Core Banking System | Alert Intake | Publishes account activity | events |  | evidence-1 |
| Banking Customer | Alert Center | Sets alert preferences | HTTPS |  | evidence-1 |
| Payment Operations | Disbursement Portal | Works returned payments | HTTPS |  | evidence-1 |
| Alert Center | Bank Identity Provider | Signs in customers | OpenID Connect |  | evidence-1 |
| Alert Center | Alert API | Loads and saves preferences | HTTPS |  | evidence-1 |
| Alert API | Alert Store | Reads and writes preferences | row API |  | evidence-1 |
| Disbursement Portal | Bank Identity Provider | Signs in users | OpenID Connect |  | evidence-1 |

## Deployment views

- `06-deployment-production/`: Production (Google Cloud)
- `06-deployment-region-failover/`: Region failover (Google Cloud)

## Where each part runs

| Environment | Part | Runs in | Status | Source |
| --- | --- | --- | --- | --- |
| Production | ACH Batch Job | Google Cloud > wrenfield-disbursements > us-central1 (database writer) |  | fictional infrastructure listing |
| Production | ACH File Store | Google Cloud > wrenfield-disbursements |  | fictional infrastructure listing |
| Production | Alert API | Google Cloud > wrenfield-alerts > us-central1 |  | fictional infrastructure listing |
| Production | Alert API | Google Cloud > wrenfield-alerts > us-east4 |  | fictional infrastructure listing |
| Production | Alert Center | Google Cloud > wrenfield-alerts |  | fictional infrastructure listing |
| Production | Alert Intake | Google Cloud > wrenfield-alerts |  | fictional infrastructure listing |
| Production | Alert Processor | Google Cloud > wrenfield-alerts > us-central1 |  | fictional infrastructure listing |
| Production | Alert Processor | Google Cloud > wrenfield-alerts > us-east4 |  | fictional infrastructure listing |
| Production | Alert Queue | Google Cloud > wrenfield-alerts |  | fictional infrastructure listing |
| Production | Alert Store | Google Cloud > wrenfield-alerts |  | fictional infrastructure listing |
| Production | Disbursement API | Google Cloud > wrenfield-disbursements > us-central1 (database writer) |  | fictional infrastructure listing |
| Production | Disbursement API | Google Cloud > wrenfield-disbursements > us-east4 (database standby) |  | fictional infrastructure listing |
| Production | Disbursement Database | Google Cloud > wrenfield-disbursements > us-central1 (database writer) |  | fictional infrastructure listing |
| Production | Disbursement Database | Google Cloud > wrenfield-disbursements > us-east4 (database standby) |  | fictional infrastructure listing |
| Production | Disbursement Events | Google Cloud > wrenfield-disbursements |  | fictional infrastructure listing |
| Production | Disbursement Portal | Google Cloud > wrenfield-disbursements |  | fictional infrastructure listing |
| Production | Notification Sender | Google Cloud > wrenfield-alerts > us-central1 |  | fictional infrastructure listing |
| Production | Notification Sender | Google Cloud > wrenfield-alerts > us-east4 |  | fictional infrastructure listing |
| Production | Payment Router | Google Cloud > wrenfield-disbursements > us-central1 (database writer) |  | fictional infrastructure listing |
| Production | Payment Router | Google Cloud > wrenfield-disbursements > us-east4 (database standby) |  | fictional infrastructure listing |
| Production | Release Queue | Google Cloud > wrenfield-disbursements |  | fictional infrastructure listing |
| Region failover | ACH Batch Job | Google Cloud > wrenfield-disbursements > us-east4 (database writer) |  | fictional infrastructure listing |
| Region failover | ACH File Store | Google Cloud > wrenfield-disbursements |  | fictional infrastructure listing |
| Region failover | Alert API | Google Cloud > wrenfield-alerts > us-east4 |  | fictional infrastructure listing |
| Region failover | Alert Center | Google Cloud > wrenfield-alerts |  | fictional infrastructure listing |
| Region failover | Alert Intake | Google Cloud > wrenfield-alerts |  | fictional infrastructure listing |
| Region failover | Alert Processor | Google Cloud > wrenfield-alerts > us-east4 |  | fictional infrastructure listing |
| Region failover | Alert Queue | Google Cloud > wrenfield-alerts |  | fictional infrastructure listing |
| Region failover | Alert Store | Google Cloud > wrenfield-alerts |  | fictional infrastructure listing |
| Region failover | Disbursement API | Google Cloud > wrenfield-disbursements > us-east4 (database writer) |  | fictional infrastructure listing |
| Region failover | Disbursement Database | Google Cloud > wrenfield-disbursements > us-east4 (database writer) |  | fictional infrastructure listing |
| Region failover | Disbursement Events | Google Cloud > wrenfield-disbursements |  | fictional infrastructure listing |
| Region failover | Disbursement Portal | Google Cloud > wrenfield-disbursements |  | fictional infrastructure listing |
| Region failover | Notification Sender | Google Cloud > wrenfield-alerts > us-east4 |  | fictional infrastructure listing |
| Region failover | Payment Router | Google Cloud > wrenfield-disbursements > us-east4 (database writer) |  | fictional infrastructure listing |
| Region failover | Release Queue | Google Cloud > wrenfield-disbursements |  | fictional infrastructure listing |
| Production | Alerts load balancer | Google Cloud > wrenfield-alerts |  | fictional infrastructure listing |
| Production | Payments load balancer | Google Cloud > wrenfield-disbursements |  | fictional infrastructure listing |
| Region failover | Alerts load balancer | Google Cloud > wrenfield-alerts |  | fictional infrastructure listing |
| Region failover | Payments load balancer | Google Cloud > wrenfield-disbursements |  | fictional infrastructure listing |

## Layout verification

```json
{
  "ok": true,
  "diagrams": {
    "01-system-context/system-context": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 28,
      "detour_excess_max": 0,
      "label_reach_max": 144,
      "aspect_ratio": 1.048,
      "name_px_on_screen": 16,
      "score": 85.04794862779207,
      "advisories": []
    },
    "02-containers/containers": {
      "findings": [],
      "warnings": [],
      "crossings": 5,
      "bends": 64,
      "detour_excess_max": 199,
      "label_reach_max": 228,
      "aspect_ratio": 1.316,
      "name_px_on_screen": 11.7,
      "score": 693.3158291457287,
      "advisories": []
    },
    "03-components/component-alert-processor": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 8,
      "detour_excess_max": 0,
      "label_reach_max": 78,
      "aspect_ratio": 1.382,
      "name_px_on_screen": 16,
      "score": 25.3816075307748,
      "advisories": []
    },
    "03-components/component-disbursement-api": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 20,
      "detour_excess_max": 166,
      "label_reach_max": 107,
      "aspect_ratio": 1.369,
      "name_px_on_screen": 16,
      "score": 61.368951612903224,
      "advisories": []
    },
    "03-components/component-notification-sender": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 12,
      "detour_excess_max": 152,
      "label_reach_max": 69,
      "aspect_ratio": 1.017,
      "name_px_on_screen": 16,
      "score": 37.01749539594844,
      "advisories": []
    },
    "03-components/component-payment-router": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 8,
      "detour_excess_max": 0,
      "label_reach_max": 69,
      "aspect_ratio": 1.081,
      "name_px_on_screen": 16,
      "score": 25.08140703517588,
      "advisories": []
    },
    "04-code/code-alert-listener": {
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
    "04-code/code-approval-policy": {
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
    "04-code/code-channel-router": {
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
    "04-code/code-check-order-client": {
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
    "04-code/code-delivery-recorder": {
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
    "04-code/code-disbursement-controller": {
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
    "04-code/code-duplicate-filter": {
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
    "04-code/code-event-listener": {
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
    "04-code/code-instant-payment-client": {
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
    "04-code/code-outbox-publisher": {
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
    "04-code/code-payee-validator": {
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
    "04-code/code-rail-selector": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 33,
      "aspect_ratio": 1.352,
      "name_px_on_screen": 16,
      "score": 1.3524590163934427,
      "advisories": []
    },
    "04-code/code-release-listener": {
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
    "04-code/code-rule-evaluator": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 33,
      "aspect_ratio": 1.352,
      "name_px_on_screen": 16,
      "score": 1.3524590163934427,
      "advisories": []
    },
    "05-overview/overview-executive": {
      "findings": [],
      "warnings": [],
      "crossings": 1,
      "bends": 40,
      "detour_excess_max": 616,
      "label_reach_max": 174,
      "aspect_ratio": 1.22,
      "name_px_on_screen": 16,
      "score": 221.2200348866185,
      "advisories": []
    },
    "05-overview/overview-hierarchy": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.001,
      "name_px_on_screen": 15.5,
      "score": 1.000505561172902,
      "advisories": [
        "Dense view; split by scope or use small-multiples"
      ]
    },
    "06-deployment-production/deployment-production": {
      "findings": [],
      "warnings": [],
      "crossings": 8,
      "bends": 94,
      "detour_excess_max": 1268,
      "label_reach_max": 608,
      "aspect_ratio": 1.1,
      "name_px_on_screen": 11.5,
      "score": 1083.0996494742112,
      "advisories": [
        "Dense view; split by scope or use small-multiples"
      ]
    },
    "06-deployment-region-failover/deployment-region-failover": {
      "findings": [],
      "warnings": [],
      "crossings": 2,
      "bends": 44,
      "detour_excess_max": 413,
      "label_reach_max": 279,
      "aspect_ratio": 1.029,
      "name_px_on_screen": 15.5,
      "score": 333.029409286256,
      "advisories": []
    }
  }
}
```
