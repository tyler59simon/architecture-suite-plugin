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
        "bends": 28,
        "detour_excess_max": 0,
        "label_reach_max": 644,
        "aspect_ratio": 2.491,
        "score": 386.49052424317006,
        "advisories": []
      },
      "03-components/component-dispatch-service": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 12,
        "detour_excess_max": 1276,
        "label_reach_max": 512,
        "aspect_ratio": 1.061,
        "score": 37.0608552631579,
        "advisories": []
      },
      "03-components/component-rider-gateway": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 6,
        "detour_excess_max": 0,
        "label_reach_max": 116,
        "aspect_ratio": 1.378,
        "score": 19.377799900447982,
        "advisories": []
      },
      "04-code/code-auth-middleware": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 0,
        "detour_excess_max": 0,
        "label_reach_max": 113,
        "aspect_ratio": 1.609,
        "score": 1.6090909090909091,
        "advisories": []
      },
      "04-code/code-fare-pricer": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 0,
        "detour_excess_max": 0,
        "label_reach_max": 114,
        "aspect_ratio": 1.609,
        "score": 1.6090909090909091,
        "advisories": []
      },
      "04-code/code-matching-engine": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 4,
        "detour_excess_max": 0,
        "label_reach_max": 115,
        "aspect_ratio": 1.687,
        "score": 13.686893203883495,
        "advisories": []
      },
      "04-code/code-trip-controller": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 2,
        "detour_excess_max": 0,
        "label_reach_max": 114,
        "aspect_ratio": 1.212,
        "score": 7.211608222490931,
        "advisories": []
      },
      "05-overview/overview-executive": {
        "findings": [],
        "warnings": [],
        "crossings": 3,
        "bends": 28,
        "detour_excess_max": 0,
        "label_reach_max": 245,
        "aspect_ratio": 1.085,
        "score": 385.0852547824615,
        "advisories": []
      },
      "06-deployment/deployment": {
        "findings": [],
        "warnings": [],
        "crossings": 4,
        "bends": 32,
        "detour_excess_max": 857,
        "label_reach_max": 434,
        "aspect_ratio": 1.646,
        "score": 497.64596608705045,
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
