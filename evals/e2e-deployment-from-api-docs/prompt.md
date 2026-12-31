---
tags: [e2e, deployment]
runs: 3
max_turns: 60
timeout_seconds: 1800
allowed_tools: [Read, Glob, Grep, Skill]
---

Using the Architecture Suite skills, draw the AWS deployment diagram of our order platform. These API design documents are all I have here, and I cannot answer questions during this run.

Orders API (Java). `POST /orders` accepts an order from the web shop, stores it in the Orders table (DynamoDB) and publishes `OrderPlaced` to the order-events queue (SQS).

Inventory API (Java). `POST /reservations` reserves stock for an order. The Orders API calls it. It keeps stock levels in PostgreSQL.

Shipping API (Java). `POST /shipments` books a parcel with the external carrier Parcelway. A consumer in the same service reads `OrderPlaced` from order-events.

Write the editable plan to ./work/plan.md and render the deployment level into ./out (a new directory). If the Architecture Suite runtime is not set up, I approve running its bootstrap once with --no-browser. Render only the mermaid format.
