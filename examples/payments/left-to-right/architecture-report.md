# Wrenfield Business Banking

Synthetic, non-production example

Illustrative disbursement and alert systems of one bank on AWS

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
| ACH Batch Job | container | Java, Spring Batch | Amazon Elastic Container Service | Builds ACH files and reads returns |  | evidence-1 |
| ACH File Store | container | Object storage | Amazon Simple Storage Service | ACH files sent and returns received |  | evidence-1 |
| ACH Operator | external software system (partner) |  |  | Clears ACH files and returns |  | evidence-1 |
| ACH window closes | trigger |  |  | Cutoff time of each ACH window |  | evidence-1 |
| Alert API | container | Java, Spring Boot | Amazon Elastic Container Service | Serves alert preferences and history |  | evidence-1 |
| Alert Center | container | React single-page app | Amazon CloudFront | Sets alert preferences and shows sent alerts |  | evidence-1 |
| Alert Intake | container | Queue | Amazon Simple Queue Service | Holds disbursement events and account activity |  | evidence-1 |
| Alert Listener | component | Spring message listener |  | Takes alerts from the queue |  | evidence-1 |
| Alert Processor | container | Java, Spring Boot | Amazon Elastic Container Service | Matches events to each customer's alert rules |  | evidence-1 |
| Alert Queue | container | Queue | Amazon Simple Queue Service | Holds alerts that are ready to send |  | evidence-1 |
| Alert Store | container | NoSQL store | Amazon DynamoDB | Preferences, recent activity and delivery history |  | evidence-1 |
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
| Disbursement API | container | Java, Spring Boot | Amazon Elastic Container Service | Checks, stores and approves disbursements |  | evidence-1 |
| Disbursement Controller | component | Spring MVC controller |  | Accepts and submits disbursements |  | evidence-1 |
| Disbursement Database | container | PostgreSQL | Amazon Aurora | Disbursements, payees, approvals and outbox |  | evidence-1 |
| Disbursement Events | container | Topic | Amazon Simple Notification Service | Topic of disbursement status changes |  | evidence-1 |
| Disbursement Portal | container | React single-page app | Amazon CloudFront | Creates, approves and tracks supplier payments |  | evidence-1 |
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
| Notification Sender | container | Java, Spring Boot | Amazon Elastic Container Service | Sends alerts by email, SMS and push |  | evidence-1 |
| Outbox Publisher | component | Spring scheduler |  | Publishes each saved status change |  | evidence-1 |
| OutboxPublisher | code |  |  | Illustrative implementation |  | evidence-1 |
| Payee Validator | component | Spring service |  | Confirms that the payee owns the bank account |  | evidence-1 |
| PayeeValidator | code |  |  | Illustrative implementation |  | evidence-1 |
| Payment Approver | person |  |  | Approves payments that a colleague created |  | evidence-1 |
| Payment Operations | person |  |  | Bank staff who work returned payments |  | evidence-1 |
| Payment Preparer | person |  |  | Creates supplier payments for a business |  | evidence-1 |
| Payment Router | container | Java, Spring Boot | Amazon Elastic Container Service | Sends each approved disbursement to its payment rail |  | evidence-1 |
| Rail Selector | component | Spring service |  | Chooses ACH, instant payment or check |  | evidence-1 |
| RailClient | code |  |  | Illustrative implementation |  | evidence-1 |
| RailSelector | code |  |  | Illustrative implementation |  | evidence-1 |
| Release Listener | component | Spring message listener |  | Takes approved disbursements from the queue |  | evidence-1 |
| Release Queue | container | Queue | Amazon Simple Queue Service | Holds approved disbursements for the router |  | evidence-1 |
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

- `06-deployment-production/`: Production (AWS)
- `06-deployment-region-failover/`: Region failover (AWS)

## Where each part runs

| Environment | Part | Runs in | Status | Source |
| --- | --- | --- | --- | --- |
| Production | ACH Batch Job | AWS Cloud > Wrenfield disbursements account > us-east-2 (database writer) |  | fictional infrastructure listing |
| Production | ACH File Store | AWS Cloud > Wrenfield disbursements account > us-east-2 (database writer) |  | fictional infrastructure listing |
| Production | Alert API | AWS Cloud > Wrenfield alerts account > us-east-2 |  | fictional infrastructure listing |
| Production | Alert API | AWS Cloud > Wrenfield alerts account > us-east-1 |  | fictional infrastructure listing |
| Production | Alert Center | AWS Cloud > Wrenfield alerts account |  | fictional infrastructure listing |
| Production | Alert Intake | AWS Cloud > Wrenfield alerts account > us-east-2 |  | fictional infrastructure listing |
| Production | Alert Intake | AWS Cloud > Wrenfield alerts account > us-east-1 |  | fictional infrastructure listing |
| Production | Alert Processor | AWS Cloud > Wrenfield alerts account > us-east-2 |  | fictional infrastructure listing |
| Production | Alert Processor | AWS Cloud > Wrenfield alerts account > us-east-1 |  | fictional infrastructure listing |
| Production | Alert Queue | AWS Cloud > Wrenfield alerts account > us-east-2 |  | fictional infrastructure listing |
| Production | Alert Queue | AWS Cloud > Wrenfield alerts account > us-east-1 |  | fictional infrastructure listing |
| Production | Alert Store | AWS Cloud > Wrenfield alerts account |  | fictional infrastructure listing |
| Production | Disbursement API | AWS Cloud > Wrenfield disbursements account > us-east-2 (database writer) |  | fictional infrastructure listing |
| Production | Disbursement API | AWS Cloud > Wrenfield disbursements account > us-east-1 (database standby) |  | fictional infrastructure listing |
| Production | Disbursement Database | AWS Cloud > Wrenfield disbursements account > us-east-2 (database writer) |  | fictional infrastructure listing |
| Production | Disbursement Database | AWS Cloud > Wrenfield disbursements account > us-east-1 (database standby) |  | fictional infrastructure listing |
| Production | Disbursement Events | AWS Cloud > Wrenfield disbursements account > us-east-2 (database writer) |  | fictional infrastructure listing |
| Production | Disbursement Events | AWS Cloud > Wrenfield disbursements account > us-east-1 (database standby) |  | fictional infrastructure listing |
| Production | Disbursement Portal | AWS Cloud > Wrenfield disbursements account |  | fictional infrastructure listing |
| Production | Notification Sender | AWS Cloud > Wrenfield alerts account > us-east-2 |  | fictional infrastructure listing |
| Production | Notification Sender | AWS Cloud > Wrenfield alerts account > us-east-1 |  | fictional infrastructure listing |
| Production | Payment Router | AWS Cloud > Wrenfield disbursements account > us-east-2 (database writer) |  | fictional infrastructure listing |
| Production | Payment Router | AWS Cloud > Wrenfield disbursements account > us-east-1 (database standby) |  | fictional infrastructure listing |
| Production | Release Queue | AWS Cloud > Wrenfield disbursements account > us-east-2 (database writer) |  | fictional infrastructure listing |
| Production | Release Queue | AWS Cloud > Wrenfield disbursements account > us-east-1 (database standby) |  | fictional infrastructure listing |
| Region failover | ACH Batch Job | AWS Cloud > Wrenfield disbursements account > us-east-1 (database writer) |  | fictional infrastructure listing |
| Region failover | ACH File Store | AWS Cloud > Wrenfield disbursements account > us-east-1 (database writer) |  | fictional infrastructure listing |
| Region failover | Alert API | AWS Cloud > Wrenfield alerts account > us-east-1 |  | fictional infrastructure listing |
| Region failover | Alert Center | AWS Cloud > Wrenfield alerts account |  | fictional infrastructure listing |
| Region failover | Alert Intake | AWS Cloud > Wrenfield alerts account > us-east-1 |  | fictional infrastructure listing |
| Region failover | Alert Processor | AWS Cloud > Wrenfield alerts account > us-east-1 |  | fictional infrastructure listing |
| Region failover | Alert Queue | AWS Cloud > Wrenfield alerts account > us-east-1 |  | fictional infrastructure listing |
| Region failover | Alert Store | AWS Cloud > Wrenfield alerts account |  | fictional infrastructure listing |
| Region failover | Disbursement API | AWS Cloud > Wrenfield disbursements account > us-east-1 (database writer) |  | fictional infrastructure listing |
| Region failover | Disbursement Database | AWS Cloud > Wrenfield disbursements account > us-east-1 (database writer) |  | fictional infrastructure listing |
| Region failover | Disbursement Events | AWS Cloud > Wrenfield disbursements account > us-east-1 (database writer) |  | fictional infrastructure listing |
| Region failover | Disbursement Portal | AWS Cloud > Wrenfield disbursements account |  | fictional infrastructure listing |
| Region failover | Notification Sender | AWS Cloud > Wrenfield alerts account > us-east-1 |  | fictional infrastructure listing |
| Region failover | Payment Router | AWS Cloud > Wrenfield disbursements account > us-east-1 (database writer) |  | fictional infrastructure listing |
| Region failover | Release Queue | AWS Cloud > Wrenfield disbursements account > us-east-1 (database writer) |  | fictional infrastructure listing |
| Production | Alerts CloudFront | AWS Cloud > Wrenfield alerts account |  | fictional infrastructure listing |
| Production | Payments CloudFront | AWS Cloud > Wrenfield disbursements account |  | fictional infrastructure listing |
| Region failover | Alerts CloudFront | AWS Cloud > Wrenfield alerts account |  | fictional infrastructure listing |
| Region failover | Payments CloudFront | AWS Cloud > Wrenfield disbursements account |  | fictional infrastructure listing |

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
      "warnings": [
        {
          "code": "readability-text-too-small",
          "elements": [],
          "value": 6.6
        }
      ],
      "crossings": 1,
      "bends": 60,
      "detour_excess_max": 60,
      "label_reach_max": 743,
      "aspect_ratio": 4.084,
      "name_px_on_screen": 6.6,
      "score": 788.8357127842592,
      "advisories": []
    },
    "03-components/component-alert-processor": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 8,
      "detour_excess_max": 0,
      "label_reach_max": 128,
      "aspect_ratio": 3.631,
      "name_px_on_screen": 16,
      "score": 27.630901287553648,
      "advisories": []
    },
    "03-components/component-disbursement-api": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 20,
      "detour_excess_max": 114,
      "label_reach_max": 147,
      "aspect_ratio": 3.09,
      "name_px_on_screen": 15.5,
      "score": 63.09034267912772,
      "advisories": []
    },
    "03-components/component-notification-sender": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 12,
      "detour_excess_max": 60,
      "label_reach_max": 133,
      "aspect_ratio": 3.281,
      "name_px_on_screen": 14.7,
      "score": 39.2814465408805,
      "advisories": []
    },
    "03-components/component-payment-router": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 8,
      "detour_excess_max": 0,
      "label_reach_max": 136,
      "aspect_ratio": 4.268,
      "name_px_on_screen": 13.7,
      "score": 28.268060836501903,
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
      "label_reach_max": 102,
      "aspect_ratio": 2.433,
      "name_px_on_screen": 16,
      "score": 2.4329608938547485,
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
      "label_reach_max": 74,
      "aspect_ratio": 2.221,
      "name_px_on_screen": 16,
      "score": 2.2206703910614527,
      "advisories": []
    },
    "05-overview/overview-executive": {
      "findings": [],
      "warnings": [],
      "crossings": 2,
      "bends": 40,
      "detour_excess_max": 137,
      "label_reach_max": 144,
      "aspect_ratio": 3.316,
      "name_px_on_screen": 10.1,
      "score": 323.3163043478261,
      "advisories": []
    },
    "06-deployment-production/deployment-production": {
      "findings": [],
      "warnings": [
        {
          "code": "readability-label-reach",
          "elements": [
            "production-d38"
          ],
          "value": 1010
        },
        {
          "code": "readability-label-reach",
          "elements": [
            "production-d28"
          ],
          "value": 1043
        },
        {
          "code": "readability-label-reach",
          "elements": [
            "production-d26"
          ],
          "value": 1387
        },
        {
          "code": "readability-label-reach",
          "elements": [
            "production-d30"
          ],
          "value": 1043
        },
        {
          "code": "readability-text-too-small",
          "elements": [],
          "value": 3.7
        }
      ],
      "crossings": 6,
      "bends": 92,
      "detour_excess_max": 448,
      "label_reach_max": 1387,
      "aspect_ratio": 7.971,
      "name_px_on_screen": 3.7,
      "score": 1823.2505321171689,
      "advisories": [
        "Dense view; split by scope or use small-multiples",
        "Long page; consider a different direction"
      ]
    },
    "06-deployment-region-failover/deployment-region-failover": {
      "findings": [],
      "warnings": [
        {
          "code": "readability-text-too-small",
          "elements": [],
          "value": 4.6
        }
      ],
      "crossings": 0,
      "bends": 48,
      "detour_excess_max": 77,
      "label_reach_max": 760,
      "aspect_ratio": 6.742,
      "name_px_on_screen": 4.6,
      "score": 959.4732871129324,
      "advisories": [
        "Long page; consider a different direction"
      ]
    }
  }
}
```
