# Architecture planning guide

How to build a `plan.md` that produces accurate diagrams. The `architecture-plan` skill follows this guide, and `architecture-suite plan-review` checks the result. Plan format: `runtime.md` (Plan and schema) and `assets/architecture-plan-template.md`.

## Choose target levels first

| Audience | Levels | Plan needs |
| --- | --- | --- |
| Executives, sponsors | L1, executive overview | system, people, triggers, external systems; for the overview also containers with a `group`, and flows with an `order` |
| Architects, reviewers | L1-L2 | plus every container (application, service, data store) with technology |
| Delivery teams | L1-L3 | plus components inside each container that has any |
| Detailed design | L4 for a few components | plus code elements with members |
| Operations, platform | deployment | containers, cloud services, environments, deployment nodes, infrastructure and placements |

Levels are a prefix: L3 needs L1 and L2 to be sound. Stop at the deepest level the audience will use; detail nobody reads is detail nobody checks.

## Four answers every plan needs

Get these from the sources first, then ask the user for the rest. They decide whether a stranger understands the picture.

| Question | Goes in |
| --- | --- |
| What does the system do, in one sentence that a new colleague understands? | `system.description` (the line under every title) |
| Who or what starts each main flow? | `people`, `external_systems` or `triggers`, and the flow's `from` |
| What are the 3 to 9 main steps, from the start to the result? | `order` on those flows |
| Which cloud does it run on, if any? | `provider` on the deployment, and the `*_service` fields |

If nobody knows an answer, record it under `gaps`. A diagram that says "Caller not confirmed" is better than an invented caller.

## Question bank

Ask a few questions at a time, starting at L1. Record anything unanswered under `gaps`.

**Scope (always)**
- What decision or conversation are these diagrams for, and who will read them?
- Which system is being described, and what is inside its ownership boundary (owned and changed by the same team or organization)?
- Is this the current state, a target state, or a transition? (A target state is mostly `status: proposed`.)

**L1 System context**
- Who uses the system? Include operators, administrators, support staff and partner staff, not only end users.
- Which systems outside the boundary does it call, receive data from, or get called by (identity provider, payment, email, analytics, upstream or downstream systems)?
- Whose is each of those systems: a vendor's, a partner's, or another team's in the same organization? Write it as `kind` (`vendor`, `partner`, `internal`), and leave it out when nobody knows.
- For each interaction, what is exchanged and why (one verb phrase, e.g. "Submits orders")?

**Starters (always)**
- Who or what starts each main flow: a person, another system, a schedule, an event, a webhook or a device? Write the last four as `triggers`.
- For each `no-starter` finding, ask who or what starts that part. If nobody knows, leave it: the diagram then says "Caller not confirmed".

**L2 Containers**
- What separately deployable or runnable units are there: web or mobile apps, APIs, workers, scheduled jobs, functions?
- Where is data kept: databases, caches, queues, topics, object storage, search indexes? Each one is a container.
- What is each built with (language, framework, product) and how do they talk (HTTPS/JSON, gRPC, SQL, AMQP, events)?
- Which containers does each person or external system interact with directly?

**L3 Components (per container that needs it)**
- What are the main responsibilities inside this container (controllers, services, domain modules, adapters, repositories)?
- Which component handles each flow arriving at or leaving the container?

**L4 Code (sparingly)**
- For the few components that need it: which classes, interfaces, modules or functions matter, and which members (methods or fields) explain them?

**Deployment**
- Which source shows what is deployed: infrastructure files, a console or CLI listing, a runbook, or the person who runs it? API specifications and design documents do not. Ask for the infrastructure files first and import them.
- Which environments do you run, and what do you call them (for example QA, UAT, Staging, Production, DR)? Use the organization's own names.
- Which cloud (AWS, Google Cloud or Azure) and which accounts, projects or subscriptions, regions, networks (VPC or VNet), subnets or clusters, in each environment?
- Where does each container run, and which managed service is it (`aws_service` / `gcp_service` / `azure_service`)? Which run once per availability zone, and which talk only to the copy in their own zone (deployment groups)?
- How does traffic get in: DNS, CDN, WAF, load balancer or API gateway, and where does each sit? Which entry point does each person and outside system use? Add a link from each to its entry point.
- How many copies of each container run, and what takes over when one fails (a second zone, a standby, another region)?
- How do the containers call each other: directly, or through an internal load balancer, a gateway, a service mesh or a queue? Add a link for each stop on the way; it replaces the direct arrow.
- Is this table of placements right? Show part, service, runs in, copies, reached through and source, and wait for a yes or corrections.
- Are there devices or on-premises locations outside the cloud?

## Evidence

Every element and flow should cite where it comes from in `evidence`, a reference string or a list of them:

- Documents: `"Order platform brief §2.1"`, `"ADR-007 Use a queue for fulfilment"`.
- Files: `"services/api/main.py:42"`, `"infra/main.tf:118"`.
- People and meetings: `"Interview with the platform lead, 2026-11-09"`.
- This conversation: `"User, this conversation"`.

Evidence describes the source, not a conclusion. If there is no source, record the element as an assumption or a gap, or mark it `status: proposed`.

## Claim status

| Status | Use when | Drawn as |
| --- | --- | --- |
| *(unset)*, with evidence | the plan's sources state it | solid |
| *(unset)*, no evidence | never on purpose: the plan reads it as `unknown` | dotted, "Not confirmed" |
| `observed` | you verified it yourself in code, configuration or a running system; cite where | solid |
| `inferred` | it follows from evidence but was not confirmed (drafted or imported candidates) | dotted, "Not confirmed" |
| `proposed` | it is planned or a target-state design, not yet true | dotted, "Planned" |
| `unknown` | it probably exists but the facts are unclear | dotted, "Not confirmed" |

When every card and arrow of a diagram has the same mark, one line under the title replaces the marks.

Never mark something `observed` without evidence; `plan-review` reports it as `observed-without-evidence`.

## Naming and structure

- Names must be unique across the plan once slugified (`Order API` and `order-api` collide). Use the name people use for the thing.
- Give an element an explicit `id` when its name may change (`id: orders` on `Order Service`): the id, not the name, is its identity in `diff`, check baselines and scenarios, so a rename is one change instead of a removal and an addition.
- Describe each element by its responsibility in one sentence ("Accepts and validates customer orders"), not by restating its name.
- Nest once: components inside their container, code inside its component. Give each flow at the most specific level known; coarser arrows are derived.
- Use `group` on containers for the 3 to 7 things the system does ("Checkout", "Payouts"). The executive overview shows one card for each group. A containers view without numbered steps frames them.
- Give the main flows an `order`: 3 to 9 steps, without a gap, from who starts it to the result. They become the numbered main path.
- Keep an arrow to 6 words and a name to 4. `plan-review` lists longer ones; details go in the description.
- Use `icon` (for example `mobile`, `schedule`, `device`) only when the icon drawn from the service or technology is wrong; `plan-lint` lists the names.
- Keep views readable: about 35 boxes at most per view. Split by scope or use groups and the small-multiples overview.

## Common mistakes

- **Folders or libraries as containers.** A container is something that runs or stores data on its own. A shared library is a component (or nothing at all).
- **Missing data stores.** Databases, queues and buckets are containers and usually carry the most important flows.
- **Unlabelled or vague flows.** "Uses" says nothing; say what is sent and how ("Publishes OrderPlaced events", technology `AMQP`).
- **Invented actors or externals.** Only add people and systems that a source mentions.
- **Isolated elements.** An element with no flows floats in the diagram; either its interactions are missing or it does not belong.
- **One container per API document.** Several APIs often run in one service, and one API can run on several. Ask which are deployed together.
- **A design read as the deployed state.** A design document shows an intention. Cite it for what the parts do, not for where they run.
- **A typical topology.** A VPC, two zones, private subnets and a load balancer are a guess until a source shows them. Draw the part on the region or the account instead.
- **Managed services inside a subnet.** Queues, topics, object storage and services such as DynamoDB, Pub/Sub or Service Bus run in a region. Only a private endpoint sits in the network.
- **SDK usage as placement.** Calling a cloud SDK does not show where something runs; placements need deployment evidence.
- **Template text left in.** `Replace with ...` and `Unspecified` are placeholders, not facts.

## Read it as a stranger

After the render, open each PNG and use only the image to answer:

1. What does the system do?
2. Who or what starts it?
3. What are the main steps?
4. What is not confirmed?

If you cannot answer one, correct the plan and render again. The usual causes are a description that names the technology and not the purpose, a missing trigger, flows without `order`, and arrow labels that are too long.

## Ready to render

- [ ] The four answers are in the plan or under `gaps`.
- [ ] Purpose, audience and target levels are stated (in the plan's prose or `assumptions`).
- [ ] `plan-review` shows every target level as `ready`.
- [ ] Every element and flow cites evidence, or is marked `proposed`/`inferred`/`unknown`, or is listed in `assumptions`.
- [ ] Every container has a technology; every flow has a description (and technology at L2 and below).
- [ ] Every deployment node and placement cites what shows it, or the user knows that it is drawn as "Not confirmed".
- [ ] No isolated elements, placeholder text or `observed` claims without evidence.
- [ ] Open questions are in `gaps`, and the user knows about them.
- [ ] `plan-lint --strict` is clean, or each remaining advisory is explained to the user.
