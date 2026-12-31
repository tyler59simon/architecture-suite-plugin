# Quillmoor Learning

Synthetic, non-production example

Illustrative course delivery on AWS and insights on Google Cloud

## Evidence

- evidence-1: fictional brief
- evidence-2: fictional infrastructure listing

## Assumptions

- All architecture and deployment facts in this example are fictional.

## Gaps


## Elements

| Name | Type | Technology | Cloud service | Description | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| Activity Events | container | Event bus | Pubsub | Lesson, quiz and enrolment events |  | evidence-1 |
| Course API | container | Go | Amazon Elastic Container Service | Courses, enrolments, progress and subscriptions |  | evidence-1 |
| Course Database | container | PostgreSQL | Amazon Aurora | Courses, learners and progress |  | evidence-1 |
| Course Web App | container | React single-page app | Amazon CloudFront | Course catalogue, lesson player and instructor tools |  | evidence-1 |
| Data Analyst | person |  |  | Studies engagement and course completion |  | evidence-1 |
| Instructor | person |  |  | Writes and publishes courses |  | evidence-1 |
| Learner | person |  |  | Takes courses and watches lessons |  | evidence-1 |
| Learning Analytics | container | Columnar warehouse | BigQuery | Activity history, learner features and reports |  | evidence-1 |
| Payment Provider | external software system |  |  | Charges learner subscriptions |  | evidence-1 |
| Quillmoor Learning | software system |  |  | Online courses with personalised recommendations and learning analytics |  |  |
| Recommendation Model | container | Python ML model | Vertex AI | Ranks courses for a learner |  | evidence-1 |
| Recommendation Service | container | Python | Cloud Run | Suggests the next course and lesson for each learner |  | evidence-1 |
| Video Library | container | Object storage | Amazon Simple Storage Service | Lesson videos and course files |  | evidence-1 |

## Flows

| From | To | Description | Technology | Status | Evidence |
| --- | --- | --- | --- | --- | --- |
| Learner | Course Web App | 1. Takes courses and watches lessons | HTTPS |  | evidence-1 |
| Activity Events | Learning Analytics | 6. Writes activity to tables | BigQuery subscription |  | evidence-1 |
| Recommendation Service | Recommendation Model | 4. Gets course rankings | Vertex AI API |  | evidence-1 |
| Recommendation Service | Learning Analytics | Reads learner features | SQL |  | evidence-1 |
| Data Analyst | Learning Analytics | Runs engagement reports | SQL |  | evidence-1 |
| Instructor | Course Web App | Publishes courses and lessons | HTTPS |  | evidence-1 |
| Course Web App | Course API | 2. Loads courses and recommendations | HTTPS |  | evidence-1 |
| Course Web App | Video Library | Streams lesson videos | HTTPS |  | evidence-1 |
| Course API | Course Database | Stores courses and progress | SQL |  | evidence-1 |
| Course API | Video Library | Signs lesson video URLs | S3 API |  | evidence-1 |
| Course API | Payment Provider | Charges subscriptions | HTTPS |  | evidence-1 |
| Course API | Recommendation Service | 3. Requests recommendations | gRPC |  | evidence-1 |
| Course API | Activity Events | 5. Publishes learning activity | Pub/Sub API |  | evidence-1 |

## Deployment views

- `06-deployment/`: Default (AWS, Google Cloud)

## Where each part runs

| Environment | Part | Runs in | Status | Source |
| --- | --- | --- | --- | --- |
| Default | Activity Events | Google Cloud > quillmoor-insights |  | fictional infrastructure listing |
| Default | Course API | AWS Cloud > Quillmoor AWS account > eu-west-2 > courses-vpc > app-subnet |  | fictional infrastructure listing |
| Default | Course Database | AWS Cloud > Quillmoor AWS account > eu-west-2 > courses-vpc > data-subnet |  | fictional infrastructure listing |
| Default | Course Web App | AWS Cloud > Quillmoor AWS account |  | fictional infrastructure listing |
| Default | Learning Analytics | Google Cloud > quillmoor-insights > europe-west2 |  | fictional infrastructure listing |
| Default | Recommendation Model | Google Cloud > quillmoor-insights > europe-west2 |  | fictional infrastructure listing |
| Default | Recommendation Service | Google Cloud > quillmoor-insights > europe-west2 |  | fictional infrastructure listing |
| Default | Video Library | AWS Cloud > Quillmoor AWS account > eu-west-2 |  | fictional infrastructure listing |
| Default | AWS VPN gateway | AWS Cloud > Quillmoor AWS account > eu-west-2 > courses-vpc |  | fictional infrastructure listing |
| Default | Cloud VPN gateway | Google Cloud > quillmoor-insights > insights-vpc |  | fictional infrastructure listing |
| Default | Internal Application Load Balancer | Google Cloud > quillmoor-insights > insights-vpc |  | fictional infrastructure listing |
| Default | Public ALB | AWS Cloud > Quillmoor AWS account > eu-west-2 > courses-vpc |  | fictional infrastructure listing |

## Layout verification

```json
{
  "ok": true,
  "diagrams": {
    "01-system-context/system-context": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 4,
      "detour_excess_max": 0,
      "label_reach_max": 78,
      "aspect_ratio": 1.074,
      "name_px_on_screen": 16,
      "score": 13.073741007194245,
      "advisories": []
    },
    "02-containers/containers": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 18,
      "detour_excess_max": 0,
      "label_reach_max": 136,
      "aspect_ratio": 1.19,
      "name_px_on_screen": 16,
      "score": 55.190127627627625,
      "advisories": []
    },
    "05-overview/overview-executive": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 12,
      "detour_excess_max": 424,
      "label_reach_max": 130,
      "aspect_ratio": 1.427,
      "name_px_on_screen": 16,
      "score": 37.42652724270776,
      "advisories": []
    },
    "06-deployment/deployment": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 24,
      "detour_excess_max": 198,
      "label_reach_max": 697,
      "aspect_ratio": 2.383,
      "name_px_on_screen": 11.7,
      "score": 74.38282937365011,
      "advisories": []
    }
  }
}
```
