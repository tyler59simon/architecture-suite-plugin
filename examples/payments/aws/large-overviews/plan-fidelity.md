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
      "05-overview/overview-progressive": {
        "findings": [],
        "crossings": 2,
        "bends": 54,
        "aspect_ratio": 3.458,
        "score": 365.4584492350487,
        "advisories": [
          "Dense view; split by scope or use small-multiples"
        ]
      },
      "05-overview/overview-small-multiples": {
        "findings": [],
        "crossings": 8,
        "bends": 104,
        "aspect_ratio": 1.127,
        "score": 1113.1270343857072,
        "advisories": [
          "Dense view; split by scope or use small-multiples"
        ]
      },
      "05-overview/overview-complete": {
        "findings": [],
        "crossings": 3,
        "bends": 52,
        "aspect_ratio": 3.608,
        "score": 459.60800190521553,
        "advisories": [
          "Dense view; split by scope or use small-multiples"
        ]
      }
    }
  },
  "advisories": []
}
```
