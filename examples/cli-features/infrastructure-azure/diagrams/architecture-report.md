# Imported Infrastructure

Internal

Imported declarations; ownership requires review

## Evidence

- evidence-1: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json

## Assumptions


## Gaps

- Azure subscription: the input does not name it; rename the `Azure subscription` node
- input-0-azurerm-linux-virtual-machine-scale-set-api: 6 instances across 3 zones; the count per zone is not stated

## Claim status

- inferred: 5 elements, 0 relationships (counted per view; a flow can appear at several levels)
- not stated: 1 elements, 0 relationships (counted per view; a flow can appear at several levels)

## Deployment views

- `06-deployment/`: Default (Azure)

## Layout verification

```json
{
  "ok": true,
  "diagrams": {
    "06-deployment/deployment": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 4,
      "detour_excess_max": 0,
      "label_reach_max": 109,
      "aspect_ratio": 1.116,
      "score": 13.115822130299897,
      "advisories": []
    }
  }
}
```
