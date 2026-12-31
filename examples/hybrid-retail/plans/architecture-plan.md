# Architecture plan

Drafted by bounded static analysis. Review candidate boundaries and gaps before publishing.

```yaml
schema_version: architecture-plan/v1
system:
  name: Fernway Markets
  description: Store tills, store servers and head-office sales for a grocery chain
  classification: Synthetic, non-production example
  scope: Illustrative store systems on premises and on AWS
people:
- name: Cashier
  description: Rings up purchases at the till
  evidence: fictional brief
- name: Merchandiser
  description: Sets prices and promotions at head office
  evidence: fictional brief
external_systems:
- name: Card Acquirer
  description: Authorizes card payments at the till
  evidence: fictional brief
containers:
- name: POS App
  description: 'Till software: scans items, takes payment and prints receipts'
  technology: Kotlin on Android
  evidence: fictional brief
  group: Store checkout
- name: Store Hub
  description: 'Store server: prices, stock and a queue of sales to send when the
    link is down'
  technology: Go service
  evidence: fictional brief
  group: Store checkout
- name: Store Database
  description: The store's copy of prices and its unsent sales
  technology: PostgreSQL
  evidence: fictional brief
  group: Store checkout
- name: Sales API
  description: Receives sales from every store and serves price updates
  technology: Java
  evidence: fictional brief
  group: Sales
  aws_service: Amazon ECS
- name: Catalog Service
  description: Prices, promotions and product data
  technology: Python
  evidence: fictional brief
  group: Pricing
  aws_service: AWS Lambda
- name: Sales Database
  description: Sales from every store
  technology: PostgreSQL
  evidence: fictional brief
  group: Sales
  aws_service: Amazon Aurora
- name: Back Office Web
  description: Head-office web app for prices and promotions
  technology: React single-page app
  evidence: fictional brief
  group: Pricing
  aws_service: Amazon CloudFront
flows:
- from: Cashier
  to: POS App
  description: Rings up purchases
  technology: Touch screen
  evidence: fictional brief
  order: 1
- from: POS App
  to: Store Hub
  description: Looks up prices and records sales
  technology: HTTPS
  evidence: fictional brief
  order: 2
- from: POS App
  to: Card Acquirer
  description: Authorizes card payments
  technology: ISO 8583 over TLS
  evidence: fictional brief
  order: 3
- from: Store Hub
  to: Store Database
  description: Reads prices and queues sales
  technology: SQL
  evidence: fictional brief
- from: Store Hub
  to: Sales API
  description: Sends sales, fetches prices
  technology: HTTPS
  evidence: fictional brief
  order: 4
- from: Sales API
  to: Sales Database
  description: Stores sales
  technology: SQL
  evidence: fictional brief
  order: 5
- from: Sales API
  to: Catalog Service
  description: Reads current prices
  technology: HTTPS
  evidence: fictional brief
- from: Merchandiser
  to: Back Office Web
  description: Sets prices and promotions
  technology: HTTPS
  evidence: fictional brief
- from: Back Office Web
  to: Catalog Service
  description: Updates prices and promotions
  technology: HTTPS
  evidence: fictional brief
assumptions:
- All architecture and deployment facts in this example are fictional.
gaps: []
deployment:
  nodes:
  - name: Fernway AWS account
    type: account
    children:
    - name: eu-west-2
      type: region
      children:
      - name: stores-vpc
        type: vpc
        infrastructure:
        - name: AWS VPN gateway
          role: vpn-gateway
          aws_service: AWS Site-to-Site VPN
        children:
        - name: app-subnet
          type: subnet
        - name: data-subnet
          type: subnet
  - name: Fernway store
    type: off-cloud
    instances: 1..400
    infrastructure:
    - name: Store router
      role: vpn-gateway
      technology: IPsec router
    children:
    - name: Store server
      type: execution-environment
      technology: Linux
    - name: POS terminal
      type: device
      instances: 4
      children:
      - name: POS runtime
        type: execution-environment
        technology: Android
  placements:
  - element: POS App
    node: POS runtime
    groups:
    - store
  - element: Store Hub
    node: Store server
    groups:
    - store
  - element: Store Database
    node: Store server
    groups:
    - store
  - element: Sales API
    node: app-subnet
    groups:
    - cloud
  - element: Catalog Service
    node: eu-west-2
    groups:
    - cloud
  - element: Sales Database
    node: data-subnet
    groups:
    - cloud
  - element: Back Office Web
    node: Fernway AWS account
    groups:
    - cloud
  links:
  - from: Store Hub
    to: Store router
    description: Sends sales, fetches prices
    technology: HTTPS
  - from: Store router
    to: AWS VPN gateway
    description: Site-to-site tunnel
    technology: IPsec
  - from: AWS VPN gateway
    to: Sales API
    description: Forwards store traffic
    technology: HTTPS
  evidence: fictional infrastructure listing
```
