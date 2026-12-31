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
      "05-overview/overview-progressive": {
        "findings": [],
        "warnings": [
          {
            "code": "readability-text-too-small",
            "elements": [],
            "value": 9.4
          }
        ],
        "crossings": 7,
        "bends": 88,
        "detour_excess_max": 261,
        "label_reach_max": 602,
        "aspect_ratio": 1.126,
        "name_px_on_screen": 9.4,
        "score": 1056.5265329527745,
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
            "value": 6.4
          }
        ],
        "crossings": 5,
        "bends": 140,
        "detour_excess_max": 199,
        "label_reach_max": 228,
        "aspect_ratio": 1.156,
        "name_px_on_screen": 6.4,
        "score": 1453.9019026191581,
        "advisories": [
          "Dense view; split by scope or use small-multiples"
        ]
      },
      "05-overview/overview-complete": {
        "findings": [],
        "warnings": [
          {
            "code": "readability-text-too-small",
            "elements": [],
            "value": 8.3
          }
        ],
        "crossings": 7,
        "bends": 84,
        "detour_excess_max": 261,
        "label_reach_max": 790,
        "aspect_ratio": 1.238,
        "name_px_on_screen": 8.3,
        "score": 1205.5846391489122,
        "advisories": [
          "Dense view; split by scope or use small-multiples"
        ]
      }
    }
  },
  "advisories": []
}
```
