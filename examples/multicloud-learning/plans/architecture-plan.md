# Architecture plan

Drafted by bounded static analysis. Review candidate boundaries and gaps before publishing.

```yaml
schema_version: architecture-plan/v1
system:
  name: Quillmoor Learning
  description: Online courses with personalised recommendations and learning analytics
  classification: Synthetic, non-production example
  scope: Illustrative course delivery on AWS and insights on Google Cloud
people:
- name: Learner
  description: Takes courses and watches lessons
  evidence: fictional brief
- name: Instructor
  description: Writes and publishes courses
  evidence: fictional brief
- name: Data Analyst
  description: Studies engagement and course completion
  evidence: fictional brief
external_systems:
- name: Payment Provider
  description: Charges learner subscriptions
  evidence: fictional brief
containers:
- name: Course Web App
  description: Course catalogue, lesson player and instructor tools
  technology: React single-page app
  group: Course delivery
  evidence: fictional brief
  aws_service: Amazon CloudFront
- name: Course API
  description: Courses, enrolments, progress and subscriptions
  technology: Go
  group: Course delivery
  evidence: fictional brief
  aws_service: Amazon ECS
- name: Course Database
  description: Courses, learners and progress
  technology: PostgreSQL
  group: Course delivery
  evidence: fictional brief
  aws_service: Amazon Aurora
- name: Video Library
  description: Lesson videos and course files
  technology: Object storage
  group: Course delivery
  evidence: fictional brief
  aws_service: Amazon S3
- name: Recommendation Service
  description: Suggests the next course and lesson for each learner
  technology: Python
  group: Recommendations
  evidence: fictional brief
  gcp_service: Cloud Run
- name: Recommendation Model
  description: Ranks courses for a learner
  technology: Python ML model
  group: Recommendations
  evidence: fictional brief
  gcp_service: Vertex AI
- name: Activity Events
  description: Lesson, quiz and enrolment events
  technology: Event bus
  group: Learning insights
  evidence: fictional brief
  gcp_service: Pub/Sub
- name: Learning Analytics
  description: Activity history, learner features and reports
  technology: Columnar warehouse
  group: Learning insights
  evidence: fictional brief
  gcp_service: BigQuery
flows:
- from: Learner
  to: Course Web App
  description: Takes courses and watches lessons
  technology: HTTPS
  evidence: fictional brief
  order: 1
- from: Instructor
  to: Course Web App
  description: Publishes courses and lessons
  technology: HTTPS
  evidence: fictional brief
- from: Course Web App
  to: Course API
  description: Loads courses and recommendations
  technology: HTTPS
  evidence: fictional brief
  order: 2
- from: Course Web App
  to: Video Library
  description: Streams lesson videos
  technology: HTTPS
  evidence: fictional brief
- from: Course API
  to: Course Database
  description: Stores courses and progress
  technology: SQL
  evidence: fictional brief
- from: Course API
  to: Video Library
  description: Signs lesson video URLs
  technology: S3 API
  evidence: fictional brief
- from: Course API
  to: Payment Provider
  description: Charges subscriptions
  technology: HTTPS
  evidence: fictional brief
- from: Course API
  to: Recommendation Service
  description: Requests recommendations
  technology: gRPC
  evidence: fictional brief
  order: 3
- from: Course API
  to: Activity Events
  description: Publishes learning activity
  technology: Pub/Sub API
  evidence: fictional brief
  order: 5
- from: Activity Events
  to: Learning Analytics
  description: Writes activity to tables
  technology: BigQuery subscription
  evidence: fictional brief
  order: 6
- from: Recommendation Service
  to: Recommendation Model
  description: Gets course rankings
  technology: Vertex AI API
  evidence: fictional brief
  order: 4
- from: Recommendation Service
  to: Learning Analytics
  description: Reads learner features
  technology: SQL
  evidence: fictional brief
- from: Data Analyst
  to: Learning Analytics
  description: Runs engagement reports
  technology: SQL
  evidence: fictional brief
assumptions:
- All architecture and deployment facts in this example are fictional.
gaps: []
deployment:
  nodes:
  - name: Quillmoor AWS account
    type: account
    provider: aws
    children:
    - name: eu-west-2
      type: region
      children:
      - name: courses-vpc
        type: vpc
        infrastructure:
        - name: Public ALB
          role: load-balancer
          aws_service: Elastic Load Balancing
        - name: AWS VPN gateway
          role: vpn-gateway
          aws_service: AWS Site-to-Site VPN
        children:
        - name: app-subnet
          type: subnet
        - name: data-subnet
          type: subnet
  - name: quillmoor-insights
    type: project
    provider: gcp
    children:
    - name: europe-west2
      type: region
    - name: insights-vpc
      type: vpc
      infrastructure:
      - name: Cloud VPN gateway
        role: vpn-gateway
        gcp_service: Cloud VPN
      - name: Internal Application Load Balancer
        role: load-balancer
        technology: Serverless NEG, HTTP/2
        gcp_service: Cloud Load Balancing
  placements:
  - element: Course Web App
    node: Quillmoor AWS account
    groups:
    - aws
  - element: Course API
    node: app-subnet
    groups:
    - aws
  - element: Course Database
    node: data-subnet
    groups:
    - aws
  - element: Video Library
    node: eu-west-2
    groups:
    - aws
  - element: Recommendation Service
    node: europe-west2
    groups:
    - gcp
  - element: Recommendation Model
    node: europe-west2
    groups:
    - gcp
  - element: Activity Events
    node: quillmoor-insights
    groups:
    - gcp
  - element: Learning Analytics
    node: europe-west2
    groups:
    - gcp
  links:
  - from: Course Web App
    to: Public ALB
    description: Loads courses and recommendations
    technology: HTTPS
  - from: Public ALB
    to: Course API
    description: Forwards API requests
    technology: HTTPS
  - from: Course API
    to: AWS VPN gateway
    description: Sends requests and activity events
    technology: HTTPS
  - from: AWS VPN gateway
    to: Cloud VPN gateway
    description: Site-to-site tunnels
    technology: IPsec
  - from: Cloud VPN gateway
    to: Internal Application Load Balancer
    description: Forwards recommendation requests
    technology: gRPC
  - from: Internal Application Load Balancer
    to: Recommendation Service
    description: Forwards recommendation requests
    technology: gRPC
  - from: Cloud VPN gateway
    to: Activity Events
    description: Forwards activity events
    technology: Pub/Sub API
  evidence: fictional infrastructure listing
```
