# Plan fidelity

```json
{
  "declared": {
    "elements": 51,
    "element_types": {
      "code": 13,
      "component": 12,
      "container": 16,
      "person": 4,
      "software_system": 5,
      "trigger": 1
    },
    "flows": 34,
    "views": 19
  },
  "compiled": {
    "elements": 51,
    "element_types": {
      "code": 13,
      "component": 12,
      "container": 16,
      "person": 4,
      "software_system": 5,
      "trigger": 1
    },
    "flows": 34,
    "arrows": 65,
    "views": 19
  },
  "merged": [
    "system-context-r6: flow-20, flow-30",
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
      "elements": 10,
      "arrows": 10,
      "hidden_flows": 23
    },
    "containers": {
      "elements": 25,
      "arrows": 27,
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
      "05-overview/overview-progressive": {
        "findings": [],
        "warnings": [],
        "crossings": 1,
        "bends": 56,
        "detour_excess_max": 407,
        "label_reach_max": 619,
        "aspect_ratio": 1.085,
        "name_px_on_screen": 13.1,
        "score": 269.0849578615817,
        "advisories": [
          "Dense view; split by scope or use small-multiples"
        ]
      },
      "05-overview/overview-small-multiples": {
        "findings": [],
        "warnings": [
          {
            "code": "readability-text-too-small",
            "elements": [],
            "value": 7.1
          }
        ],
        "crossings": 2,
        "bends": 96,
        "detour_excess_max": 507,
        "label_reach_max": 415,
        "aspect_ratio": 1.135,
        "name_px_on_screen": 7.1,
        "score": 919.4975940606998,
        "advisories": [
          "Dense view; split by scope or use small-multiples"
        ]
      },
      "05-overview/overview-complete": {
        "findings": [],
        "warnings": [
          {
            "code": "readability-label-reach",
            "elements": [
              "component-card-vault-r1"
            ],
            "value": 889
          },
          {
            "code": "readability-text-too-small",
            "elements": [],
            "value": 9.5
          }
        ],
        "crossings": 3,
        "bends": 50,
        "detour_excess_max": 141,
        "label_reach_max": 889,
        "aspect_ratio": 1.419,
        "name_px_on_screen": 9.5,
        "score": 531.1453404238318,
        "advisories": [
          "Dense view; split by scope or use small-multiples"
        ]
      }
    }
  },
  "advisories": []
}
```
