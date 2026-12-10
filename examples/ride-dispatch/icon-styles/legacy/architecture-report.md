# RidePulse

Synthetic, non-production example

Illustrative owned services running on Google Cloud

## Evidence

- evidence-1: fictional brief

## Assumptions

- All architecture and deployment facts in this example are fictional.

## Gaps


## Deployment views

- `06-deployment/`: Default (Google Cloud)

## Layout verification

```json
{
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
      "bends": 26,
      "detour_excess_max": 0,
      "label_reach_max": 634,
      "aspect_ratio": 2.316,
      "score": 380.31558411751206,
      "advisories": []
    },
    "03-components/component-dispatch-service": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 12,
      "detour_excess_max": 1420,
      "label_reach_max": 555,
      "aspect_ratio": 1.155,
      "score": 37.1546052631579,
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
      "aspect_ratio": 1.782,
      "score": 13.781553398058252,
      "advisories": []
    },
    "04-code/code-trip-controller": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 2,
      "detour_excess_max": 0,
      "label_reach_max": 114,
      "aspect_ratio": 1.27,
      "score": 7.269649334945586,
      "advisories": []
    },
    "05-overview/overview-executive": {
      "findings": [],
      "warnings": [],
      "crossings": 3,
      "bends": 28,
      "detour_excess_max": 0,
      "label_reach_max": 293,
      "aspect_ratio": 1.059,
      "score": 385.059428193687,
      "advisories": []
    },
    "06-deployment/deployment": {
      "findings": [],
      "warnings": [],
      "crossings": 3,
      "bends": 32,
      "detour_excess_max": 312,
      "label_reach_max": 556,
      "aspect_ratio": 1.453,
      "score": 397.4530710316864,
      "advisories": []
    }
  }
}
```
