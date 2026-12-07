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
          "value": 2457
        }
      ],
      "crossings": 1,
      "bends": 54,
      "detour_excess_max": 2457,
      "label_reach_max": 700,
      "aspect_ratio": 3.872,
      "score": 265.87186731067163,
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
          "value": 2080
        }
      ],
      "crossings": 7,
      "bends": 102,
      "detour_excess_max": 2080,
      "label_reach_max": 646,
      "aspect_ratio": 1.125,
      "score": 1007.1251988497307,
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
          "value": 2014
        }
      ],
      "crossings": 2,
      "bends": 52,
      "detour_excess_max": 2014,
      "label_reach_max": 785,
      "aspect_ratio": 3.761,
      "score": 359.7610855342864,
      "advisories": [
        "Dense view; split by scope or use small-multiples"
      ]
    }
  }
}
```
