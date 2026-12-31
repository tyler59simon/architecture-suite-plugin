# Architecture plan

Drafted by bounded static analysis. Review candidate boundaries and gaps before publishing.

```yaml
schema_version: architecture-plan/v1
system:
  name: Telemetry Platform
  description: Takes paid telemetry jobs and processes them in the background
  classification: Synthetic, non-production example
  scope: Illustrative owned applications
people:
- name: Customer
  description: Submits requests
  evidence: fictional brief
external_systems:
- name: Payment Provider
  description: Authorizes payments
  evidence: fictional brief
containers:
- name: API
  description: Accepts customer requests
  technology: Python HTTPS
  aws_service: Amazon ECS
  evidence: fictional brief
  components:
  - name: Request Controller
    description: Validates and routes requests
    evidence: fictional brief
    code:
    - name: RequestHandler
      description: Illustrative implementation
      kind: class
      members:
      - '+handle(request): Response'
      evidence: fictional brief
    - name: RequestValidator
      description: Illustrative implementation
      kind: class
      members:
      - '+validate(request): bool'
      evidence: fictional brief
  - name: Payment Adapter
    description: Calls payment provider
    evidence: fictional brief
    code:
    - name: PaymentClient
      description: Illustrative implementation
      kind: class
      members:
      - '+authorize(order): Result'
      evidence: fictional brief
- name: Worker
  description: Processes queued requests
  technology: Go
  aws_service: AWS Lambda
  evidence: fictional brief
  components:
  - name: Fulfillment
    description: Dispatches fulfillment work
    evidence: fictional brief
    code:
    - name: FulfillmentJob
      description: Illustrative implementation
      kind: class
      members:
      - '+run(order): Result'
      evidence: fictional brief
- name: Order Queue
  description: Buffers accepted work
  technology: SQS
  aws_service: Amazon SQS
  evidence: fictional brief
- name: Order Store
  description: Persists request state
  technology: DynamoDB
  aws_service: Amazon DynamoDB
  evidence: fictional brief
flows:
- from: Customer
  to: RequestHandler
  description: Submits request
  technology: HTTPS
  evidence: fictional brief
  order: 1
- from: RequestHandler
  to: RequestValidator
  description: Validates input
  technology: method
  evidence: fictional brief
- from: RequestHandler
  to: PaymentClient
  description: Requests authorization
  technology: method
  evidence: fictional brief
- from: PaymentClient
  to: Payment Provider
  description: Authorizes payment
  technology: HTTPS
  evidence: fictional brief
  order: 2
- from: RequestHandler
  to: Order Queue
  description: Queues accepted work
  technology: SQS
  evidence: fictional brief
  order: 3
- from: Order Queue
  to: FulfillmentJob
  description: Delivers work
  technology: event
  evidence: fictional brief
  order: 4
- from: FulfillmentJob
  to: Order Store
  description: Stores result
  technology: DynamoDB
  evidence: fictional brief
  order: 5
assumptions:
- All architecture and deployment facts in this example are fictional.
gaps: []
deployment:
  evidence: fictional infrastructure listing
  nodes:
  - name: Example Account
    type: account
    children:
    - name: us-east-1
      type: region
      children:
      - name: Application VPC
        type: vpc
        infrastructure:
        - name: Public Load Balancer
          role: load-balancer
          aws_service: Elastic Load Balancing
        children:
        - name: Private Subnet
          type: subnet
  placements:
  - element: API
    node: Private Subnet
  - element: Worker
    node: us-east-1
  - element: Order Queue
    node: us-east-1
  - element: Order Store
    node: us-east-1
  links:
  - from: Customer
    to: Public Load Balancer
    description: Submits request
    technology: HTTPS
  - from: Public Load Balancer
    to: API
    description: Forwards requests
    technology: HTTPS
```
