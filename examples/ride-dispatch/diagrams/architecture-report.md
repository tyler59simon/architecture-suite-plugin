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
      "bends": 28,
      "detour_excess_max": 0,
      "label_reach_max": 644,
      "aspect_ratio": 2.454,
      "score": 386.45428086344896,
      "advisories": []
    },
    "03-components/component-dispatch-service": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 12,
      "detour_excess_max": 1330,
      "label_reach_max": 523,
      "aspect_ratio": 1.095,
      "score": 37.0953947368421,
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
      "aspect_ratio": 1.738,
      "score": 13.737864077669903,
      "advisories": []
    },
    "04-code/code-trip-controller": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 2,
      "detour_excess_max": 0,
      "label_reach_max": 114,
      "aspect_ratio": 1.248,
      "score": 7.2478839177750904,
      "advisories": []
    },
    "05-overview/overview-executive": {
      "findings": [],
      "warnings": [],
      "crossings": 3,
      "bends": 28,
      "detour_excess_max": 0,
      "label_reach_max": 283,
      "aspect_ratio": 1.082,
      "score": 385.08195780590717,
      "advisories": []
    },
    "05-overview/overview-progressive": {
      "findings": [],
      "warnings": [],
      "crossings": 9,
      "bends": 38,
      "detour_excess_max": 99,
      "label_reach_max": 398,
      "aspect_ratio": 2.064,
      "score": 1016.064371362457,
      "advisories": []
    },
    "05-overview/overview-hierarchy": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 5.934,
      "score": 5.9340796019900495,
      "advisories": [
        "Long page; consider a different direction"
      ]
    },
    "06-deployment/deployment": {
      "findings": [],
      "warnings": [],
      "crossings": 3,
      "bends": 32,
      "detour_excess_max": 300,
      "label_reach_max": 556,
      "aspect_ratio": 1.493,
      "score": 397.4934403457324,
      "advisories": []
    }
  }
}
```
