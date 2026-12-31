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
- id: input-0-api
  name: api
  description: compose/service
  technology: compose/service
  evidence: examples/cli-features/compose.json (api)
  status: inferred
- id: input-0-database
  name: database
  description: compose/service
  technology: compose/service
  evidence: examples/cli-features/compose.json (database)
  status: inferred
flows:
- from: input-0-api
  to: input-0-database
  description: Deploys after
  evidence: examples/cli-features/compose.json
  status: inferred
assumptions: []
gaps: []
```
