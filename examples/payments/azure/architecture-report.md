# PayStream

Synthetic, non-production example

Illustrative owned services running on Azure

## Evidence

- evidence-1: fictional brief

## Assumptions

- All architecture and deployment facts in this example are fictional.

## Gaps


## Deployment views

- `06-deployment-dr/`: DR (Azure)
- `06-deployment-production/`: Production (Azure)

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
          "value": 2116
        }
      ],
      "crossings": 3,
      "bends": 50,
      "detour_excess_max": 2116,
      "label_reach_max": 646,
      "aspect_ratio": 1.176,
      "score": 451.175998492841,
      "advisories": []
    },
    "03-components/component-card-vault": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 2,
      "detour_excess_max": 0,
      "label_reach_max": 118,
      "aspect_ratio": 1.689,
      "score": 7.688912809472551,
      "advisories": []
    },
    "03-components/component-fraud-scoring": {
      "findings": [],
      "warnings": [],
      "crossings": 1,
      "bends": 4,
      "detour_excess_max": 78,
      "label_reach_max": 114,
      "aspect_ratio": 1.229,
      "score": 113.22865412445731,
      "advisories": []
    },
    "03-components/component-ledger-service": {
      "findings": [],
      "warnings": [],
      "crossings": 1,
      "bends": 4,
      "detour_excess_max": 0,
      "label_reach_max": 116,
      "aspect_ratio": 1.434,
      "score": 113.43360304616849,
      "advisories": []
    },
    "03-components/component-payment-orchestrator": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 14,
      "detour_excess_max": 592,
      "label_reach_max": 116,
      "aspect_ratio": 1.05,
      "score": 43.050438596491226,
      "advisories": []
    },
    "03-components/component-payments-api": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 14,
      "detour_excess_max": 0,
      "label_reach_max": 236,
      "aspect_ratio": 2.269,
      "score": 44.269340974212035,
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
      "warnings": [],
      "crossings": 3,
      "bends": 50,
      "detour_excess_max": 939,
      "label_reach_max": 492,
      "aspect_ratio": 1.153,
      "score": 451.15296771464824,
      "advisories": []
    },
    "05-overview/overview-hierarchy": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 10.748,
      "score": 10.748484848484848,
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
      "aspect_ratio": 1.391,
      "score": 1.3907815631262526,
      "advisories": []
    },
    "06-deployment-production/deployment-production": {
      "findings": [],
      "warnings": [
        {
          "code": "readability-long-detour",
          "elements": [
            "production-d18"
          ],
          "value": 2523
        },
        {
          "code": "readability-long-detour",
          "elements": [
            "production-d19"
          ],
          "value": 2551
        },
        {
          "code": "readability-label-reach",
          "elements": [
            "production-d2"
          ],
          "value": 904
        }
      ],
      "crossings": 14,
      "bends": 98,
      "detour_excess_max": 2551,
      "label_reach_max": 904,
      "aspect_ratio": 3.064,
      "score": 1697.0637344736306,
      "advisories": [
        "Dense view; split by scope or use small-multiples"
      ]
    }
  }
}
```
