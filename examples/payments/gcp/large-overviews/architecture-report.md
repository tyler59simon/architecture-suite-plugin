# PayStream

Synthetic, non-production example

Illustrative owned services running on Google Cloud

## Evidence

- evidence-1: fictional brief

## Assumptions

- All architecture and deployment facts in this example are fictional.

## Gaps


## Layout verification

```json
{
  "ok": true,
  "diagrams": {
    "05-overview/overview-progressive": {
      "findings": [],
      "warnings": [
        {
          "code": "readability-long-detour",
          "elements": [
            "component-payments-api-r3"
          ],
          "value": 2037
        }
      ],
      "crossings": 1,
      "bends": 54,
      "detour_excess_max": 2037,
      "label_reach_max": 700,
      "aspect_ratio": 3.56,
      "score": 265.56021580229725,
      "advisories": [
        "Dense view; split by scope or use small-multiples"
      ]
    },
    "05-overview/overview-small-multiples": {
      "findings": [],
      "warnings": [
        {
          "code": "readability-long-detour",
          "elements": [
            "panel-1-containers-r6"
          ],
          "value": 2116
        }
      ],
      "crossings": 7,
      "bends": 102,
      "detour_excess_max": 2116,
      "label_reach_max": 646,
      "aspect_ratio": 1.158,
      "score": 1007.1582384973079,
      "advisories": [
        "Dense view; split by scope or use small-multiples"
      ]
    },
    "05-overview/overview-complete": {
      "findings": [],
      "warnings": [
        {
          "code": "readability-long-detour",
          "elements": [
            "component-payments-api-r3"
          ],
          "value": 2050
        }
      ],
      "crossings": 3,
      "bends": 52,
      "detour_excess_max": 2050,
      "label_reach_max": 785,
      "aspect_ratio": 3.681,
      "score": 459.6808157457908,
      "advisories": [
        "Dense view; split by scope or use small-multiples"
      ]
    }
  }
}
```
