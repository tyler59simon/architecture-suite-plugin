# Imported Infrastructure

Internal

Imported declarations; ownership requires review

## Evidence

- evidence-1: examples/cli-features/infrastructure-inputs/aws-terraform-plan.json

## Assumptions


## Gaps

- AWS account: the input does not name it; rename the `AWS account` node
- input-0-aws-autoscaling-group-web: 2 instances across 2 subnets; the count per subnet is not stated
- input-0-aws-db-subnet-group-orders refers to input-0-aws-subnet-app-a, input-0-aws-subnet-app-b, now in the deployment; place or link it by hand

## Claim status

- inferred: 4 elements, 1 relationships (counted per view; a flow can appear at several levels)
- not stated: 1 elements, 0 relationships (counted per view; a flow can appear at several levels)

## Deployment views

- `06-deployment/`: Default (AWS)

## Layout verification

```json
{
  "ok": true,
  "diagrams": {
    "01-system-context/system-context": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 0,
      "aspect_ratio": 1.59,
      "score": 1.5903614457831325,
      "advisories": []
    },
    "02-containers/containers": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 98,
      "aspect_ratio": 1.202,
      "score": 1.2023346303501945,
      "advisories": []
    },
    "05-overview/overview-progressive": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 98,
      "aspect_ratio": 1.202,
      "score": 1.2023346303501945,
      "advisories": []
    },
    "06-deployment/deployment": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 2,
      "detour_excess_max": 0,
      "label_reach_max": 168,
      "aspect_ratio": 1.446,
      "score": 7.446412754650133,
      "advisories": []
    }
  }
}
```
