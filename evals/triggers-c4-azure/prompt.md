---
tags: [trigger]
max_turns: 4
allowed_tools: [Read, Glob, Grep, Skill]
---

Create an Azure deployment architecture diagram: an App Service web app behind Azure Front Door in West Europe sends orders to a Service Bus queue, a worker on AKS processes them into Azure SQL Database, and Key Vault holds the connection secrets.
