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
- id: input-0-aws-autoscaling-group-web
  name: web (Amazon EC2 Auto Scaling)
  description: aws_autoscaling_group
  aws_service: EC2 Auto Scaling
  evidence: examples/cli-features/infrastructure-inputs/aws-terraform-plan.json (aws_autoscaling_group.web)
  status: inferred
- id: input-0-aws-ecs-service-worker
  name: worker
  description: aws_ecs_service
  aws_service: Amazon Elastic Container Service
  evidence: examples/cli-features/infrastructure-inputs/aws-terraform-plan.json (aws_ecs_service.worker)
  status: inferred
- id: input-0-aws-db-subnet-group-orders
  name: orders (db subnet group)
  description: aws_db_subnet_group
  technology: aws_db_subnet_group
  evidence: examples/cli-features/infrastructure-inputs/aws-terraform-plan.json (aws_db_subnet_group.orders)
  status: inferred
- id: input-0-aws-db-instance-orders
  name: orders (Amazon RDS)
  description: aws_db_instance
  aws_service: Amazon Relational Database Service
  evidence: examples/cli-features/infrastructure-inputs/aws-terraform-plan.json (aws_db_instance.orders)
  status: inferred
flows:
- from: input-0-aws-db-instance-orders
  to: input-0-aws-db-subnet-group-orders
  description: Refers to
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
    status: unknown
    children:
    - id: aws-region-eu-west-1
      name: eu-west-1
      type: region
      evidence: examples/cli-features/infrastructure-inputs/aws-terraform-plan.json
        (aws_subnet.app_b)
      status: inferred
      children:
      - id: input-0-aws-vpc-main
        name: main (vpc)
        type: vpc
        evidence: examples/cli-features/infrastructure-inputs/aws-terraform-plan.json
          (aws_vpc.main)
        status: inferred
        infrastructure:
        - id: input-0-aws-lb-web
          name: web (load balancer)
          role: load-balancer
          evidence: examples/cli-features/infrastructure-inputs/aws-terraform-plan.json
            (aws_lb.web)
          status: inferred
          aws_service: Elastic Load Balancing
        children:
        - id: zone-input-0-aws-vpc-main-eu-west-1a
          name: eu-west-1a
          type: availability-zone
          evidence: examples/cli-features/infrastructure-inputs/aws-terraform-plan.json
            (aws_subnet.app_a)
          status: inferred
          children:
          - id: input-0-aws-subnet-app-a
            name: app_a
            type: subnet
            evidence: examples/cli-features/infrastructure-inputs/aws-terraform-plan.json
              (aws_subnet.app_a)
            status: inferred
            children:
            - id: ee-input-0-aws-subnet-app-a-input-0-aws-autoscaling-group-web
              name: web (Amazon EC2 Auto Scaling) instances
              type: execution-environment
              evidence: examples/cli-features/infrastructure-inputs/aws-terraform-plan.json
                (aws_autoscaling_group.web)
              status: inferred
            - id: ee-input-0-aws-subnet-app-a-input-0-aws-ecs-service-worker
              name: worker tasks
              type: execution-environment
              evidence: examples/cli-features/infrastructure-inputs/aws-terraform-plan.json
                (aws_ecs_service.worker)
              status: inferred
              instances: 3
        - id: zone-input-0-aws-vpc-main-eu-west-1b
          name: eu-west-1b
          type: availability-zone
          evidence: examples/cli-features/infrastructure-inputs/aws-terraform-plan.json
            (aws_subnet.app_b)
          status: inferred
          children:
          - id: input-0-aws-subnet-app-b
            name: app_b
            type: subnet
            evidence: examples/cli-features/infrastructure-inputs/aws-terraform-plan.json
              (aws_subnet.app_b)
            status: inferred
            children:
            - id: ee-input-0-aws-subnet-app-b-input-0-aws-autoscaling-group-web
              name: web (Amazon EC2 Auto Scaling) instances
              type: execution-environment
              evidence: examples/cli-features/infrastructure-inputs/aws-terraform-plan.json
                (aws_autoscaling_group.web)
              status: inferred
  placements:
  - element: input-0-aws-autoscaling-group-web
    node: ee-input-0-aws-subnet-app-a-input-0-aws-autoscaling-group-web
    evidence: examples/cli-features/infrastructure-inputs/aws-terraform-plan.json
      (aws_autoscaling_group.web)
    status: inferred
    groups:
    - eu-west-1a
  - element: input-0-aws-autoscaling-group-web
    node: ee-input-0-aws-subnet-app-b-input-0-aws-autoscaling-group-web
    evidence: examples/cli-features/infrastructure-inputs/aws-terraform-plan.json
      (aws_autoscaling_group.web)
    status: inferred
    groups:
    - eu-west-1b
  - element: input-0-aws-ecs-service-worker
    node: ee-input-0-aws-subnet-app-a-input-0-aws-ecs-service-worker
    evidence: examples/cli-features/infrastructure-inputs/aws-terraform-plan.json
      (aws_ecs_service.worker)
    status: inferred
    groups:
    - eu-west-1a
    - eu-west-1b
  links:
  - from: input-0-aws-lb-web
    to: input-0-aws-autoscaling-group-web
    description: Routes requests
```
