# Plan fidelity

```json
{
  "declared": {
    "elements": 26,
    "element_types": {
      "code": 4,
      "component": 4,
      "container": 11,
      "person": 3,
      "software_system": 4
    },
    "flows": 20,
    "views": 8
  },
  "compiled": {
    "elements": 26,
    "element_types": {
      "code": 4,
      "component": 4,
      "container": 11,
      "person": 3,
      "software_system": 4
    },
    "flows": 20,
    "arrows": 45,
    "views": 8
  },
  "merged": [
    "system-context-r2: flow-2, flow-3"
  ],
  "dropped": [],
  "unviewed": [],
  "views": [
    "system-context",
    "containers",
    "component-dispatch-service",
    "component-rider-gateway",
    "code-auth-middleware",
    "code-fare-pricer",
    "code-matching-engine",
    "code-trip-controller"
  ],
  "per_view": {
    "system-context": {
      "elements": 7,
      "arrows": 6,
      "hidden_flows": 13
    },
    "containers": {
      "elements": 17,
      "arrows": 20,
      "hidden_flows": 0
    },
    "component-dispatch-service": {
      "elements": 7,
      "arrows": 6,
      "hidden_flows": 0
    },
    "component-rider-gateway": {
      "elements": 7,
      "arrows": 5,
      "hidden_flows": 0
    },
    "code-auth-middleware": {
      "elements": 2,
      "arrows": 1,
      "hidden_flows": 0
    },
    "code-fare-pricer": {
      "elements": 2,
      "arrows": 1,
      "hidden_flows": 0
    },
    "code-matching-engine": {
      "elements": 5,
      "arrows": 4,
      "hidden_flows": 0
    },
    "code-trip-controller": {
      "elements": 3,
      "arrows": 2,
      "hidden_flows": 0
    }
  },
  "lossless": true,
  "augmented": false,
  "layout": {
    "ok": true,
    "diagrams": {
      "05-overview/overview-small-multiples": {
        "findings": [],
        "warnings": [],
        "crossings": 3,
        "bends": 60,
        "detour_excess_max": 1330,
        "label_reach_max": 644,
        "aspect_ratio": 1.527,
        "score": 481.5270126874279,
        "advisories": [
          "Dense view; split by scope or use small-multiples"
        ]
      },
      "05-overview/overview-complete": {
        "findings": [],
        "warnings": [],
        "crossings": 10,
        "bends": 36,
        "detour_excess_max": 152,
        "label_reach_max": 478,
        "aspect_ratio": 1.835,
        "score": 1109.8354236769653,
        "advisories": []
      }
    }
  },
  "advisories": []
}
```
