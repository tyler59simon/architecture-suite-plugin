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
        "warnings": [
          {
            "code": "readability-text-too-small",
            "elements": [],
            "value": 6.6
          }
        ],
        "crossings": 1,
        "bends": 60,
        "detour_excess_max": 60,
        "label_reach_max": 743,
        "aspect_ratio": 4.084,
        "name_px_on_screen": 6.6,
        "score": 788.8357127842592,
        "advisories": []
      },
      "03-components/component-alert-processor": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 8,
        "detour_excess_max": 0,
        "label_reach_max": 128,
        "aspect_ratio": 3.631,
        "name_px_on_screen": 16,
        "score": 27.630901287553648,
        "advisories": []
      },
      "03-components/component-disbursement-api": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 20,
        "detour_excess_max": 114,
        "label_reach_max": 147,
        "aspect_ratio": 3.09,
        "name_px_on_screen": 15.5,
        "score": 63.09034267912772,
        "advisories": []
      },
      "03-components/component-notification-sender": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 12,
        "detour_excess_max": 60,
        "label_reach_max": 133,
        "aspect_ratio": 3.281,
        "name_px_on_screen": 14.7,
        "score": 39.2814465408805,
        "advisories": []
      },
      "03-components/component-payment-router": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 8,
        "detour_excess_max": 0,
        "label_reach_max": 136,
        "aspect_ratio": 4.268,
        "name_px_on_screen": 13.7,
        "score": 28.268060836501903,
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
        "label_reach_max": 102,
        "aspect_ratio": 2.433,
        "name_px_on_screen": 16,
        "score": 2.4329608938547485,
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
        "label_reach_max": 74,
        "aspect_ratio": 2.221,
        "name_px_on_screen": 16,
        "score": 2.2206703910614527,
        "advisories": []
      },
      "05-overview/overview-executive": {
        "findings": [],
        "warnings": [],
        "crossings": 2,
        "bends": 40,
        "detour_excess_max": 137,
        "label_reach_max": 144,
        "aspect_ratio": 3.316,
        "name_px_on_screen": 10.1,
        "score": 323.3163043478261,
        "advisories": []
      },
      "06-deployment-production/deployment-production": {
        "findings": [],
        "warnings": [
          {
            "code": "readability-label-reach",
            "elements": [
              "production-d38"
            ],
            "value": 1010
          },
          {
            "code": "readability-label-reach",
            "elements": [
              "production-d28"
            ],
            "value": 1043
          },
          {
            "code": "readability-label-reach",
            "elements": [
              "production-d26"
            ],
            "value": 1387
          },
          {
            "code": "readability-label-reach",
            "elements": [
              "production-d30"
            ],
            "value": 1043
          },
          {
            "code": "readability-text-too-small",
            "elements": [],
            "value": 3.7
          }
        ],
        "crossings": 6,
        "bends": 92,
        "detour_excess_max": 448,
        "label_reach_max": 1387,
        "aspect_ratio": 7.971,
        "name_px_on_screen": 3.7,
        "score": 1823.2505321171689,
        "advisories": [
          "Dense view; split by scope or use small-multiples",
          "Long page; consider a different direction"
        ]
      },
      "06-deployment-region-failover/deployment-region-failover": {
        "findings": [],
        "warnings": [
          {
            "code": "readability-text-too-small",
            "elements": [],
            "value": 4.6
          }
        ],
        "crossings": 0,
        "bends": 48,
        "detour_excess_max": 77,
        "label_reach_max": 760,
        "aspect_ratio": 6.742,
        "name_px_on_screen": 4.6,
        "score": 959.4732871129324,
        "advisories": [
          "Long page; consider a different direction"
        ]
      }
    }
  },
  "advisories": []
}
```
