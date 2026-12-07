# PayStream

Synthetic, non-production example

Illustrative owned services running on Google Cloud

## Evidence

- evidence-1: fictional brief

## Assumptions

- All architecture and deployment facts in this example are fictional.

## Gaps


## Deployment views

- `06-deployment-dr/`: DR (Google Cloud)
- `06-deployment-production/`: Production (Google Cloud)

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
      "label_reach_max": 123,
      "aspect_ratio": 1.698,
      "score": 43.69779389543669,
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
          "value": 2378
        },
        {
          "code": "readability-label-reach",
          "elements": [
            "containers-r6"
          ],
          "value": 913
        }
      ],
      "crossings": 6,
      "bends": 52,
      "detour_excess_max": 2378,
      "label_reach_max": 913,
      "aspect_ratio": 1.235,
      "score": 757.235172143975,
      "advisories": []
    },
    "03-components/component-card-vault": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 2,
      "detour_excess_max": 0,
      "label_reach_max": 118,
      "aspect_ratio": 1.65,
      "score": 7.65016146393972,
      "advisories": []
    },
    "03-components/component-fraud-scoring": {
      "findings": [],
      "warnings": [],
      "crossings": 1,
      "bends": 4,
      "detour_excess_max": 78,
      "label_reach_max": 114,
      "aspect_ratio": 1.209,
      "score": 113.20911722141824,
      "advisories": []
    },
    "03-components/component-ledger-service": {
      "findings": [],
      "warnings": [],
      "crossings": 1,
      "bends": 4,
      "detour_excess_max": 0,
      "label_reach_max": 116,
      "aspect_ratio": 1.399,
      "score": 113.39933365064255,
      "advisories": []
    },
    "03-components/component-payment-orchestrator": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 14,
      "detour_excess_max": 592,
      "label_reach_max": 116,
      "aspect_ratio": 1.075,
      "score": 43.07467948717949,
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
      "aspect_ratio": 1.025,
      "score": 1.0248447204968945,
      "advisories": []
    },
    "04-code/code-acquirer-router": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.025,
      "score": 1.0248447204968945,
      "advisories": []
    },
    "04-code/code-balance-calculator": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.025,
      "score": 1.0248447204968945,
      "advisories": []
    },
    "04-code/code-card-tokenizer": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.025,
      "score": 1.0248447204968945,
      "advisories": []
    },
    "04-code/code-envelope-encryptor": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.025,
      "score": 1.0248447204968945,
      "advisories": []
    },
    "04-code/code-idempotency-guard": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.025,
      "score": 1.0248447204968945,
      "advisories": []
    },
    "04-code/code-journal-writer": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.025,
      "score": 1.0248447204968945,
      "advisories": []
    },
    "04-code/code-merchant-authenticator": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.025,
      "score": 1.0248447204968945,
      "advisories": []
    },
    "04-code/code-payment-intents-controller": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.025,
      "score": 1.0248447204968945,
      "advisories": []
    },
    "04-code/code-payment-state-machine": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 50,
      "aspect_ratio": 1.097,
      "score": 1.096969696969697,
      "advisories": []
    },
    "04-code/code-risk-scorer": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.025,
      "score": 1.0248447204968945,
      "advisories": []
    },
    "04-code/code-rules-engine": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.025,
      "score": 1.0248447204968945,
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
          "value": 1008
        }
      ],
      "crossings": 3,
      "bends": 50,
      "detour_excess_max": 939,
      "label_reach_max": 1008,
      "aspect_ratio": 1.079,
      "score": 451.0794665184774,
      "advisories": []
    },
    "05-overview/overview-hierarchy": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 10.476,
      "score": 10.475757575757576,
      "advisories": [
        "Dense view; split by scope or use small-multiples",
        "Long page; consider a different direction"
      ]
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
            "production-d12"
          ],
          "value": 858
        },
        {
          "code": "readability-long-detour",
          "elements": [
            "production-d17"
          ],
          "value": 2329
        },
        {
          "code": "readability-long-detour",
          "elements": [
            "production-d18"
          ],
          "value": 2108
        },
        {
          "code": "readability-label-reach",
          "elements": [
            "production-d21"
          ],
          "value": 866
        },
        {
          "code": "readability-label-reach",
          "elements": [
            "production-d8"
          ],
          "value": 889
        }
      ],
      "crossings": 20,
      "bends": 94,
      "detour_excess_max": 2329,
      "label_reach_max": 889,
      "aspect_ratio": 2.141,
      "score": 2284.1414321339507,
      "advisories": [
        "Dense view; split by scope or use small-multiples"
      ]
    }
  }
}
```
