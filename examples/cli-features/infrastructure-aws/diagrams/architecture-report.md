# Imported Infrastructure

Internal

Imported declarations; ownership requires review

## Evidence

- evidence-1: examples/cli-features/infrastructure-inputs/aws-terraform-plan.json (aws_autoscaling_group.web)
- evidence-2: examples/cli-features/infrastructure-inputs/aws-terraform-plan.json (aws_ecs_service.worker)
- evidence-3: examples/cli-features/infrastructure-inputs/aws-terraform-plan.json (aws_db_subnet_group.orders)
- evidence-4: examples/cli-features/infrastructure-inputs/aws-terraform-plan.json (aws_db_instance.orders)
- evidence-5: examples/cli-features/infrastructure-inputs/aws-terraform-plan.json
- evidence-6: examples/cli-features/infrastructure-inputs/aws-terraform-plan.json (aws_subnet.app_b)
- evidence-7: examples/cli-features/infrastructure-inputs/aws-terraform-plan.json (aws_vpc.main)
- evidence-8: examples/cli-features/infrastructure-inputs/aws-terraform-plan.json (aws_lb.web)
- evidence-9: examples/cli-features/infrastructure-inputs/aws-terraform-plan.json (aws_subnet.app_a)

## Assumptions


## Gaps

- AWS account: the input does not name it; rename the `AWS account` node
- Caller not confirmed: orders (Amazon RDS)
- input-0-aws-autoscaling-group-web: 2 instances across 2 subnets; the count per subnet is not stated
- input-0-aws-db-subnet-group-orders refers to input-0-aws-subnet-app-a, input-0-aws-subnet-app-b, now in the deployment; place or link it by hand

## Elements

| Name | Type | Technology | Cloud service | Description | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| Imported Infrastructure | software system |  |  | Reviewable infrastructure candidates |  |  |
| web (Amazon EC2 Auto Scaling) | container |  | Amazon EC2 Auto Scaling | aws_autoscaling_group | inferred | evidence-1 |
| orders (Amazon RDS) | container |  | Amazon RDS | aws_db_instance | inferred | evidence-4 |
| orders (db subnet group) | container | aws_db_subnet_group |  | aws_db_subnet_group | inferred | evidence-3 |
| worker | container |  | Amazon Elastic Container Service | aws_ecs_service | inferred | evidence-2 |

## Flows

| From | To | Description | Technology | Status | Evidence |
| --- | --- | --- | --- | --- | --- |
| orders (Amazon RDS) | orders (db subnet group) | Refers to |  | inferred | evidence-5 |

## Claim status

- inferred: 4 elements, 1 relationships (counted per view; a flow can appear at several levels)
- not stated: 1 elements, 0 relationships (counted per view; a flow can appear at several levels)

## Deployment views

- `06-deployment/`: Default (AWS)

## Where each part runs

| Environment | Part | Runs in | Status | Source |
| --- | --- | --- | --- | --- |
| Default | web (Amazon EC2 Auto Scaling) | AWS Cloud > AWS account > eu-west-1 > main (vpc) > eu-west-1a > app_a > web (Amazon EC2 Auto Scaling) instances | inferred | examples/cli-features/infrastructure-inputs/aws-terraform-plan.json (aws_autoscaling_group.web) |
| Default | web (Amazon EC2 Auto Scaling) | AWS Cloud > AWS account > eu-west-1 > main (vpc) > eu-west-1b > app_b > web (Amazon EC2 Auto Scaling) instances | inferred | examples/cli-features/infrastructure-inputs/aws-terraform-plan.json (aws_autoscaling_group.web) |
| Default | worker | AWS Cloud > AWS account > eu-west-1 > main (vpc) > eu-west-1a > app_a > worker tasks | inferred | examples/cli-features/infrastructure-inputs/aws-terraform-plan.json (aws_ecs_service.worker) |
| Default | web (load balancer) | AWS Cloud > AWS account > eu-west-1 > main (vpc) | inferred | examples/cli-features/infrastructure-inputs/aws-terraform-plan.json (aws_lb.web) |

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
      "aspect_ratio": 2.185,
      "name_px_on_screen": 16,
      "score": 2.185430463576159,
      "advisories": []
    },
    "02-containers/containers": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 55,
      "aspect_ratio": 1.403,
      "name_px_on_screen": 16,
      "score": 1.4027303754266212,
      "advisories": []
    },
    "05-overview/overview-progressive": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 0,
      "detour_excess_max": 0,
      "label_reach_max": 55,
      "aspect_ratio": 1.403,
      "name_px_on_screen": 16,
      "score": 1.4027303754266212,
      "advisories": []
    },
    "06-deployment/deployment": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 2,
      "detour_excess_max": 0,
      "label_reach_max": 164,
      "aspect_ratio": 1.223,
      "name_px_on_screen": 16,
      "score": 7.2227151730257315,
      "advisories": []
    }
  }
}
```
