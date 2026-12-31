# Plan fidelity

```json
{
  "declared": {
    "elements": 60,
    "element_types": {
      "code": 16,
      "component": 14,
      "container": 15,
      "person": 4,
      "software_system": 10,
      "trigger": 1
    },
    "flows": 46,
    "views": 20
  },
  "compiled": {
    "elements": 60,
    "element_types": {
      "code": 16,
      "component": 14,
      "container": 15,
      "person": 4,
      "software_system": 10,
      "trigger": 1
    },
    "flows": 46,
    "arrows": 78,
    "views": 20
  },
  "merged": [
    "system-context-r4: flow-4, flow-44",
    "containers-r7: flow-9, flow-11, flow-12",
    "containers-r22: flow-31, flow-34"
  ],
  "dropped": [],
  "unviewed": [],
  "views": [
    "system-context",
    "containers",
    "component-alert-processor",
    "component-disbursement-api",
    "component-notification-sender",
    "component-payment-router",
    "code-alert-listener",
    "code-approval-policy",
    "code-channel-router",
    "code-check-order-client",
    "code-delivery-recorder",
    "code-disbursement-controller",
    "code-duplicate-filter",
    "code-event-listener",
    "code-instant-payment-client",
    "code-outbox-publisher",
    "code-payee-validator",
    "code-rail-selector",
    "code-release-listener",
    "code-rule-evaluator"
  ],
  "per_view": {
    "system-context": {
      "elements": 15,
      "arrows": 15,
      "hidden_flows": 30
    },
    "containers": {
      "elements": 29,
      "arrows": 32,
      "hidden_flows": 11
    },
    "component-alert-processor": {
      "elements": 6,
      "arrows": 6,
      "hidden_flows": 1
    },
    "component-disbursement-api": {
      "elements": 9,
      "arrows": 9,
      "hidden_flows": 0
    },
    "component-notification-sender": {
      "elements": 8,
      "arrows": 7,
      "hidden_flows": 0
    },
    "component-payment-router": {
      "elements": 8,
      "arrows": 7,
      "hidden_flows": 1
    },
    "code-alert-listener": {
      "elements": 1,
      "arrows": 0,
      "hidden_flows": 0
    },
    "code-approval-policy": {
      "elements": 1,
      "arrows": 0,
      "hidden_flows": 0
    },
    "code-channel-router": {
      "elements": 1,
      "arrows": 0,
      "hidden_flows": 0
    },
    "code-check-order-client": {
      "elements": 1,
      "arrows": 0,
      "hidden_flows": 0
    },
    "code-delivery-recorder": {
      "elements": 1,
      "arrows": 0,
      "hidden_flows": 0
    },
    "code-disbursement-controller": {
      "elements": 1,
      "arrows": 0,
      "hidden_flows": 0
    },
    "code-duplicate-filter": {
      "elements": 1,
      "arrows": 0,
      "hidden_flows": 0
    },
    "code-event-listener": {
      "elements": 1,
      "arrows": 0,
      "hidden_flows": 0
    },
    "code-instant-payment-client": {
      "elements": 1,
      "arrows": 0,
      "hidden_flows": 0
    },
    "code-outbox-publisher": {
      "elements": 1,
      "arrows": 0,
      "hidden_flows": 0
    },
    "code-payee-validator": {
      "elements": 1,
      "arrows": 0,
      "hidden_flows": 0
    },
    "code-rail-selector": {
      "elements": 2,
      "arrows": 1,
      "hidden_flows": 0
    },
    "code-release-listener": {
      "elements": 1,
      "arrows": 0,
      "hidden_flows": 0
    },
    "code-rule-evaluator": {
      "elements": 2,
      "arrows": 1,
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
        "bends": 28,
        "detour_excess_max": 0,
        "label_reach_max": 144,
        "aspect_ratio": 1.048,
        "name_px_on_screen": 16,
        "score": 85.04794862779207,
        "advisories": []
      },
      "02-containers/containers": {
        "findings": [],
        "warnings": [],
        "crossings": 5,
        "bends": 64,
        "detour_excess_max": 193,
        "label_reach_max": 228,
        "aspect_ratio": 1.304,
        "name_px_on_screen": 11.7,
        "score": 693.3040338645418,
        "advisories": []
      },
      "03-components/component-alert-processor": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 8,
        "detour_excess_max": 0,
        "label_reach_max": 79,
        "aspect_ratio": 1.408,
        "name_px_on_screen": 16,
        "score": 25.407675597393194,
        "advisories": []
      },
      "03-components/component-disbursement-api": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 20,
        "detour_excess_max": 166,
        "label_reach_max": 107,
        "aspect_ratio": 1.369,
        "name_px_on_screen": 16,
        "score": 61.368951612903224,
        "advisories": []
      },
      "03-components/component-notification-sender": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 12,
        "detour_excess_max": 152,
        "label_reach_max": 69,
        "aspect_ratio": 1.017,
        "name_px_on_screen": 16,
        "score": 37.01657458563536,
        "advisories": []
      },
      "03-components/component-payment-router": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 8,
        "detour_excess_max": 0,
        "label_reach_max": 69,
        "aspect_ratio": 1.081,
        "name_px_on_screen": 16,
        "score": 25.08140703517588,
        "advisories": []
      },
      "04-code/code-alert-listener": {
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
      "04-code/code-approval-policy": {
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
      "04-code/code-channel-router": {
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
      "04-code/code-check-order-client": {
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
      "04-code/code-delivery-recorder": {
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
      "04-code/code-disbursement-controller": {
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
      "04-code/code-duplicate-filter": {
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
      "04-code/code-event-listener": {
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
      "04-code/code-instant-payment-client": {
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
      "04-code/code-outbox-publisher": {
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
      "04-code/code-payee-validator": {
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
      "04-code/code-rail-selector": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 0,
        "detour_excess_max": 0,
        "label_reach_max": 33,
        "aspect_ratio": 1.352,
        "name_px_on_screen": 16,
        "score": 1.3524590163934427,
        "advisories": []
      },
      "04-code/code-release-listener": {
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
      "04-code/code-rule-evaluator": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 0,
        "detour_excess_max": 0,
        "label_reach_max": 33,
        "aspect_ratio": 1.352,
        "name_px_on_screen": 16,
        "score": 1.3524590163934427,
        "advisories": []
      },
      "05-overview/overview-executive": {
        "findings": [],
        "warnings": [],
        "crossings": 1,
        "bends": 40,
        "detour_excess_max": 616,
        "label_reach_max": 174,
        "aspect_ratio": 1.22,
        "name_px_on_screen": 16,
        "score": 221.2200348866185,
        "advisories": []
      },
      "05-overview/overview-hierarchy": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 0,
        "detour_excess_max": 0,
        "label_reach_max": 0,
        "aspect_ratio": 1.001,
        "name_px_on_screen": 15.5,
        "score": 1.000505561172902,
        "advisories": [
          "Dense view; split by scope or use small-multiples"
        ]
      },
      "06-deployment-production/deployment-production": {
        "findings": [],
        "warnings": [
          {
            "code": "readability-text-too-small",
            "elements": [],
            "value": 9.7
          }
        ],
        "crossings": 3,
        "bends": 88,
        "detour_excess_max": 934,
        "label_reach_max": 506,
        "aspect_ratio": 1.705,
        "name_px_on_screen": 9.7,
        "score": 609.5255322492792,
        "advisories": [
          "Dense view; split by scope or use small-multiples"
        ]
      },
      "06-deployment-region-failover/deployment-region-failover": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 42,
        "detour_excess_max": 0,
        "label_reach_max": 439,
        "aspect_ratio": 1.817,
        "name_px_on_screen": 11.8,
        "score": 127.81708959088556,
        "advisories": []
      }
    }
  },
  "advisories": []
}
```
