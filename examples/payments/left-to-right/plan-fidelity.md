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
        "crossings": 0,
        "bends": 14,
        "aspect_ratio": 1.82,
        "score": 43.820245979186375,
        "advisories": []
      },
      "02-containers/containers": {
        "findings": [],
        "crossings": 6,
        "bends": 54,
        "aspect_ratio": 2.921,
        "score": 764.9209216810888,
        "advisories": []
      },
      "03-components/component-card-vault": {
        "findings": [],
        "crossings": 0,
        "bends": 2,
        "aspect_ratio": 3.39,
        "score": 9.38953488372093,
        "advisories": []
      },
      "03-components/component-fraud-scoring": {
        "findings": [],
        "crossings": 1,
        "bends": 4,
        "aspect_ratio": 2.486,
        "score": 114.48613138686132,
        "advisories": []
      },
      "03-components/component-ledger-service": {
        "findings": [],
        "crossings": 1,
        "bends": 4,
        "aspect_ratio": 2.135,
        "score": 114.13545816733068,
        "advisories": []
      },
      "03-components/component-payment-orchestrator": {
        "findings": [],
        "crossings": 0,
        "bends": 14,
        "aspect_ratio": 1.896,
        "score": 43.895617529880475,
        "advisories": []
      },
      "03-components/component-payments-api": {
        "findings": [],
        "crossings": 0,
        "bends": 14,
        "aspect_ratio": 2.348,
        "score": 44.34788879096226,
        "advisories": []
      },
      "04-code/code-3ds-handler": {
        "findings": [],
        "crossings": 0,
        "bends": 0,
        "aspect_ratio": 1.243,
        "score": 1.2429378531073447,
        "advisories": []
      },
      "04-code/code-acquirer-router": {
        "findings": [],
        "crossings": 0,
        "bends": 0,
        "aspect_ratio": 1.287,
        "score": 1.286549707602339,
        "advisories": []
      },
      "04-code/code-balance-calculator": {
        "findings": [],
        "crossings": 0,
        "bends": 0,
        "aspect_ratio": 1.287,
        "score": 1.286549707602339,
        "advisories": []
      },
      "04-code/code-card-tokenizer": {
        "findings": [],
        "crossings": 0,
        "bends": 0,
        "aspect_ratio": 1.243,
        "score": 1.2429378531073447,
        "advisories": []
      },
      "04-code/code-envelope-encryptor": {
        "findings": [],
        "crossings": 0,
        "bends": 0,
        "aspect_ratio": 1.243,
        "score": 1.2429378531073447,
        "advisories": []
      },
      "04-code/code-idempotency-guard": {
        "findings": [],
        "crossings": 0,
        "bends": 0,
        "aspect_ratio": 1.243,
        "score": 1.2429378531073447,
        "advisories": []
      },
      "04-code/code-journal-writer": {
        "findings": [],
        "crossings": 0,
        "bends": 0,
        "aspect_ratio": 1.287,
        "score": 1.286549707602339,
        "advisories": []
      },
      "04-code/code-merchant-authenticator": {
        "findings": [],
        "crossings": 0,
        "bends": 0,
        "aspect_ratio": 1.243,
        "score": 1.2429378531073447,
        "advisories": []
      },
      "04-code/code-payment-intents-controller": {
        "findings": [],
        "crossings": 0,
        "bends": 0,
        "aspect_ratio": 1.202,
        "score": 1.2021857923497268,
        "advisories": []
      },
      "04-code/code-payment-state-machine": {
        "findings": [],
        "crossings": 0,
        "bends": 0,
        "aspect_ratio": 1.754,
        "score": 1.7540983606557377,
        "advisories": []
      },
      "04-code/code-risk-scorer": {
        "findings": [],
        "crossings": 0,
        "bends": 0,
        "aspect_ratio": 1.287,
        "score": 1.286549707602339,
        "advisories": []
      },
      "04-code/code-rules-engine": {
        "findings": [],
        "crossings": 0,
        "bends": 0,
        "aspect_ratio": 1.287,
        "score": 1.286549707602339,
        "advisories": []
      },
      "05-overview/overview-executive": {
        "findings": [],
        "crossings": 6,
        "bends": 48,
        "aspect_ratio": 3.147,
        "score": 747.1465592715812,
        "advisories": []
      },
      "06-aws-deployment/aws-deployment": {
        "findings": [],
        "crossings": 2,
        "bends": 32,
        "aspect_ratio": 2.42,
        "score": 298.42024691358023,
        "advisories": []
      }
    }
  },
  "advisories": []
}
```
