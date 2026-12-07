# Plan fidelity

```json
{
  "declared": {
    "elements": 50,
    "element_types": {
      "code": 13,
      "component": 12,
      "container": 16,
      "person": 4,
      "software_system": 5
    },
    "flows": 33,
    "views": 19
  },
  "compiled": {
    "elements": 50,
    "element_types": {
      "code": 13,
      "component": 12,
      "container": 16,
      "person": 4,
      "software_system": 5
    },
    "flows": 33,
    "arrows": 63,
    "views": 19
  },
  "merged": [
    "system-context-r6: flow-20, flow-29",
    "containers-r7: flow-7, flow-10"
  ],
  "dropped": [],
  "unviewed": [],
  "views": [
    "system-context",
    "containers",
    "component-card-vault",
    "component-fraud-scoring",
    "component-ledger-service",
    "component-payment-orchestrator",
    "component-payments-api",
    "code-3ds-handler",
    "code-acquirer-router",
    "code-balance-calculator",
    "code-card-tokenizer",
    "code-envelope-encryptor",
    "code-idempotency-guard",
    "code-journal-writer",
    "code-merchant-authenticator",
    "code-payment-intents-controller",
    "code-payment-state-machine",
    "code-risk-scorer",
    "code-rules-engine"
  ],
  "per_view": {
    "system-context": {
      "elements": 9,
      "arrows": 9,
      "hidden_flows": 23
    },
    "containers": {
      "elements": 24,
      "arrows": 26,
      "hidden_flows": 6
    },
    "component-card-vault": {
      "elements": 5,
      "arrows": 4,
      "hidden_flows": 0
    },
    "component-fraud-scoring": {
      "elements": 4,
      "arrows": 3,
      "hidden_flows": 0
    },
    "component-ledger-service": {
      "elements": 6,
      "arrows": 4,
      "hidden_flows": 0
    },
    "component-payment-orchestrator": {
      "elements": 9,
      "arrows": 8,
      "hidden_flows": 1
    },
    "component-payments-api": {
      "elements": 9,
      "arrows": 8,
      "hidden_flows": 0
    },
    "code-3ds-handler": {
      "elements": 1,
      "arrows": 0,
      "hidden_flows": 0
    },
    "code-acquirer-router": {
      "elements": 1,
      "arrows": 0,
      "hidden_flows": 0
    },
    "code-balance-calculator": {
      "elements": 1,
      "arrows": 0,
      "hidden_flows": 0
    },
    "code-card-tokenizer": {
      "elements": 1,
      "arrows": 0,
      "hidden_flows": 0
    },
    "code-envelope-encryptor": {
      "elements": 1,
      "arrows": 0,
      "hidden_flows": 0
    },
    "code-idempotency-guard": {
      "elements": 1,
      "arrows": 0,
      "hidden_flows": 0
    },
    "code-journal-writer": {
      "elements": 1,
      "arrows": 0,
      "hidden_flows": 0
    },
    "code-merchant-authenticator": {
      "elements": 1,
      "arrows": 0,
      "hidden_flows": 0
    },
    "code-payment-intents-controller": {
      "elements": 1,
      "arrows": 0,
      "hidden_flows": 0
    },
    "code-payment-state-machine": {
      "elements": 2,
      "arrows": 1,
      "hidden_flows": 0
    },
    "code-risk-scorer": {
      "elements": 1,
      "arrows": 0,
      "hidden_flows": 0
    },
    "code-rules-engine": {
      "elements": 1,
      "arrows": 0,
      "hidden_flows": 0
    }
  },
  "lossless": true,
  "augmented": false,
  "layout": {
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
              "production-d1"
            ],
            "value": 1414
          },
          {
            "code": "readability-long-detour",
            "elements": [
              "production-d13"
            ],
            "value": 4992
          },
          {
            "code": "readability-label-reach",
            "elements": [
              "production-d13"
            ],
            "value": 1680
          },
          {
            "code": "readability-label-reach",
            "elements": [
              "production-d14"
            ],
            "value": 1579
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
            "value": 1436
          },
          {
            "code": "readability-label-reach",
            "elements": [
              "production-d27"
            ],
            "value": 1439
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
        "detour_excess_max": 4992,
        "label_reach_max": 1680,
        "aspect_ratio": 2.825,
        "score": 2232.8247583598486,
        "advisories": [
          "Dense view; split by scope or use small-multiples"
        ]
      }
    }
  },
  "advisories": []
}
```
