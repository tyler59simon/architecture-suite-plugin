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
      "01-system-context/system-context": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 8,
        "detour_excess_max": 0,
        "label_reach_max": 124,
        "aspect_ratio": 1.032,
        "score": 25.032287822878228,
        "advisories": []
      },
      "02-containers/containers": {
        "findings": [],
        "warnings": [],
        "crossings": 3,
        "bends": 30,
        "detour_excess_max": 0,
        "label_reach_max": 644,
        "aspect_ratio": 2.6,
        "score": 392.6002826673519,
        "advisories": []
      },
      "03-components/component-dispatch-service": {
        "findings": [],
        "warnings": [],
        "crossings": 1,
        "bends": 14,
        "detour_excess_max": 99,
        "label_reach_max": 272,
        "aspect_ratio": 1.004,
        "score": 143.00414593698176,
        "advisories": []
      },
      "03-components/component-rider-gateway": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 6,
        "detour_excess_max": 0,
        "label_reach_max": 116,
        "aspect_ratio": 1.36,
        "score": 19.359880537580885,
        "advisories": []
      },
      "04-code/code-auth-middleware": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 0,
        "detour_excess_max": 0,
        "label_reach_max": 113,
        "aspect_ratio": 1.582,
        "score": 1.5818181818181818,
        "advisories": []
      },
      "04-code/code-fare-pricer": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 0,
        "detour_excess_max": 0,
        "label_reach_max": 114,
        "aspect_ratio": 1.582,
        "score": 1.5818181818181818,
        "advisories": []
      },
      "04-code/code-matching-engine": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 4,
        "detour_excess_max": 0,
        "label_reach_max": 115,
        "aspect_ratio": 1.665,
        "score": 13.66504854368932,
        "advisories": []
      },
      "04-code/code-trip-controller": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 2,
        "detour_excess_max": 0,
        "label_reach_max": 114,
        "aspect_ratio": 1.19,
        "score": 7.189842805320435,
        "advisories": []
      },
      "05-overview/overview-executive": {
        "findings": [],
        "warnings": [],
        "crossings": 3,
        "bends": 28,
        "detour_excess_max": 0,
        "label_reach_max": 235,
        "aspect_ratio": 1.109,
        "score": 385.10890849334027,
        "advisories": []
      },
      "06-deployment/deployment": {
        "findings": [],
        "warnings": [
          {
            "code": "readability-label-reach",
            "elements": [
              "default-d6"
            ],
            "value": 827
          }
        ],
        "crossings": 4,
        "bends": 32,
        "detour_excess_max": 252,
        "label_reach_max": 827,
        "aspect_ratio": 1.574,
        "score": 497.5739748496446,
        "advisories": []
      }
    }
  },
  "advisories": [
    {
      "code": "gcp-icon-unavailable",
      "message": "No modern icon for this service; it renders without an icon (the service is kept)",
      "where": "Notification Worker",
      "severity": "advisory"
    },
    {
      "code": "gcp-icon-unavailable",
      "message": "No modern icon for this service; it renders without an icon (the service is kept)",
      "where": "Event Bus",
      "severity": "advisory"
    },
    {
      "code": "gcp-icon-unavailable",
      "message": "No modern icon for this service; it renders without an icon (the service is kept)",
      "where": "Location Cache",
      "severity": "advisory"
    },
    {
      "code": "gcp-icon-unavailable",
      "message": "No modern icon for this service; it renders without an icon (the service is kept)",
      "where": "Fleet Time Series",
      "severity": "advisory"
    }
  ]
}
```
