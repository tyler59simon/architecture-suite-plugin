# Order submission

Order Platform

```mermaid
sequenceDiagram
  participant p0 as Customer
  participant p1 as API
  participant p2 as Order Queue
  p0->>p1: Submit order
  alt valid order
    p1->>p2: Queue work
  else invalid
    p1-->>p0: Validation error
  end
```

## Messages

| Step | From | To | Description | Type | Condition |
| --- | --- | --- | --- | --- | --- |
| 1 | Customer | API | Submit order | message |  |
| 2 | API | Order Queue | Queue work | message | alt: valid order |
| 3 | API | Customer | Validation error | response | alt: invalid |
