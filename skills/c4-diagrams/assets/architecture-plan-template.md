# Architecture plan

Replace names and cite the actual brief or source. Delete the entries that do not apply. Add components/code only when established. This intentionally supports a container-only request: the default `--level all` renders the levels the plan has evidence for.

```yaml
schema_version: architecture-plan/v1
system:
  name: Example System
  description: Replace with what the system does, in one sentence  # shown under every title
  classification: Internal
  scope: Replace with the ownership boundary
people:
  - name: Example User
    description: Replace with what this person wants from the system
    evidence: Replace with a brief or file reference
triggers:  # what starts a flow when no person or outside system does
  - name: Example Schedule
    kind: schedule  # schedule | event | webhook | manual | device
    description: Replace with when it runs
    evidence: Replace with a brief or file reference
external_systems: []  # name, description, evidence and an optional kind: vendor | partner | internal
containers:
  - name: Example Application
    group: Example Capability  # one of the 3 to 7 things the system does
    description: Replace with the established responsibility
    technology: Unspecified
    evidence: Replace with a brief or file reference
    # status: proposed   # optional: observed | inferred | proposed | unknown (also on flows)
  - name: Example Worker
    group: Second Capability
    description: Replace with the established responsibility
    technology: Unspecified
    evidence: Replace with a brief or file reference
flows:
  - from: Example User
    to: Example Application
    order: 1  # number the 3 to 9 main steps, without a gap
    description: Replace with 6 words or fewer
    evidence: Replace with a brief or file reference
  - from: Example Schedule
    to: Example Worker
    description: Replace with 6 words or fewer
    evidence: Replace with a brief or file reference
assumptions: []
gaps:
  - Deeper implementation is not established by this template.
```
