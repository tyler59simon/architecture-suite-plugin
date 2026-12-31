# Fernway Markets

Synthetic, non-production example

Illustrative store systems on premises and on AWS

## Evidence

- evidence-1: fictional brief
- evidence-2: fictional infrastructure listing

## Assumptions

- All architecture and deployment facts in this example are fictional.

## Gaps


## Elements

| Name | Type | Technology | Cloud service | Description | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| Back Office Web | container | React single-page app | Amazon CloudFront | Head-office web app for prices and promotions |  | evidence-1 |
| Card Acquirer | external software system |  |  | Authorizes card payments at the till |  | evidence-1 |
| Cashier | person |  |  | Rings up purchases at the till |  | evidence-1 |
| Catalog Service | container | Python | AWS Lambda | Prices, promotions and product data |  | evidence-1 |
| Fernway Markets | software system |  |  | Store tills, store servers and head-office sales for a grocery chain |  |  |
| Merchandiser | person |  |  | Sets prices and promotions at head office |  | evidence-1 |
| POS App | container | Kotlin on Android |  | Till software: scans items, takes payment and prints receipts |  | evidence-1 |
| Sales API | container | Java | Amazon Elastic Container Service | Receives sales from every store and serves price updates |  | evidence-1 |
| Sales Database | container | PostgreSQL | Amazon Aurora | Sales from every store |  | evidence-1 |
| Store Database | container | PostgreSQL |  | The store's copy of prices and its unsent sales |  | evidence-1 |
| Store Hub | container | Go service |  | Store server: prices, stock and a queue of sales to send when the link is down |  | evidence-1 |

## Flows

| From | To | Description | Technology | Status | Evidence |
| --- | --- | --- | --- | --- | --- |
| Cashier | POS App | 1. Rings up purchases | Touch screen |  | evidence-1 |
| POS App | Store Hub | 2. Looks up prices and records sales | HTTPS |  | evidence-1 |
| POS App | Card Acquirer | 3. Authorizes card payments | ISO 8583 over TLS |  | evidence-1 |
| Store Hub | Store Database | Reads prices and queues sales | SQL |  | evidence-1 |
| Store Hub | Sales API | 4. Sends sales, fetches prices | HTTPS |  | evidence-1 |
| Sales API | Sales Database | 5. Stores sales | SQL |  | evidence-1 |
| Sales API | Catalog Service | Reads current prices | HTTPS |  | evidence-1 |
| Merchandiser | Back Office Web | Sets prices and promotions | HTTPS |  | evidence-1 |
| Back Office Web | Catalog Service | Updates prices and promotions | HTTPS |  | evidence-1 |

## Deployment views

- `06-deployment/`: Default (AWS, on-premises)

## Where each part runs

| Environment | Part | Runs in | Status | Source |
| --- | --- | --- | --- | --- |
| Default | Back Office Web | AWS Cloud > Fernway AWS account |  | fictional infrastructure listing |
| Default | Catalog Service | AWS Cloud > Fernway AWS account > eu-west-2 |  | fictional infrastructure listing |
| Default | POS App | Fernway store > POS terminal > POS runtime |  | fictional infrastructure listing |
| Default | Sales API | AWS Cloud > Fernway AWS account > eu-west-2 > stores-vpc > app-subnet |  | fictional infrastructure listing |
| Default | Sales Database | AWS Cloud > Fernway AWS account > eu-west-2 > stores-vpc > data-subnet |  | fictional infrastructure listing |
| Default | Store Database | Fernway store > Store server |  | fictional infrastructure listing |
| Default | Store Hub | Fernway store > Store server |  | fictional infrastructure listing |
| Default | AWS VPN gateway | AWS Cloud > Fernway AWS account > eu-west-2 > stores-vpc |  | fictional infrastructure listing |
| Default | Store router | Fernway store |  | fictional infrastructure listing |

## Layout verification

```json
{
  "ok": true,
  "diagrams": {
    "01-system-context/system-context": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 2,
      "detour_excess_max": 0,
      "label_reach_max": 78,
      "aspect_ratio": 1.291,
      "name_px_on_screen": 16,
      "score": 7.290909090909091,
      "advisories": []
    },
    "02-containers/containers": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 8,
      "detour_excess_max": 0,
      "label_reach_max": 92,
      "aspect_ratio": 1.323,
      "name_px_on_screen": 16,
      "score": 25.323368211260586,
      "advisories": []
    },
    "05-overview/overview-executive": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 6,
      "detour_excess_max": 0,
      "label_reach_max": 78,
      "aspect_ratio": 1.848,
      "name_px_on_screen": 16,
      "score": 19.847701149425287,
      "advisories": []
    },
    "06-deployment/deployment": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 4,
      "detour_excess_max": 0,
      "label_reach_max": 532,
      "aspect_ratio": 3.364,
      "name_px_on_screen": 12.1,
      "score": 15.363849765258216,
      "advisories": []
    }
  }
}
```
