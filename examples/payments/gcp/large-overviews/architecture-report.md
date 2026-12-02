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
          "code": "readability-label-reach",
          "elements": [
            "component-card-vault-r1"
          ],
          "value": 1422
        },
        {
          "code": "readability-long-detour",
          "elements": [
            "component-payments-api-r3"
          ],
          "value": 1983
        },
        {
          "code": "readability-label-reach",
          "elements": [
            "component-payments-api-r3"
          ],
          "value": 1624
        }
      ],
      "crossings": 2,
      "bends": 54,
      "detour_excess_max": 1983,
      "label_reach_max": 1624,
      "aspect_ratio": 3.458,
      "score": 365.4584492350487,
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
          "value": 2378
        },
        {
          "code": "readability-label-reach",
          "elements": [
            "panel-1-containers-r6"
          ],
          "value": 913
        }
      ],
      "crossings": 8,
      "bends": 104,
      "detour_excess_max": 2378,
      "label_reach_max": 913,
      "aspect_ratio": 1.127,
      "score": 1113.1270343857072,
      "advisories": [
        "Dense view; split by scope or use small-multiples"
      ]
    },
    "05-overview/overview-complete": {
      "findings": [],
      "warnings": [
        {
          "code": "readability-label-reach",
          "elements": [
            "component-card-vault-r1"
          ],
          "value": 1673
        },
        {
          "code": "readability-long-detour",
          "elements": [
            "component-payments-api-r3"
          ],
          "value": 1981
        },
        {
          "code": "readability-label-reach",
          "elements": [
            "component-payments-api-r3"
          ],
          "value": 2020
        }
      ],
      "crossings": 3,
      "bends": 52,
      "detour_excess_max": 1981,
      "label_reach_max": 2020,
      "aspect_ratio": 3.608,
      "score": 459.60800190521553,
      "advisories": [
        "Dense view; split by scope or use small-multiples"
      ]
    }
  }
}
```
