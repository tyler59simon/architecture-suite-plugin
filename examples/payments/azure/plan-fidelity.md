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
      "01-system-context/system-context": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 16,
        "detour_excess_max": 0,
        "label_reach_max": 146,
        "aspect_ratio": 1.251,
        "name_px_on_screen": 16,
        "score": 49.25124378109453,
        "advisories": []
      },
      "02-containers/containers": {
        "findings": [],
        "warnings": [],
        "crossings": 2,
        "bends": 44,
        "detour_excess_max": 254,
        "label_reach_max": 451,
        "aspect_ratio": 1.103,
        "name_px_on_screen": 15.4,
        "score": 333.10338137472286,
        "advisories": []
      },
      "03-components/component-card-vault": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 2,
        "detour_excess_max": 0,
        "label_reach_max": 78,
        "aspect_ratio": 1.255,
        "name_px_on_screen": 16,
        "score": 7.254641909814324,
        "advisories": []
      },
      "03-components/component-fraud-scoring": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 4,
        "detour_excess_max": 0,
        "label_reach_max": 70,
        "aspect_ratio": 1.142,
        "name_px_on_screen": 16,
        "score": 13.141796585003712,
        "advisories": []
      },
      "03-components/component-ledger-service": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 4,
        "detour_excess_max": 0,
        "label_reach_max": 69,
        "aspect_ratio": 1.258,
        "name_px_on_screen": 16,
        "score": 13.258457374830853,
        "advisories": []
      },
      "03-components/component-payment-orchestrator": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 14,
        "detour_excess_max": 507,
        "label_reach_max": 78,
        "aspect_ratio": 1.468,
        "name_px_on_screen": 16,
        "score": 43.468074656188605,
        "advisories": []
      },
      "03-components/component-payments-api": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 12,
        "detour_excess_max": 0,
        "label_reach_max": 78,
        "aspect_ratio": 1.089,
        "name_px_on_screen": 16,
        "score": 37.08929771505376,
        "advisories": []
      },
      "04-code/code-3ds-handler": {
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
      "04-code/code-acquirer-router": {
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
      "04-code/code-balance-calculator": {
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
      "04-code/code-card-tokenizer": {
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
      "04-code/code-envelope-encryptor": {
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
      "04-code/code-idempotency-guard": {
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
      "04-code/code-journal-writer": {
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
      "04-code/code-merchant-authenticator": {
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
      "04-code/code-payment-intents-controller": {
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
      "04-code/code-payment-state-machine": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 0,
        "detour_excess_max": 0,
        "label_reach_max": 42,
        "aspect_ratio": 1.218,
        "name_px_on_screen": 16,
        "score": 1.2177121771217712,
        "advisories": []
      },
      "04-code/code-risk-scorer": {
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
      "04-code/code-rules-engine": {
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
      "05-overview/overview-executive": {
        "findings": [],
        "warnings": [],
        "crossings": 3,
        "bends": 50,
        "detour_excess_max": 486,
        "label_reach_max": 161,
        "aspect_ratio": 1.074,
        "name_px_on_screen": 16,
        "score": 451.07418524871355,
        "advisories": []
      },
      "05-overview/overview-hierarchy": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 0,
        "detour_excess_max": 0,
        "label_reach_max": 0,
        "aspect_ratio": 1.267,
        "name_px_on_screen": 16,
        "score": 1.2673521850899743,
        "advisories": [
          "Dense view; split by scope or use small-multiples"
        ]
      },
      "06-deployment-dr/deployment-dr": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 0,
        "detour_excess_max": 0,
        "label_reach_max": 97,
        "aspect_ratio": 1.747,
        "name_px_on_screen": 16,
        "score": 1.7471502590673575,
        "advisories": []
      },
      "06-deployment-production/deployment-production": {
        "findings": [],
        "warnings": [
          {
            "code": "readability-text-too-small",
            "elements": [],
            "value": 9.2
          },
          {
            "code": "readability-title-crossed",
            "elements": [
              "paystream-prod",
              "production-d33"
            ]
          }
        ],
        "crossings": 6,
        "bends": 50,
        "detour_excess_max": 1394,
        "label_reach_max": 764,
        "aspect_ratio": 1.279,
        "name_px_on_screen": 9.2,
        "score": 872.5553623244336,
        "advisories": [
          "Dense view; split by scope or use small-multiples"
        ]
      }
    }
  },
  "advisories": []
}
```
