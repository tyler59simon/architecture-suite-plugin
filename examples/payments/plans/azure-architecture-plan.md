# Architecture plan

Drafted by bounded static analysis. Review candidate boundaries and gaps before publishing.

```yaml
schema_version: architecture-plan/v1
system:
  name: Wrenfield Business Banking
  description: Pays the suppliers of business customers and alerts bank customers
    to account activity
  classification: Synthetic, non-production example
  scope: Illustrative disbursement and alert systems of one bank on Azure
people:
- name: Payment Preparer
  description: Creates supplier payments for a business
  evidence: fictional brief
- name: Payment Approver
  description: Approves payments that a colleague created
  evidence: fictional brief
- name: Payment Operations
  description: Bank staff who work returned payments
  evidence: fictional brief
- name: Banking Customer
  description: Chooses alerts and receives them by email, SMS or push
  evidence: fictional brief
triggers:
- name: ACH window closes
  kind: schedule
  description: Cutoff time of each ACH window
  evidence: fictional brief
external_systems:
- name: Core Banking System
  kind: internal
  description: Accounts, balances and account activity
  evidence: fictional brief
- name: Bank Identity Provider
  kind: internal
  description: Sign-in for customers and staff
  evidence: fictional brief
- name: Account Validation Service
  kind: vendor
  description: Confirms that a payee owns a bank account
  evidence: fictional brief
- name: ACH Operator
  kind: partner
  description: Clears ACH files and returns
  evidence: fictional brief
- name: Instant Payment Networks
  kind: partner
  description: RTP and FedNow payments in seconds
  evidence: fictional brief
- name: Check Print Vendor
  kind: vendor
  description: Prints and mails checks
  evidence: fictional brief
- name: Email Delivery Service
  kind: vendor
  description: Delivers email to customers
  evidence: fictional brief
- name: SMS Gateway
  kind: vendor
  description: Delivers text messages to customers
  evidence: fictional brief
- name: Mobile Push Service
  kind: vendor
  description: Delivers push messages to the bank's app
  evidence: fictional brief
containers:
- name: Disbursement Portal
  description: Creates, approves and tracks supplier payments
  technology: React single-page app
  evidence: fictional brief
  azure_service: Azure Static Web Apps
  group: Create and approve
- name: Disbursement API
  description: Checks, stores and approves disbursements
  technology: Java, Spring Boot
  evidence: fictional brief
  azure_service: Azure Container Apps
  group: Create and approve
  components:
  - name: Disbursement Controller
    description: Accepts and submits disbursements
    technology: Spring MVC controller
    evidence: fictional brief
    code:
    - name: DisbursementController
      description: Illustrative implementation
      kind: class
      members:
      - '+create(request): Disbursement'
      - '+approve(id, approver): Disbursement'
      - '+status(id): DisbursementStatus'
      evidence: fictional brief
  - name: Approval Policy
    description: Requires a second person and enforces user limits
    technology: Spring service
    evidence: fictional brief
    code:
    - name: ApprovalPolicy
      description: Illustrative implementation
      kind: class
      members:
      - '+check(disbursement, approver): Decision'
      - '+limitFor(user): Money'
      evidence: fictional brief
  - name: Payee Validator
    description: Confirms that the payee owns the bank account
    technology: Spring service
    evidence: fictional brief
    code:
    - name: PayeeValidator
      description: Illustrative implementation
      kind: class
      members:
      - '+validate(payee): ValidationResult'
      evidence: fictional brief
  - name: Outbox Publisher
    description: Publishes each saved status change
    technology: Spring scheduler
    evidence: fictional brief
    code:
    - name: OutboxPublisher
      description: Illustrative implementation
      kind: class
      members:
      - '+publishPending(): int'
      evidence: fictional brief
- name: Payment Router
  description: Sends each approved disbursement to its payment rail
  technology: Java, Spring Boot
  evidence: fictional brief
  azure_service: Azure Container Apps
  group: Send payments
  components:
  - name: Release Listener
    description: Takes approved disbursements from the queue
    technology: Spring message listener
    evidence: fictional brief
    code:
    - name: ReleaseListener
      description: Illustrative implementation
      kind: class
      members:
      - +onApproved(event)
      evidence: fictional brief
  - name: Rail Selector
    description: Chooses ACH, instant payment or check
    technology: Spring service
    evidence: fictional brief
    code:
    - name: RailSelector
      description: Illustrative implementation
      kind: class
      members:
      - '+select(disbursement): RailClient'
      evidence: fictional brief
    - name: RailClient
      description: Illustrative implementation
      kind: interface
      members:
      - '+send(disbursement): RailReceipt'
      evidence: fictional brief
  - name: Instant Payment Client
    description: Sends payments that settle in seconds
    technology: Spring HTTP client
    evidence: fictional brief
    code:
    - name: InstantPaymentClient
      description: Illustrative implementation
      kind: class
      members:
      - '+send(disbursement): RailReceipt'
      evidence: fictional brief
  - name: Check Order Client
    description: Orders printed checks
    technology: Spring HTTP client
    evidence: fictional brief
    code:
    - name: CheckOrderClient
      description: Illustrative implementation
      kind: class
      members:
      - '+send(disbursement): RailReceipt'
      evidence: fictional brief
- name: ACH Batch Job
  description: Builds ACH files and reads returns
  technology: Java, Spring Batch
  evidence: fictional brief
  azure_service: Azure Container Apps
  group: Send payments
- name: Disbursement Database
  description: Disbursements, payees, approvals and outbox
  technology: PostgreSQL
  evidence: fictional brief
  azure_service: Azure Database for PostgreSQL
  group: Create and approve
- name: Disbursement Events
  description: Topic of disbursement status changes
  technology: Topic
  evidence: fictional brief
  azure_service: Azure Event Grid
  group: Send payments
- name: Release Queue
  description: Holds approved disbursements for the router
  technology: Queue
  evidence: fictional brief
  azure_service: Azure Service Bus
  group: Send payments
- name: ACH File Store
  description: ACH files sent and returns received
  technology: Object storage
  evidence: fictional brief
  azure_service: Storage Accounts
  group: Send payments
- name: Alert Center
  description: Sets alert preferences and shows sent alerts
  technology: React single-page app
  evidence: fictional brief
  azure_service: Azure Static Web Apps
  group: Manage alerts
- name: Alert API
  description: Serves alert preferences and history
  technology: Java, Spring Boot
  evidence: fictional brief
  azure_service: Azure Container Apps
  group: Manage alerts
- name: Alert Intake
  description: Holds disbursement events and account activity
  technology: Queue
  evidence: fictional brief
  azure_service: Azure Service Bus
  group: Decide alerts
- name: Alert Processor
  description: Matches events to each customer's alert rules
  technology: Java, Spring Boot
  evidence: fictional brief
  azure_service: Azure Container Apps
  group: Decide alerts
  components:
  - name: Event Listener
    description: Takes events from the intake
    technology: Spring message listener
    evidence: fictional brief
    code:
    - name: EventListener
      description: Illustrative implementation
      kind: class
      members:
      - +onEvent(event)
      evidence: fictional brief
  - name: Duplicate Filter
    description: Drops events that are already handled
    technology: Spring service
    evidence: fictional brief
    code:
    - name: DuplicateFilter
      description: Illustrative implementation
      kind: class
      members:
      - '+claim(eventId): boolean'
      - +complete(eventId)
      evidence: fictional brief
  - name: Rule Evaluator
    description: Applies the customer's rules and preferences
    technology: Spring service
    evidence: fictional brief
    code:
    - name: RuleEvaluator
      description: Illustrative implementation
      kind: class
      members:
      - '+evaluate(event): List<Alert>'
      evidence: fictional brief
    - name: AlertRule
      description: Illustrative implementation
      kind: interface
      members:
      - '+matches(event, activity): boolean'
      evidence: fictional brief
- name: Alert Store
  description: Preferences, recent activity and delivery history
  technology: NoSQL store
  evidence: fictional brief
  azure_service: Azure Cosmos DB
  group: Decide alerts
- name: Alert Queue
  description: Holds alerts that are ready to send
  technology: Queue
  evidence: fictional brief
  azure_service: Azure Service Bus
  group: Deliver alerts
- name: Notification Sender
  description: Sends alerts by email, SMS and push
  technology: Java, Spring Boot
  evidence: fictional brief
  azure_service: Azure Container Apps
  group: Deliver alerts
  components:
  - name: Alert Listener
    description: Takes alerts from the queue
    technology: Spring message listener
    evidence: fictional brief
    code:
    - name: AlertListener
      description: Illustrative implementation
      kind: class
      members:
      - +onAlert(alert)
      evidence: fictional brief
  - name: Channel Router
    description: Sends an alert on each chosen channel
    technology: Spring service
    evidence: fictional brief
    code:
    - name: ChannelRouter
      description: Illustrative implementation
      kind: class
      members:
      - '+send(alert): List<DeliveryResult>'
      evidence: fictional brief
  - name: Delivery Recorder
    description: Saves the result of each delivery
    technology: Spring service
    evidence: fictional brief
    code:
    - name: DeliveryRecorder
      description: Illustrative implementation
      kind: class
      members:
      - +record(result)
      evidence: fictional brief
flows:
- from: Payment Preparer
  to: Disbursement Portal
  description: Creates disbursements
  technology: HTTPS
  evidence: fictional brief
  order: 1
- from: Payment Approver
  to: Disbursement Portal
  description: Approves disbursements
  technology: HTTPS
  evidence: fictional brief
- from: Payment Operations
  to: Disbursement Portal
  description: Works returned payments
  technology: HTTPS
  evidence: fictional brief
- from: Disbursement Portal
  to: Bank Identity Provider
  description: Signs in users
  technology: OpenID Connect
  evidence: fictional brief
- from: Disbursement Portal
  to: Disbursement Controller
  description: Submits and approves
  technology: HTTPS
  evidence: fictional brief
  order: 2
- from: Disbursement Controller
  to: Payee Validator
  description: Checks the payee
  technology: in-process
  evidence: fictional brief
- from: Payee Validator
  to: Account Validation Service
  description: Confirms the payee account
  technology: HTTPS
  evidence: fictional brief
- from: Disbursement Controller
  to: Approval Policy
  description: Requires a second person
  technology: in-process
  evidence: fictional brief
- from: Approval Policy
  to: Disbursement Database
  description: Records approvals
  technology: SQL
  evidence: fictional brief
- from: Disbursement Controller
  to: Core Banking System
  description: Debits the business account
  technology: HTTPS
  evidence: fictional brief
- from: Disbursement Controller
  to: Disbursement Database
  description: Saves disbursements
  technology: SQL
  evidence: fictional brief
- from: Outbox Publisher
  to: Disbursement Database
  description: Reads the outbox
  technology: SQL
  evidence: fictional brief
- from: Outbox Publisher
  to: Disbursement Events
  description: Publishes status changes
  technology: events
  evidence: fictional brief
  order: 3
- from: Disbursement Events
  to: Release Queue
  description: Delivers approvals
  technology: events
  evidence: fictional brief
- from: Release Queue
  to: Release Listener
  description: Delivers approvals
  technology: events
  evidence: fictional brief
- from: Release Listener
  to: Rail Selector
  description: Passes the disbursement
  technology: in-process
  evidence: fictional brief
- from: RailSelector
  to: RailClient
  description: Returns the client to use
  technology: in-process
  evidence: fictional brief
- from: Rail Selector
  to: Disbursement Database
  description: Records rail and status
  technology: SQL
  evidence: fictional brief
- from: Rail Selector
  to: Instant Payment Client
  description: Sends urgent payments
  technology: in-process
  evidence: fictional brief
- from: Rail Selector
  to: Check Order Client
  description: Orders checks
  technology: in-process
  evidence: fictional brief
- from: Instant Payment Client
  to: Instant Payment Networks
  description: Sends instant payments
  technology: ISO 20022
  evidence: fictional brief
- from: Check Order Client
  to: Check Print Vendor
  description: Orders printed checks
  technology: HTTPS
  evidence: fictional brief
- from: ACH window closes
  to: ACH Batch Job
  description: Starts the ACH batch
  technology: schedule
  evidence: fictional brief
- from: ACH Batch Job
  to: Disbursement Database
  description: Updates ACH payments
  technology: SQL
  evidence: fictional brief
- from: ACH Batch Job
  to: ACH File Store
  description: Archives files and returns
  technology: object API
  evidence: fictional brief
- from: ACH Batch Job
  to: ACH Operator
  description: Exchanges ACH files
  technology: SFTP
  evidence: fictional brief
- from: Disbursement Events
  to: Alert Intake
  description: Delivers status changes
  technology: events
  evidence: fictional brief
  order: 4
- from: Core Banking System
  to: Alert Intake
  description: Publishes account activity
  technology: events
  evidence: fictional brief
- from: Alert Intake
  to: Event Listener
  description: Delivers events
  technology: events
  evidence: fictional brief
  order: 5
- from: Event Listener
  to: Duplicate Filter
  description: Drops repeated events
  technology: in-process
  evidence: fictional brief
- from: Duplicate Filter
  to: Alert Store
  description: Claims each event
  technology: row API
  evidence: fictional brief
- from: Event Listener
  to: Rule Evaluator
  description: Passes new events
  technology: in-process
  evidence: fictional brief
- from: RuleEvaluator
  to: AlertRule
  description: Tests each rule
  technology: in-process
  evidence: fictional brief
- from: Rule Evaluator
  to: Alert Store
  description: Reads rules, updates activity
  technology: row API
  evidence: fictional brief
- from: Rule Evaluator
  to: Alert Queue
  description: Queues alerts
  technology: events
  evidence: fictional brief
  order: 6
- from: Alert Queue
  to: Alert Listener
  description: Delivers alerts
  technology: events
  evidence: fictional brief
  order: 7
- from: Alert Listener
  to: Channel Router
  description: Passes the alert
  technology: in-process
  evidence: fictional brief
- from: Channel Router
  to: Email Delivery Service
  description: Sends email
  technology: HTTPS
  evidence: fictional brief
  order: 8
- from: Channel Router
  to: SMS Gateway
  description: Sends text messages
  technology: HTTPS
  evidence: fictional brief
- from: Channel Router
  to: Mobile Push Service
  description: Sends push messages
  technology: HTTPS
  evidence: fictional brief
- from: Channel Router
  to: Delivery Recorder
  description: Reports each result
  technology: in-process
  evidence: fictional brief
- from: Delivery Recorder
  to: Alert Store
  description: Saves delivery history
  technology: row API
  evidence: fictional brief
- from: Banking Customer
  to: Alert Center
  description: Sets alert preferences
  technology: HTTPS
  evidence: fictional brief
- from: Alert Center
  to: Bank Identity Provider
  description: Signs in customers
  technology: OpenID Connect
  evidence: fictional brief
- from: Alert Center
  to: Alert API
  description: Loads and saves preferences
  technology: HTTPS
  evidence: fictional brief
- from: Alert API
  to: Alert Store
  description: Reads and writes preferences
  technology: row API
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
    - id: production-disbursements
      provider: azure
      name: Wrenfield disbursements subscription
      type: subscription
      children:
      - id: production-disbursements-rg
        name: rg-disbursements
        type: resource-group
        infrastructure:
        - name: Payments Front Door
          role: cdn
          technology: with WAF policy
          azure_service: Azure Front Door
        children:
        - id: production-disbursements-centralus
          name: centralus (database writer)
          type: region
        - id: production-disbursements-eastus2
          name: eastus2 (database standby)
          type: region
    - id: production-alerts
      provider: azure
      name: Wrenfield alerts subscription
      type: subscription
      children:
      - id: production-alerts-rg
        name: rg-alerts
        type: resource-group
        infrastructure:
        - name: Alerts Front Door
          role: cdn
          technology: with WAF policy
          azure_service: Azure Front Door
        children:
        - id: production-alerts-centralus
          name: centralus
          type: region
        - id: production-alerts-eastus2
          name: eastus2
          type: region
    placements:
    - element: Disbursement API
      node: production-disbursements-centralus
      groups:
      - centralus
    - element: Payment Router
      node: production-disbursements-centralus
      groups:
      - centralus
    - element: Disbursement Events
      node: production-disbursements-centralus
      groups:
      - centralus
    - element: Release Queue
      node: production-disbursements-centralus
      groups:
      - centralus
    - element: Disbursement Database
      node: production-disbursements-centralus
      groups:
      - centralus
      - eastus2
    - element: ACH Batch Job
      node: production-disbursements-centralus
      groups:
      - centralus
    - element: ACH File Store
      node: production-disbursements-centralus
      groups:
      - centralus
    - element: Disbursement API
      node: production-disbursements-eastus2
      groups:
      - eastus2
    - element: Payment Router
      node: production-disbursements-eastus2
      groups:
      - eastus2
    - element: Disbursement Events
      node: production-disbursements-eastus2
      groups:
      - eastus2
    - element: Release Queue
      node: production-disbursements-eastus2
      groups:
      - eastus2
    - element: Disbursement Database
      node: production-disbursements-eastus2
    - element: Disbursement Portal
      node: production-disbursements-rg
      groups:
      - centralus
      - eastus2
    - element: Alert API
      node: production-alerts-centralus
      groups:
      - centralus
    - element: Alert Processor
      node: production-alerts-centralus
      groups:
      - centralus
    - element: Notification Sender
      node: production-alerts-centralus
      groups:
      - centralus
    - element: Alert Intake
      node: production-alerts-centralus
      groups:
      - centralus
    - element: Alert Queue
      node: production-alerts-centralus
      groups:
      - centralus
    - element: Alert API
      node: production-alerts-eastus2
      groups:
      - eastus2
    - element: Alert Processor
      node: production-alerts-eastus2
      groups:
      - eastus2
    - element: Notification Sender
      node: production-alerts-eastus2
      groups:
      - eastus2
    - element: Alert Intake
      node: production-alerts-eastus2
      groups:
      - eastus2
    - element: Alert Queue
      node: production-alerts-eastus2
      groups:
      - eastus2
    - element: Alert Center
      node: production-alerts-rg
      groups:
      - centralus
      - eastus2
    - element: Alert Store
      node: production-alerts-rg
      groups:
      - centralus
      - eastus2
    links:
    - from: Payment Preparer
      to: Payments Front Door
      description: Opens the app
      technology: HTTPS
    - from: Payment Approver
      to: Payments Front Door
      description: Opens the app
      technology: HTTPS
    - from: Payment Operations
      to: Payments Front Door
      description: Opens the app
      technology: HTTPS
    - from: Payments Front Door
      to: Disbursement Portal
      description: Serves the app
      technology: HTTPS
    - from: Disbursement Portal
      to: Payments Front Door
      description: Calls the API
      technology: HTTPS
    - from: Payments Front Door
      to: Disbursement API
      description: Forwards API requests
      technology: HTTPS
    - from: production-disbursements-centralus
      to: production-disbursements-eastus2
      description: Replicates the database
    - from: Banking Customer
      to: Alerts Front Door
      description: Opens the app
      technology: HTTPS
    - from: Alerts Front Door
      to: Alert Center
      description: Serves the app
      technology: HTTPS
    - from: Alert Center
      to: Alerts Front Door
      description: Calls the API
      technology: HTTPS
    - from: Alerts Front Door
      to: Alert API
      description: Forwards API requests
      technology: HTTPS
  - name: Region failover
    id: region-failover
    nodes:
    - id: region-failover-disbursements
      provider: azure
      name: Wrenfield disbursements subscription
      type: subscription
      children:
      - id: region-failover-disbursements-rg
        name: rg-disbursements
        type: resource-group
        infrastructure:
        - name: Payments Front Door
          role: cdn
          technology: with WAF policy
          azure_service: Azure Front Door
        children:
        - id: region-failover-disbursements-eastus2
          name: eastus2 (database writer)
          type: region
    - id: region-failover-alerts
      provider: azure
      name: Wrenfield alerts subscription
      type: subscription
      children:
      - id: region-failover-alerts-rg
        name: rg-alerts
        type: resource-group
        infrastructure:
        - name: Alerts Front Door
          role: cdn
          technology: with WAF policy
          azure_service: Azure Front Door
        children:
        - id: region-failover-alerts-eastus2
          name: eastus2
          type: region
    placements:
    - element: Disbursement API
      node: region-failover-disbursements-eastus2
      groups:
      - eastus2
    - element: Payment Router
      node: region-failover-disbursements-eastus2
      groups:
      - eastus2
    - element: Disbursement Events
      node: region-failover-disbursements-eastus2
      groups:
      - eastus2
    - element: Release Queue
      node: region-failover-disbursements-eastus2
      groups:
      - eastus2
    - element: Disbursement Database
      node: region-failover-disbursements-eastus2
      groups:
      - eastus2
    - element: ACH Batch Job
      node: region-failover-disbursements-eastus2
      groups:
      - eastus2
    - element: ACH File Store
      node: region-failover-disbursements-eastus2
      groups:
      - eastus2
    - element: Disbursement Portal
      node: region-failover-disbursements-rg
      groups:
      - eastus2
    - element: Alert API
      node: region-failover-alerts-eastus2
      groups:
      - eastus2
    - element: Alert Processor
      node: region-failover-alerts-eastus2
      groups:
      - eastus2
    - element: Notification Sender
      node: region-failover-alerts-eastus2
      groups:
      - eastus2
    - element: Alert Intake
      node: region-failover-alerts-eastus2
      groups:
      - eastus2
    - element: Alert Queue
      node: region-failover-alerts-eastus2
      groups:
      - eastus2
    - element: Alert Center
      node: region-failover-alerts-rg
      groups:
      - eastus2
    - element: Alert Store
      node: region-failover-alerts-rg
      groups:
      - eastus2
    links:
    - from: Payment Preparer
      to: Payments Front Door
      description: Opens the app
      technology: HTTPS
    - from: Payment Approver
      to: Payments Front Door
      description: Opens the app
      technology: HTTPS
    - from: Payment Operations
      to: Payments Front Door
      description: Opens the app
      technology: HTTPS
    - from: Payments Front Door
      to: Disbursement Portal
      description: Serves the app
      technology: HTTPS
    - from: Disbursement Portal
      to: Payments Front Door
      description: Calls the API
      technology: HTTPS
    - from: Payments Front Door
      to: Disbursement API
      description: Forwards API requests
      technology: HTTPS
    - from: Banking Customer
      to: Alerts Front Door
      description: Opens the app
      technology: HTTPS
    - from: Alerts Front Door
      to: Alert Center
      description: Serves the app
      technology: HTTPS
    - from: Alert Center
      to: Alerts Front Door
      description: Calls the API
      technology: HTTPS
    - from: Alerts Front Door
      to: Alert API
      description: Forwards API requests
      technology: HTTPS
```
