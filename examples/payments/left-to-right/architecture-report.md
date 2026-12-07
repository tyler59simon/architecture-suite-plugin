# PayStream

Synthetic, non-production example

Illustrative owned services running on AWS

## Evidence

- evidence-1: fictional brief

## Assumptions

- All architecture and deployment facts in this example are fictional.

## Gaps


## Deployment views

- `06-deployment-dr/`: DR (AWS)
- `06-deployment-production/`: Production (AWS)

## Layout verification

```json
{
  "ok": true,
  "diagrams": {
    "01-system-context/system-context": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 14,
      "detour_excess_max": 0,
      "label_reach_max": 249,
      "aspect_ratio": 1.82,
      "score": 43.820245979186375,
      "advisories": []
    },
    "02-containers/containers": {
      "findings": [],
      "warnings": [
        {
          "code": "readability-long-detour",
          "elements": [
            "containers-r6"
          ],
          "value": 2652
        },
        {
          "code": "readability-label-reach",
          "elements": [
            "containers-r6"
          ],
          "value": 962
        }
      ],
      "crossings": 6,
      "bends": 54,
      "detour_excess_max": 2652,
      "label_reach_max": 962,
      "aspect_ratio": 2.921,
      "score": 764.9209216810888,
      "advisories": []
    },
    "03-components/component-card-vault": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 2,
      "detour_excess_max": 0,
      "label_reach_max": 240,
      "aspect_ratio": 3.39,
      "score": 9.38953488372093,
      "advisories": []
    },
    "03-components/component-fraud-scoring": {
      "findings": [],
      "warnings": [],
      "crossings": 1,
      "bends": 4,
      "detour_excess_max": 75,
      "label_reach_max": 238,
      "aspect_ratio": 2.486,
      "score": 114.48613138686132,
      "advisories": []
    },
    "03-components/component-ledger-service": {
      "findings": [],
      "warnings": [],
      "crossings": 1,
      "bends": 4,
      "detour_excess_max": 0,
      "label_reach_max": 236,
      "aspect_ratio": 2.135,
      "score": 114.13545816733068,
      "advisories": []
    },
    "03-components/component-payment-orchestrator": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 14,
      "detour_excess_max": 344,
      "label_reach_max": 241,
      "aspect_ratio": 1.896,
      "score": 43.895617529880475,
      "advisories": []
    },
    "03-components/component-payments-api": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 14,
      "detour_excess_max": 0,
      "label_reach_max": 236,
      "aspect_ratio": 2.348,
      "score": 44.34788879096226,
      "advisories": []
    },
    "04-code/code-3ds-handler": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.243,
      "score": 1.2429378531073447,
      "advisories": []
    },
    "04-code/code-acquirer-router": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.287,
      "score": 1.286549707602339,
      "advisories": []
    },
    "04-code/code-balance-calculator": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.287,
      "score": 1.286549707602339,
      "advisories": []
    },
    "04-code/code-card-tokenizer": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.243,
      "score": 1.2429378531073447,
      "advisories": []
    },
    "04-code/code-envelope-encryptor": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.243,
      "score": 1.2429378531073447,
      "advisories": []
    },
    "04-code/code-idempotency-guard": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.243,
      "score": 1.2429378531073447,
      "advisories": []
    },
    "04-code/code-journal-writer": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.287,
      "score": 1.286549707602339,
      "advisories": []
    },
    "04-code/code-merchant-authenticator": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.243,
      "score": 1.2429378531073447,
      "advisories": []
    },
    "04-code/code-payment-intents-controller": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.202,
      "score": 1.2021857923497268,
      "advisories": []
    },
    "04-code/code-payment-state-machine": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 173,
      "aspect_ratio": 1.754,
      "score": 1.7540983606557377,
      "advisories": []
    },
    "04-code/code-risk-scorer": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.287,
      "score": 1.286549707602339,
      "advisories": []
    },
    "04-code/code-rules-engine": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.287,
      "score": 1.286549707602339,
      "advisories": []
    },
    "05-overview/overview-executive": {
      "findings": [],
      "warnings": [
        {
          "code": "readability-label-reach",
          "elements": [
            "containers-r6"
          ],
          "value": 892
        }
      ],
      "crossings": 6,
      "bends": 48,
      "detour_excess_max": 1404,
      "label_reach_max": 892,
      "aspect_ratio": 3.147,
      "score": 747.1465592715812,
      "advisories": []
    },
    "06-deployment-dr/deployment-dr": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 188,
      "aspect_ratio": 1.48,
      "score": 1.48,
      "advisories": []
    },
    "06-deployment-production/deployment-production": {
      "findings": [],
      "warnings": [
        {
          "code": "readability-label-reach",
          "elements": [
            "production-d1"
          ],
          "value": 1428
        },
        {
          "code": "readability-long-detour",
          "elements": [
            "production-d13"
          ],
          "value": 5046
        },
        {
          "code": "readability-label-reach",
          "elements": [
            "production-d13"
          ],
          "value": 1684
        },
        {
          "code": "readability-label-reach",
          "elements": [
            "production-d14"
          ],
          "value": 1590
        },
        {
          "code": "readability-label-reach",
          "elements": [
            "production-d17"
          ],
          "value": 1047
        },
        {
          "code": "readability-label-reach",
          "elements": [
            "production-d25"
          ],
          "value": 1450
        },
        {
          "code": "readability-label-reach",
          "elements": [
            "production-d27"
          ],
          "value": 1452
        },
        {
          "code": "readability-label-reach",
          "elements": [
            "production-d28"
          ],
          "value": 1076
        },
        {
          "code": "readability-label-reach",
          "elements": [
            "production-d30"
          ],
          "value": 1089
        }
      ],
      "crossings": 19,
      "bends": 110,
      "detour_excess_max": 5046,
      "label_reach_max": 1684,
      "aspect_ratio": 2.834,
      "score": 2232.8344840007203,
      "advisories": [
        "Dense view; split by scope or use small-multiples"
      ]
    }
  }
}
```
