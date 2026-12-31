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
        "label_reach_max": 78,
        "aspect_ratio": 1.244,
        "name_px_on_screen": 16,
        "score": 25.243872549019606,
        "advisories": []
      },
      "02-containers/containers": {
        "findings": [],
        "warnings": [],
        "crossings": 3,
        "bends": 30,
        "detour_excess_max": 139,
        "label_reach_max": 553,
        "aspect_ratio": 3.486,
        "name_px_on_screen": 11.5,
        "score": 393.48602620087337,
        "advisories": []
      },
      "03-components/component-dispatch-service": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 8,
        "detour_excess_max": 0,
        "label_reach_max": 79,
        "aspect_ratio": 1.281,
        "name_px_on_screen": 16,
        "score": 25.28138528138528,
        "advisories": []
      },
      "03-components/component-rider-gateway": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 6,
        "detour_excess_max": 0,
        "label_reach_max": 69,
        "aspect_ratio": 1.14,
        "name_px_on_screen": 16,
        "score": 19.14039408866995,
        "advisories": []
      },
      "04-code/code-auth-middleware": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 0,
        "detour_excess_max": 0,
        "label_reach_max": 69,
        "aspect_ratio": 1.002,
        "name_px_on_screen": 16,
        "score": 1.0015151515151515,
        "advisories": []
      },
      "04-code/code-fare-pricer": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 0,
        "detour_excess_max": 0,
        "label_reach_max": 69,
        "aspect_ratio": 1.002,
        "name_px_on_screen": 16,
        "score": 1.0015151515151515,
        "advisories": []
      },
      "04-code/code-matching-engine": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 4,
        "detour_excess_max": 0,
        "label_reach_max": 70,
        "aspect_ratio": 1.122,
        "name_px_on_screen": 16,
        "score": 13.121706398996237,
        "advisories": []
      },
      "04-code/code-trip-controller": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 2,
        "detour_excess_max": 0,
        "label_reach_max": 69,
        "aspect_ratio": 1.054,
        "name_px_on_screen": 16,
        "score": 7.053763440860215,
        "advisories": []
      },
      "05-overview/overview-executive": {
        "findings": [],
        "warnings": [],
        "crossings": 0,
        "bends": 28,
        "detour_excess_max": 528,
        "label_reach_max": 156,
        "aspect_ratio": 1.058,
        "name_px_on_screen": 16,
        "score": 85.05785714285715,
        "advisories": []
      },
      "06-deployment/deployment": {
        "findings": [],
        "warnings": [],
        "crossings": 4,
        "bends": 40,
        "detour_excess_max": 395,
        "label_reach_max": 329,
        "aspect_ratio": 2.275,
        "name_px_on_screen": 10.6,
        "score": 522.2748666457484,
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
    },
    {
      "code": "gcp-icon-unavailable",
      "message": "No modern icon for this service; it renders without an icon (the service is kept)",
      "where": "Global external load balancer",
      "severity": "advisory"
    }
  ]
}
```
