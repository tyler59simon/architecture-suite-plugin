# Architecture plan

Drafted by bounded static analysis. Review candidate boundaries and gaps before publishing.

```yaml
schema_version: architecture-plan/v1
system:
  name: Imported Infrastructure
  description: Reviewable infrastructure candidates
  classification: Internal
  scope: Imported declarations; ownership requires review
containers:
- name: input-0-aws-autoscaling-group-web
  description: aws_autoscaling_group
  technology: aws_autoscaling_group
  evidence: examples/cli-features/infrastructure-inputs/aws-terraform-plan.json
  status: inferred
- name: input-0-aws-ecs-service-worker
  description: aws_ecs_service
  technology: aws_ecs_service
  evidence: examples/cli-features/infrastructure-inputs/aws-terraform-plan.json
  status: inferred
- name: input-0-aws-db-subnet-group-orders
  description: aws_db_subnet_group
  technology: aws_db_subnet_group
  evidence: examples/cli-features/infrastructure-inputs/aws-terraform-plan.json
  status: inferred
- name: input-0-aws-db-instance-orders
  description: aws_db_instance
  technology: aws_db_instance
  evidence: examples/cli-features/infrastructure-inputs/aws-terraform-plan.json
  status: inferred
flows:
- from: input-0-aws-db-instance-orders
  to: input-0-aws-db-subnet-group-orders
  description: explicit-reference
  evidence: examples/cli-features/infrastructure-inputs/aws-terraform-plan.json
  status: inferred
assumptions: []
gaps:
- 'AWS account: the input does not name it; rename the `AWS account` node'
- 'input-0-aws-autoscaling-group-web: 2 instances across 2 subnets; the count per
  subnet is not stated'
- input-0-aws-db-subnet-group-orders refers to input-0-aws-subnet-app-a, input-0-aws-subnet-app-b,
  now in the deployment; place or link it by hand
deployment:
  provider: aws
  nodes:
  - id: aws-account
    name: AWS account
    type: account
    children:
    - id: aws-region-eu-west-1
      name: eu-west-1
      type: region
      children:
      - id: input-0-aws-vpc-main
        name: input-0-aws-vpc-main
        type: vpc
        infrastructure:
        - id: input-0-aws-lb-web
          name: input-0-aws-lb-web
          role: load-balancer
          status: inferred
          aws_service: Elastic Load Balancing
        children:
        - id: zone-input-0-aws-vpc-main-eu-west-1a
          name: eu-west-1a
          type: availability-zone
          children:
          - id: input-0-aws-subnet-app-a
            name: input-0-aws-subnet-app-a
            type: subnet
            children:
            - id: ee-input-0-aws-subnet-app-a-input-0-aws-autoscaling-group-web
              name: input-0-aws-autoscaling-group-web instances
              type: execution-environment
            - id: ee-input-0-aws-subnet-app-a-input-0-aws-ecs-service-worker
              name: input-0-aws-ecs-service-worker tasks
              type: execution-environment
              instances: 3
        - id: zone-input-0-aws-vpc-main-eu-west-1b
          name: eu-west-1b
          type: availability-zone
          children:
          - id: input-0-aws-subnet-app-b
            name: input-0-aws-subnet-app-b
            type: subnet
            children:
            - id: ee-input-0-aws-subnet-app-b-input-0-aws-autoscaling-group-web
              name: input-0-aws-autoscaling-group-web instances
              type: execution-environment
  placements:
  - element: input-0-aws-autoscaling-group-web
    node: ee-input-0-aws-subnet-app-a-input-0-aws-autoscaling-group-web
    groups:
    - eu-west-1a
  - element: input-0-aws-autoscaling-group-web
    node: ee-input-0-aws-subnet-app-b-input-0-aws-autoscaling-group-web
    groups:
    - eu-west-1b
  - element: input-0-aws-ecs-service-worker
    node: ee-input-0-aws-subnet-app-a-input-0-aws-ecs-service-worker
    groups:
    - eu-west-1a
    - eu-west-1b
  links:
  - from: input-0-aws-lb-web
    to: input-0-aws-autoscaling-group-web
    description: Routes requests
```
