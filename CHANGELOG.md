# Changelog

## 3.0.0 - Clearer diagrams

One image now shows who starts a system, its numbered main path and what is not confirmed. Cards carry less text and more icons, and a deployment placement cites a source or says "Not confirmed". The new look is the default, so every diagram changes on its next render. Plans and models from 2.1.0 still work, and new models use schema 3.1.

### Changed

- **Cards say less:** a card shows an icon, a bold name and one line with its technology and cloud service. Descriptions appear only on the system context and executive views. Type names such as `«container»` are gone. `--detail full` brings back every description and protocol, and `architecture-report.md` now has a table of all elements and flows.
- **New look:** Inter replaces Roboto, in two weights. People are figures, the described system is a dark box, and outside systems are grey. Each view states what its subject does under the title. The legend shows real swatches, and only for shapes that the view uses.
- **Flows read from caller to result:** callers come first, the system is in the middle, and the systems it calls come last. A system that calls and is called gets a card on each side, marked `Shown twice`.
- **Numbered main path:** flows with an `order` are drawn as a thick, numbered line, and the other arrows fade. A view that does not show every step shows no numbers.
- **Equal availability zones share one frame** in deployment views, when they hold the same parts with the same arrows. A standby store that nothing calls may differ when a link shows the replication. `--expand-zones` draws each zone.
- **An icon on every card:** elements without a cloud icon get one of 25 glyphs that the suite draws itself. Class cards stay without an icon.
- **Icons on boundaries:** clouds, accounts, regions, networks and subnets show their official icon in the frame title, or a glyph where the cloud has none.
- **Imported resources name their service:** `import-infra` gives an ECS service `aws_service: Amazon Elastic Container Service`, and so its icon. The declared type stays in the description and leaves `technology`.
- **The service decides a card's shape, not its name:** an AWS KMS key store is no longer drawn as a database.
- **Claims read as words:** `Not confirmed` replaces `«inferred»` and `«unknown»`, and `Planned` replaces `«proposed»`. The outline stays dashed. Arrows say the words too when a diagram has both kinds.
- **View titles** read `PayStream · Containers` (was `PayStream — Container`).
- **Visio text uses Arial**, because a Visio file cannot carry a font.
- **No assumed cloud:** a deployment that names no provider is drawn in "Cloud (provider not stated)", not in AWS, unless its boundaries belong to one cloud (an `account`, a `project`). `plan-review` asks which cloud it is.
- **No unsupported facts:** an element or flow with neither evidence nor a status is `unknown`, and its card says "Not confirmed".
- **One draft banner:** when everything in a diagram is unconfirmed or planned, one line under the title says so in place of a cue on every card.
- **Real names in scans and imports:** `aws_ecs_service.worker` becomes "worker", with the service only where names repeat. Ids do not change, so `--bindings` files still work.
- **Short names in repository scans:** a component is `matching.py` and a class is `MatchingEngine`, with the path only where names repeat (was `Ridepulse Repo Python dispatch dispatch/dispatch/matching.py MatchingEngine`). The ids of a new `plan-draft` follow the new names.
- **Unconnected parts form a grid**, grouped by role, in place of one long column.
- **Skills ask for what a reader needs:** what the system does, what starts it, its main steps and its cloud. Before delivery the agent opens each PNG and checks that the image alone answers those questions. The plan template has a caller, a trigger, a numbered flow and groups.
- **New executive overview:** who starts the system, its capabilities (the containers' `group`), the outside systems and the numbered main path, in at most 12 boxes. A large system without groups shows its context, and `plan-review` asks for the groups.
- **Hierarchy overview in rows and columns**, with people above the system and outside systems below it.
- **Large views stay readable:** the layout no longer trades readable names for a shorter arrow. PayStream's AWS deployment went from 5,438 px wide to 2,572 px.
- **Unconfirmed placements are marked:** a deployment node, infrastructure entry or placement with neither evidence nor a status says "Not confirmed". When no placement is confirmed, one line under the title says so. Deployments in older plans show these marks until they cite a source.
- **Internal routes replace the direct arrow:** when the links lead a call from one part to another through a load balancer or gateway, the false direct arrow is gone.
- **Cloud skills ask what is deployed:** `c4-aws`, `c4-gcp` and `c4-azure` ask for infrastructure files first, do not read an API or design document as proof of a placement, and have the user confirm a table of placements before the render.
- **Samples have an entry point:** callers in the starter systems, RidePulse, Quillmoor Learning and the sample plan enter through a load balancer, not straight into a private subnet.
- **Cycles start at the first step:** when the main path returns to an earlier card, only the return arrow points back.
- **New main example:** `examples/payments` is now Wrenfield Business Banking, a B2B payment disbursement system and a customer alert system of one bank. Each has a Google Cloud project of its own, and both run in us-central1 and us-east4. The same architecture is drawn on AWS and Azure, with a view of each cloud after the loss of the first region. It replaces PayStream.

### Added

- **`evidence` and `status` in the deployment section:** on nodes, infrastructure, placements and links, or once on an environment or the whole deployment. `import-infra` writes the file and resource of each drafted node and placement.
- **Deployment questions in `plan-review`:** `unevidenced-placement`, `unevidenced-observation` (marked observed, without a source), `placement-scope` (a queue or object store drawn inside a subnet) and `no-entry-point` (an outside caller, or an app in a browser, with no way into the network). The coverage counts placements with evidence, and the report lists where each part runs with its source.
- **Group pages:** a containers view with more than 20 containers also gets one page for each `group`, with its neighbours in grey.
- **`readability-text-too-small`:** a layout warning when names fall below 10 px when the page is fitted to a 1920 px wide screen and two screen heights.
- **More questions in `plan-review`:** `no-main-path`, `main-path-gap`, `no-capabilities`, `long-arrow-labels` and `long-names`.
- **`triggers` section:** a schedule, event, webhook, manual start or device that starts a flow. It is drawn beside the people, outside the system.
- **"Caller not confirmed":** a container that no person, trigger or outside system leads to says so on its card, and the report lists it as a gap. `plan-review` asks who or what starts it (`no-starter`).
- **Callers in deployment views:** the people, triggers and external systems that call a placed element are drawn beside the cloud. A link can name them, and `plan-review` asks when a caller skips the entry point (`caller-ingress`).
- **External calls in deployment views:** the card of a placed element names the external systems that it calls ("Calls Acquirer Processor, Bank Payout Rail"). These calls have no arrow, and nothing said so before. A link to the system, or a route through infrastructure, draws the call and removes the name.
- **`kind` on external systems:** `vendor`, `partner` or `internal`, which the card shows as "Vendor", "Partner" or "Internal, other team". It is optional, and `plan-lint` reports an unknown value as `external-kind`.
- **Model schema 3.1:** adds triggers and the `unstarted` mark. Schema 3.0 models still load.
- **Product logos:** a container whose technology names Angular, Django, .NET, OpenSearch, PHP, Python, Ruby on Rails or Supabase shows that logo when it has no cloud icon. Only brands whose terms allow this use are bundled. The report lists their notices. `--product-logos off` draws the suite's own icons.
- **`icon` field:** a system, person, container, component or code element can name one of the suite's glyphs, for example `icon: mobile`. `plan-lint` reports an unknown name as `unknown-icon`.
- **Markdown output:** `--format markdown` writes one `.md` page per diagram and scenario: the Mermaid diagram, then tables of the elements and flows it draws, with status and evidence. `--format all` includes it, so `scenario-render` writes it by default.

### Fixed

- **Draw.io shows what kind of trigger starts a flow:** the second line of a trigger's card was empty.
- **Visio files follow Microsoft's schema:** each `.vsdx` had a font attribute that the schema does not allow, so Visio could call the file corrupt. Render older `.vsdx` files again. A test checks the files against the schema, but nobody has confirmed yet that they open in the Visio application.

## 2.1.0 - Azure

Azure joins AWS and Google Cloud: deployments under tenant, management group, subscription, resource group, region, VNet, zone and subnet boundaries, the official Azure icons, repository signals, and `import-infra` drafts from Terraform `azurerm` plans, ARM templates and Bicep files. A new `c4-azure` skill covers the workflow, PayStream has an Azure edition, and provider icons now carry their service name. Azure secrets are redacted before any Azure file is read. Model schema 3.0 is unchanged.

### Added

- **Azure deployments:** `provider: azure` puts a deployment, an environment or a top-level node under a `Microsoft Azure` root, and the deployment title names Azure (`PayStream — Production deployment (Azure)`, or `(Azure, AWS)` beside another cloud). Azure has its own boundaries, `tenant`, `management-group`, `subscription`, `resource-group` and `vnet`, beside `region`, `availability-zone`, `subnet` and `cluster`. A resource group and a region nest either way round, and a zone may sit in a subnet because Azure subnets span zones. A boundary of another cloud is refused by name (`vpc nodes are not part of an Azure deployment`). Azure cards get role-based shapes from their service (Cosmos DB, Storage Accounts, Service Bus, Event Hubs, Key Vault, Azure OpenAI).

- **Azure icons:** the official Azure architecture icons (release V25, 634 icons under 645 names) are bundled, so containers, components and infrastructure nodes can name their service with `azure_service` and draw its icon in SVG, PNG, Draw.io and Visio. Names resolve from the icon name, common names (`App Service`, `Azure Functions`, `Azure Front Door`, `Azure Cache for Redis`), aliases (`AKS`, `ACR`, `APIM`, `VNet`) and plurals; an unknown name fails lint with `unknown-azure-service`, and an element with an Azure service placed in another cloud gets the `provider-service` advisory. Microsoft's terms permit the icons in architecture diagrams; see `assets/licenses/AZURE-USAGE.md`.

- **Azure repository signals:** `analyze` and `plan-draft` take `--cloud-profile azure`. Terraform `azurerm_*` resources, ARM template `"type": "Microsoft.X/y"` entries and Bicep `resource` declarations become Azure resource candidates for Storage Accounts, Service Bus, Event Hubs, Cosmos DB, Key Vault, Function Apps, App Service, AKS, Container Apps, SQL Database, Azure Cache for Redis, PostgreSQL flexible server and virtual machines. Child types, Bicep `existing` resources and references do not count. Python, .NET, Java, JavaScript and Go client libraries, and service hostnames such as `*.vault.azure.net` or `*.blob.core.windows.net`, are recorded as gaps, never as placements. Repository scans now read `.bicep` files.

- **import-infra drafts Azure deployments from Terraform:** an `azurerm` plan drafts a deployment nested as subscription, resource group, region, VNet and subnet. AKS becomes a cluster in its node pool's subnet. Application Gateway, load balancers, WAF policies, Front Door, firewalls, NAT and VPN gateways, API Management and DNS zones become infrastructure nodes with their Azure icons. Virtual machines reach their subnet through their network interface, and scale sets run in an execution environment with their instance count. Azure subnets span zones, so a workload that names zones is drawn in each zone inside its subnet; its count is not divided between zones. The subscription is a placeholder to rename, and an unstated resource group or location is a gap. On Azure an execution environment may now sit in an availability zone. `examples/cli-features/infrastructure-azure` shows one.

- **import-infra reads ARM templates:** an Azure Resource Manager JSON template (including `languageVersion` 2.0 symbolic resources) drafts the same deployment as a Terraform plan. Its expressions are parsed, never evaluated. Parameters with literal defaults (never secure ones), variables and `resourceId(...)` resolve; anything else keeps its text, so two references written the same way still match. Nested and inline children (a VNet's subnets, a gateway's backend pools) belong to their parent, `dependsOn` becomes ordering, and references to resources outside the template, `copy` loops, conditions and nested deployments are findings. The template's resource group, and a location from `resourceGroup().location`, are one gap each.
- **import-infra reads Bicep files:** a `.bicep` file drafts the same deployment as the ARM template it compiles to. Tree-sitter parses it and the ARM rules read the result, so nothing is evaluated: symbol references (`vnet.id`, `vnet::app.id`, an inline subnet by index) become edges, `@secure()` parameters never supply a value, and module `params` are not kept. Loops, conditions, `existing` resources, modules, scopes and declarations that do not parse are findings; a parse error skips only its own declaration. The ARM loop, condition and nested deployment findings now name both formats.
- **PayStream on Azure:** `examples/payments/azure` renders the payments example on Azure: subscription, resource group, North Europe region and virtual network. The orchestrator and card vault AKS node pools run once per zone in subnets that hold zones 1 and 2, the Payments API and Ledger Service run on a zone-redundant Container Apps environment in a subnet of its own, Azure Database for PostgreSQL sits in a delegated subnet with its writer in zone 1 and a standby in zone 2, and Azure Managed Redis is one regional instance. Payment events use Service Bus and the ledger Azure SQL Database. Front Door, its WAF policy and the Azure DNS zone are global resources in the resource group, with an Application Gateway as Front Door's origin, and DR runs in West Europe.
- **`c4-azure` skill:** an eleventh skill draws Azure deployments: tenant, management group, subscription, resource group, region, VNet, zone and subnet boundaries, edge infrastructure such as Front Door and Application Gateway, and imports from Terraform `azurerm` plans, ARM templates and Bicep files. It is packaged for every host, with a trigger eval case and a negative case for an Azure Pipelines question.
- **Multicloud example:** `examples/multicloud-learning` (Quillmoor Learning) puts an AWS account and a Google Cloud project in one environment, one deployment group per cloud, and draws the two cross-cloud flows as declared links over a site-to-site VPN between the AWS VPN gateway and Cloud VPN, then through an internal Application Load Balancer to Cloud Run and a Private Service Connect endpoint to Pub/Sub.

### Changed

- **Service names under provider icons:** every box with an AWS, Google Cloud or Azure service prints the service's product name (for example `Amazon Aurora`, `Cloud SQL`, `Application Gateways`) as a small line under its icon, as Microsoft's icon terms ask for Azure icons. The line is left out when the box's name or technology already contains it. Mermaid shows it as the first line and PlantUML adds it to the technology (to the description of person and system cards). Draw.io keeps it in `c4Service` and Visio in the `CloudService` shape data row. Boxes with icons are one line taller, so some layouts change.
- **Foreign-boundary findings name the cloud:** `project nodes are not part of an AWS deployment` (was `a aws deployment`), and an unknown `provider` reads `provider must be aws, gcp or azure`.

### Security

- **Azure credentials are redacted:** evidence text, plan lint's `credential` finding and `import-infra` now mask Azure secrets before Azure support reads any Azure file. The scan masks storage, Service Bus, Event Hubs and Cosmos DB connection-string keys (`AccountKey=`, `SharedAccessKey=`, `SharedAccessSignature=`) and Kusto's `sharedkey=`, the `sig=` signature of SAS URLs and tokens, Entra ID client secrets and Microsoft's identifiable keys (Storage, Cosmos DB, API Management, Service Bus, Event Hubs, Relay, Cache for Redis, IoT Hub, Event Grid, Functions, Cognitive Search, Container Registry, Batch, and Azure DevOps and AI services keys in the common annotated format), using the signatures from Microsoft's security-utilities rules, also with URL-encoded padding as in a Functions URL's `?code=`. `import-infra` masks Terraform azurerm values such as `primary_access_key`, `primary_connection_string` (whole, including an Application Insights connection string), `primary_key`, `sas_token` and an AKS `kube_config` client key by name, even in a plan without `sensitive_values`. In scanned text, account names, endpoints, Key Vault references and Application Insights instrumentation keys stay readable, and so does a data-model `account_key`.

### Fixed

- **An empty service field fails lint:** `aws_service`, `gcp_service` or `azure_service` with no name (YAML `aws_service:`, `false`, a list) was ignored and the element drew without an icon; plan-lint now reports it as `unknown-<provider>-service`. An infrastructure node that names services of several clouds takes the first of AWS, Google Cloud and Azure, as elements do (Google Cloud used to win over AWS there).

- **`import-infra` no longer fails on a CloudFormation resource or Compose service named like a secret:** a resource called `DbSecret` was masked whole and the import stopped with an internal error. Resource, service, network and volume names are kept and only their bodies are scrubbed.

## 2.0.0 - deployment environments, C4 objects in Draw.io and Visio, and infrastructure import

Deployment follows Structurizr's model: a plan can describe several environments under the organization's own names, infrastructure such as load balancers and DNS, services that run once per zone, and the links between them. Each environment gets its own diagram. This changes the model schema to 3.0, so it is a major release. Draw.io and Visio files now carry each element's C4 fields as data, `import-infra` drafts the deployment from Terraform, CloudFormation and Kubernetes, plan elements can pin their own ids, and layouts have fewer long detours and distant labels.

### Breaking changes

- **Model schema 3.0:** `architecture-model.json` keeps its deployment in five lists, `environments`, `nodes`, `infrastructure_nodes`, `instances` and `relationships`, each item tagged with its environment. `deployment.provider` and `deployment.placements` are gone from the model. `render`, `verify`, `diff` and the other commands that read a model refuse a schema 2.0 model with "This model uses schema 2.0 from Architecture Suite 1.x; regenerate it from its plan with `plan-render --emit-model`".
- **Plans:** most 1.x plans compile unchanged. Three things stop one: the `deployment-group` node type is removed (put `groups` on placements instead); a deployment key the plan format does not list, which 1.x copied into the model, is now an `unknown-field` error (nest nodes with `children` instead of `parent_id`); and a node whose id equals an element's id, such as an account named like a container, needs its own `id`.
- **Deployment folders:** `06-aws-deployment/` and `06-gcp-deployment/` become `06-deployment/` for a plan without environments and `06-deployment-<env-id>/` for each environment. Scripts and links that open the old folders need the new names. When the same command publishes into a folder that already holds its 1.x output, the manifest lets it remove the old deployment files that were not edited; other folders keep them.
- **Devices and off-cloud nodes:** a `device` or `off-cloud` node must be top-level or sit in an `off-cloud` node. 1.x accepted one anywhere, even inside a subnet; such a plan now fails lint with `deployment-hierarchy`.
- **Diff:** `diff.json` reports deployment changes in the sections `environments`, `nodes`, `infrastructure_nodes`, `instances` and `deployment_relationships`, instead of nodes and placements. Instances are named `<element-id>@<node-id>`.

### Added

- **Environments:** `deployment.environments` lists any number of environments, each with a free-text `name` (QA, UAT, Staging, Production, DR or whatever the organization calls them), an optional `id` for its folder, and its own `provider`, `nodes`, `placements` and `links`. One deployment diagram is drawn per environment that has placements. A plan can mix AWS, Google Cloud, devices and off-cloud locations in one environment.
- **Infrastructure nodes:** a node's `infrastructure` list holds load balancers, API gateways, WAF, firewalls, DNS, CDN, NAT, VPN gateways and ingresses (`role`), with an optional `aws_service` or `gcp_service` for the icon. These services also count when the plan names no provider, so a plan whose only Google Cloud service is on a load balancer is drawn on Google Cloud.
- **Instances and deployment groups:** an element can be placed on several nodes, for example once per availability zone, and a node can state `instances` (`3`, `1..5`, `0..N`, `2..*`), drawn under its name on the frame (`3 instances`). Placements take `groups`; flows between elements become links between the instances that share a group, so a zonal service talks to the database in its own zone.
- **Hybrid example:** `examples/hybrid-retail` (Fernway Markets) puts an AWS account and an on-premises store site with its POS terminals in one environment, joined through VPN gateways, and shows instance counts on the store and the terminals.
- **import-infra drafts a deployment:** from Terraform plans (AWS and Google Cloud), CloudFormation and Kubernetes, VPCs, zones, subnets and clusters become deployment nodes, load balancers, ingresses and Cloud Armor become infrastructure nodes, workloads are placed per subnet with their zone as the deployment group and their replica count, and load-balancer routing becomes links. Unstated accounts, regions, zones and counts are gaps, never guesses. With `--bindings` and `--model`, and when a deployment was drafted, `deployment-plan.md` holds the same deployment for the model's containers. `examples/cli-features/infrastructure-aws` shows one.
- **Execution environments in clusters and subnets:** on AWS and Google Cloud an `execution-environment` node may sit in a `cluster` (pods) or a `subnet` (tasks or virtual machines).
- **Explicit ids:** every plan element and infrastructure entry can set its own `id`. A rename then keeps the element's identity in `diff`, check baselines, scenarios and view folders. Flows, placements and links can name an element by name or id.
- **Declared links:** `links` draw arrows no flow implies, such as DNS to CDN or a load balancer to a service, between nodes, infrastructure nodes and placed elements.
- **Per-environment reporting:** `plan-review` reports the deployment level as ready when any environment has placements, gives a reason for each environment without one, and `unplaced-container` names the environments a container is missing from. `levels_skipped` lists an environment with no placements by its view id. `architecture-report.md` lists each deployment folder with its environment and clouds.
- **`readability-title-crossed` warning:** names a frame whose title an arrow still crosses after the title has been moved.
- **Worked example:** PayStream on AWS and Google Cloud has a Production environment with DNS, CDN, WAF and a load balancer, and a small DR environment. The AWS plan runs a copy of the API and its services in each of two availability zones, with one writable database and cache in zone a, a failover replica in zone b and a link between the data subnets for the managed replication; the Google Cloud plan uses regional subnets, regional GKE clusters, Cloud Run and single regional Cloud SQL and Memorystore instances, with the CDN, Cloud Armor and a global load balancer at project scope. The sample plan in `samples/plan-example.md` shows Production and Staging.

### Changed

- **Fewer detours and distant labels:** when the chosen layout has a warning or a crossing, the other direction, a layout with cycle-closing arrows routed around the boxes, and layouts with far labels moved to an end of their arrow are tried; one replaces it only when it has no more collisions, findings, warnings or crossings and fewer of at least one. Across the example views warnings drop from 47 to 14 and crossings from 155 to 138, with no view worse on either.
- **Deployment titles name the cloud:** `PayStream — Production deployment (AWS)`, or `(AWS, Google Cloud)` for an environment on both. An environment with a top-level off-cloud node adds `on-premises`, as in `(AWS, on-premises)`; one with only devices names nothing.
- **Mermaid and PlantUML titles:** the Mermaid file of every C4, overview and deployment view starts with front matter holding the view title, and its PlantUML file has a `title` line. Scenario exports are unchanged. Their header comments say schema 3.0.
- **Frame titles move off arrows:** a frame title stays centred unless an arrow or arrow label crosses it, then moves to the frame's left or right. A frame too narrow for that is widened. SVG, PNG, Draw.io and Visio draw the moved title.
- **Draw.io files use draw.io's C4 objects:** each box and arrow carries `c4Name`, `c4Type`, `c4Technology`, `c4Description`, `c4Id`, `c4Status` and `c4Evidence`, and its label is a placeholder template that shows the name, technology and description, so editing those in Edit Data changes the text. Cell ids are element ids instead of `n0`, `n1`. Frames are containers holding their title and contents, so moving a frame moves everything in it; the separate title cells drawn above the arrows are gone, so an arrow can now cross a frame title in Draw.io. Claim status and infrastructure are tags, so the Tags dialog can show or hide inferred or proposed parts. Element text wraps in its box in draw.io.
- **Visio shape data and layers:** Visio shapes are named by their diagram id (the element, instance or relationship id) instead of `box-<id>` and `edge-<id>`. Shapes that show an element, node or relationship carry their C4 fields, claim status, evidence and model id as shape data, and sit with their icons on the layers Observed, Not observed, Infrastructure and Frames.
- **`unplaced-container` wording:** "Container has no deployment instance" or "Container has no instance in: <environments>", with a question for each.
- **c4-aws and c4-gcp skills:** describe environments, infrastructure, deployment groups and links, replication between a primary and its replica, on-premises sites, and the new folders.

### Fixed

- **Arrows through frame titles:** a title that an arrow entering a nested frame would cross is moved to a clear place in deployment and other diagrams; `readability-title-crossed` reports any title left without one.
- **Sequence diagram labels on lifelines:** group titles and branch conditions (`alt: valid order`, `else: invalid`) no longer sit on a lifeline.

## 1.7.0 - CLI on PyPI, PNGs without a browser and a documentation site

The runtime installs from PyPI without an agent, PNGs are drawn by resvg so most installs no longer download Chromium, and a documentation site with the examples gallery is published from this repository.

### Added

- **CLI on PyPI:** `pipx install architecture-suite` (or `uv tool install architecture-suite`) installs the runtime without an agent. The new `architecture-suite setup` command downloads Chromium only when Node.js is missing, then runs `doctor`; `--no-browser` skips the download. The release workflow publishes the wheel and sdist with trusted publishing after the maintainer approves the upload, and CI installs a freshly built wheel in a clean environment, runs `setup` and renders the payments example on every run.
- **Documentation site:** https://tyler59simon.github.io/architecture-suite-plugin/ has the examples gallery with every diagram, an interactive explorer for each example, the plan format, a command reference generated from the CLI, the skills, and the runtime, extension and compatibility references. It is built from the files in this repository with Zensical, in the style of Hivemind's Emerald Enterprise theme (light and dark), and redeployed with each release.

### Changed

- **PNGs without a browser:** PNGs and Visio icons are now drawn by resvg (`resvg_py` 0.5.0, a new pinned dependency) instead of Chromium. Bootstrap downloads Chromium (about 150 MB) only when Node.js is missing, because ELK layout still runs in Node.js, or in Chromium without it. Layouts are unchanged. Text and line edges in PNGs are slightly lighter than in Chromium's output; positions and content are the same, and every example PNG was regenerated. `--browser auto` (the default) and the new `--browser resvg` use resvg; `playwright`, `chrome` and `chrome-cli` still draw PNGs with a browser. resvg refuses SVG that refers to anything but an inline `data:` URI, as the browser page's CSP did.
- **`doctor`:** the new `png` check (with `png_engine`) replaces `browser` as a required check. `browser` is now informational, since a browser is needed only for layout without Node.js, which `layout_engine` checks.

## 1.6.0 - editable Draw.io and Visio labels, layout warnings and plan fences

Draw.io and Visio labels belong to their boxes and arrows, layouts report long detours and far-away labels, plan fences follow CommonMark, plan fidelity counts what the views draw, and install paths are shorter on Windows.

### Added

- **Layout warnings for long detours and far-away labels:** `verify`, `plan-fidelity.json` and `architecture-report.md` now list `warnings` for each diagram beside its `findings`. `readability-long-detour` names an arrow whose route is more than 1,500 px longer than the straight orthogonal distance between its ends. `readability-label-reach` names an arrow whose label sits more than 800 px from both boxes it joins. Warnings do not block publishing. Each diagram also reports `detour_excess_max` and `label_reach_max`. In the examples, warnings name the payments webhook arrow (Merchant Webhook Endpoint to Payments API) in the containers, executive and small-multiples views, and two component arrows in the progressive and complete overviews.

### Fixed

- **Plan fences follow CommonMark:** `plan-render`, `plan-lint` and `plan-review` read ```` ```YAML ````, `~~~yaml`, longer fences (```` ````yaml ````) and info strings with attributes (```` ```yaml title=plan.yaml ````). Before, a block spelled any way other than ```` ```yaml ```` or ```` ```yml ```` was skipped without a warning. A `yaml` line inside another fence is now treated as text. `plan-lint`, `plan-review` and the fidelity report give a `non-yaml-fence` advisory when a fence that is not marked yaml holds plan sections such as `containers:` or `flows:`, and a plan with no YAML fence names that fence in its error.
- **Plan fidelity counts what was drawn:** `compiled` in `plan-fidelity.json` used to repeat the declared element and view counts, and its `flows` was really the number of arrows. It now counts the elements (in total and per type) and flows that at least one rendered view draws, with arrows as a separate `arrows` count. New fields: `declared.element_types`, `unviewed` (elements that a `--level` choice left out), and `per_view` (elements, arrows and `hidden_flows` for each view). With a single C4 level (`--level container`, for example), only that level's views are counted. `lossless` and `dropped` are unchanged. Every field is described in `references/runtime.md`.
- **Shorter install paths on Windows:** bundled AWS and Google Cloud icons are stored under short content-addressed names (`assets/aws/<12 hex>.svg`), so the longest path in the plugin is about 100 characters, and under 200 at the default Claude Code cache location. The README caveat about long paths is gone. Icon bytes are unchanged, and the catalogues keep each icon's official name. An `ARCHITECTURE_SUITE_GCP_ICONS` override folder copied from an earlier version must be replaced with a copy of this release's `assets/gcp/` folder, since icons there are checked against the bundled names and checksums.
- **Draw.io labels move with their boxes and arrows:** each Draw.io box holds its own text (name, type, technology and description, in the same sizes as the SVG), so double-clicking a box edits its label. Before, the box was empty and every text line was a separate cell. Arrow labels are now the arrow's own label, placed where the layout put them, so they follow the arrow when you move either end. Before, they were loose text boxes that stayed behind. Frame titles are still separate cells drawn above the arrows.
- **Visio arrow labels belong to their connectors:** each label is the connector's own text, on a white background, at the position the layout chose. Before, it was a separate shape that stayed behind when a box moved.

### Changed

- **README:** opens with a gallery of the PayStream example (context, containers, AWS deployment and executive overview), then walks through turning a short brief into diagrams, lists the known limitations and compares Architecture Suite with Structurizr, Mermaid C4 and hand-drawn diagrams.

## 1.5.0 - diagram direction and complete inventory routes

Diagrams can be laid out left to right or top to bottom with `--direction`, inventory routes carry their full class and blueprint paths and skip commented-out code, and long URI passwords are masked.

### Added

- **`--direction auto|down|right`:** `analyze`, `render`, `plan-render`, `verify` and `examples` can lay every diagram out left to right (`right`) or top to bottom (`down`), including overview and deployment diagrams. The flag overrides plan and model directions and is recorded on every view in `architecture-model.json`. Overview and deployment diagrams now follow the containers view's direction, so a plan-wide `layout.direction` covers them too.

### Fixed

- **Mermaid and PlantUML follow the drawn layout:** with direction `auto`, `.mmd` and `.puml` files said left to right even when the SVG, PNG, Draw.io and Visio layout ran top to bottom. They now use the direction the layout picked.
- **Inventory routes have full paths:** class and controller prefixes (Spring `@RequestMapping`, C# `[Route]`, NestJS `@Controller`) and Flask blueprint `url_prefix` are joined onto method routes, so `@RequestMapping("/api/users")` with `@GetMapping("/{id}")` is one `GET /api/users/{id}` route, not two. Bare C# `[HttpGet]` and Spring `@GetMapping` are recorded, and NestJS `@Get`, `@Post`, `@Put`, `@Delete` and `@Patch` are now found. A `register_blueprint(..., url_prefix=...)` in another file is applied when its argument names exactly one blueprint; those routes have confidence 0.6 and a `prefix_reference`.
- **Inventory skips commented-out routes:** route annotations and calls inside comments (`// @Get('old')`, `/* @PostMapping("/gone") */`, `# @app.route("/old")`) are no longer listed, and a comment can no longer hide a live route that follows it on the same line. A Python file with bare carriage-return line endings no longer stops the inventory.
- **Long URI passwords are masked:** a connection URI password that contains `/` and is longer than 256 characters was left in clear text; it is now masked at any length, and `plan-lint` and model validation report it as a credential.

## 1.4.0 - safer redaction, infrastructure import fixes and clearer diagrams

Fixes from an 18-system test campaign and three rounds of code review: credential redaction covers more inputs and formats, infrastructure import keeps the right edges, and overviews, scenarios and Draw.io titles draw more cleanly.

### Changed

- **`--level all` renders what the plan has:** a plan with evidence only for some levels renders those levels with the default `--level all` and lists the rest under `levels_skipped`. A deployment without placements is skipped the same way; `--level deployment` still refuses it with the `plan-review` reason. `--level overview` accepts a container-only plan.
- **Oversized PNGs are shrunk:** a diagram over the 6,000 px or 24 MP cap is scaled down to fit, to at most half size, instead of failing the whole publish.
- **Overloaded methods are one code element:** `analyze` and `plan-draft` merge overloads of a method into one code element with evidence for each declaration. `plan-lint` explains duplicate code names in older plans that look like unmerged overloads.
- **Overview arrows carry only their own flows:** a merged container arrow no longer repeats the label of a flow that is drawn on a finer arrow. Merged relationships keep per-flow label data in `flows`.
- **Small-multiples panels keep their boundaries:** in Mermaid each panel is a subgraph and in PlantUML a rectangle holding its nodes.
- **`check` reports each flow once per rule,** at its most specific view, instead of once per container, component and code view. `diff` and `check` Markdown reports are a summary and a table instead of a JSON dump, and the explorer search matches element text, not JSON keys.
- **`plan-lint` hidden-flow advisory:** a flow that names a container with components is missing from that container's component view; lint now says so.
- **Inventory routes:** routes record the HTTP method and are found for Spring `@PutMapping`, `@DeleteMapping` and `@PatchMapping`, Flask and FastAPI `.route`, C# `[HttpPatch]` and `[Route]`, and Go `Handle` and `HandleFunc` patterns (including Go 1.22 method and host patterns). Kotlin imports are recorded.
- **Faster publishing and import:** each diagram is laid out once per publish, including the panels of the small-multiples overview, and infrastructure import uses the libyaml loader when present and indexes resources instead of rescanning them (a 2,500-resource Terraform plan went from about 8 s to about 1.5 s).
- **Visio without a browser:** `--format visio` opens a browser only when a drawing has icons to rasterize.
- **Release workflow can be rerun:** after a late failure, a rerun reuses a versioned branch and release assets that match the build, refuses a different build, and never proposes moving `latest` back to an older version.

### Fixed

- **Credential redaction:**
  - Scenario Mermaid text is redacted like every other format.
  - Credentials in redis, rediss, amqp and amqps URIs are masked, including an empty user (`redis://:pw@host`), an empty password and passwords that contain `/`. A query or fragment no longer counts as part of the password, and a credentialed URL in compact JSON stops at the closing quote.
  - Credentialed connections stay in the dependency inventory with the password masked (`redis://[REDACTED]@cache:6379`) instead of dropping out.
  - A credentialed URI or another credential key inside a secret's value is still found and masked.
  - Redaction stays linear on adversarial input such as repeated `token:` text, which took seconds before.
  - Scan redaction keeps newlines, so connection line numbers after a multi-line secret are right.
- **Infrastructure import:**
  - Kubernetes `env` values under a sensitive name and short Compose `KEY=value` secrets are masked. CloudFormation `Ref`, `GetAtt` and `DependsOn` operands under a sensitive name stay only when they name a declared resource, a parameter or an AWS pseudo-parameter; everything else is masked.
  - Terraform indexed references (`aws_subnet.app[0]`) link only that instance, including escaped `for_each` keys. An unindexed reference that fits several instances, or a malformed key, is a finding instead of an edge to every instance.
  - Kubernetes Service selectors match Pod labels as well as workload templates, Ingress backends link to their Services, each Service gets a finding naming what it matched, and `null` metadata, labels or Ingress rules read as empty instead of failing.
  - JSON with an escaped emoji (a surrogate pair such as `😀`) no longer makes `import-infra` fail writing `topology.json`.
- **Repository scan:** FIFOs and other non-regular files are skipped, even when a file is swapped after it was listed, and reads stop at the byte budget when a file grows during the scan.
- **`diff` ignores reordered parallel relationships** instead of reporting them as changes.
- **Output backup is kept** when restoring it over a failed publish fails, and the error names its path.
- **Dry runs:** `scenario-render` and `explore` list their files without building the diagrams first.
- **Diagram drawing:**
  - Draw.io frame titles sit above edges, and Draw.io diagram titles wrap and size like the SVG instead of overflowing onto the first card.
  - Scenario message labels stay inside the innermost frame, cards start below a multi-line title, and each lifeline starts at the bottom of its own card.
  - Group frames, scenario branch boxes and small-multiples panel titles no longer take an ID an element already uses, which replaced that element's box.
  - PlantUML boundaries keep claim status: a proposed or inferred container drawn as a boundary shows its status cue and a dashed border.
- **Invalid views under `--level all`** (`"views": [null]`) are reported as a validation error instead of an internal error.

## 1.3.0 - review fixes, smaller output and faster checks

Fixes from a full code review, an installed-browser option for PNG, shorter skills, smaller SVG files and examples, and a faster development loop.

### Added

- **Installed Chrome or Edge for PNG:** `architecture-suite --browser auto|playwright|chrome|chrome-cli` (or `ARCHITECTURE_SUITE_BROWSER`) picks the browser for PNG export and Visio icons. `chrome` drives an installed Google Chrome or Microsoft Edge through Playwright; `chrome-cli` uses that browser's own headless mode and needs no Playwright. `auto` (the default) uses Playwright's Chromium when installed, then the installed browser. `ARCHITECTURE_SUITE_CHROME` names a browser executable, and `doctor` reports `browser_engine` and `browser_path`. With an installed browser, `bootstrap.py --no-browser` skips the Chromium download. Known limit: `chrome` times out taking the screenshot on CI runners (Linux and Windows), though it works on a desktop; if it times out, use `chrome-cli` or `playwright`.
- **Skill rules file and sample plan:** `references/skill-rules.md` holds the full runtime and C4 rules text that every skill used to repeat. `samples/plan-example.md` is a complete small fictional plan (containers, components, code, flows with evidence, deployment placements) that a test keeps lint-clean under `--strict`.
- **Fast test loop:** tests of about 3 seconds or more are marked `slow`, and tests that launch Playwright, Chrome or Node are marked `browser`. `python -m pytest -m "not slow" -n auto` finishes in well under a minute (`pytest-xdist` is in the dev lock), and CI runs the full suite with `-n auto`.
- **Drift checks:** `tools/generate_skills.py`, `tools/sync_manifests.py` and `tools/build_manifest.py` accept `--check`. They compare the generated output with the files, list the paths that differ, exit 1 and write nothing. The CI lint job runs all three.
- **Version bump and local checks:** `tools/bump_version.py X.Y.Z` rewrites every version location and regenerates the manifests (`--dry-run` lists the files). `tools/check.py` runs ruff, the drift checks and the fast tests; `--full` runs the coverage run and `record_validation.py`.

### Changed

- **CI:** Playwright browsers are cached by the locked Playwright version, host archives are built from one matrix entry, and the ruff, pip-audit and Playwright versions come from `requirements-lock.txt`. The release publish job no longer installs dependencies. `docs/development.md` lists every tool, and the unused `requirements-dev.txt` is removed.
- **Shorter skills, safer defaults:** each `SKILL.md` keeps a short Runtime and Rules block and links to `skill-rules.md`. `c4-diagrams` and `reverse-engineer-c4` use `--overview-style executive`, because `progressive` and `complete` can exceed PNG limits on large plans. Level skills run `plan-review` before `plan-lint`, `c4-aws`, `c4-gcp` and `c4-overview` dry-run before `--confirm-write`, and `c4-overview` covers `--emit-model`, scenarios, `diff` and `check`.
- **Help text:** every subcommand and flag has a help line, defaults are shown, and `--format` lists its values and ignores case (`PNG` works). `doctor` prints `checking runtime...` to stderr first.
- **Clearer errors:** a missing or oversized input exits 2 and reads `--model: no such file: <path>` (links still exit 3). A model that is not JSON names the file. Unknown scenario participants list the valid ids, invalid models print one finding per line, plan YAML errors give the line in the plan file, and the PNG size error suggests next steps.
- **Output summaries:** `plan-render`, `render`, `analyze` and `examples` add `ok`, `dry_run` and, after a write, `written` and `write_confirmation_required: false`. `overview_styles` appears only for `--level all` and `overview`. No key was removed.
- **Docs:** `runtime.md` no longer calls `architecture-model.json` a normal report (it needs `--emit-model`), `planning.md` links to the right section, and the launcher error text names the actual runtime path.
- **Smaller SVG files:** SVG diagrams embed `assets/font-embed.woff`, an unhinted Roboto subset (Latin, Latin-1, Latin Extended-A, punctuation, arrows and the guillemets), instead of the whole TTF. The font in each SVG drops from about 687 KB to about 38 KB. `font.ttf` stays for text measurement, so layout does not move. Characters outside the subset fall back to Arial, as CJK text already does. `tools/setup_assets.py` builds the subset (`--font-only` works offline) and needs `fonttools`, which is now in the dev lock. A test checks that every non-ASCII character in the runtime's string literals is in the subset.
- **Less dead code:** the one-line `render_overview_*`, `render_aws_deployment_*` and `render_gcp_deployment_*` wrappers, `render_drawio`, `render_vsdx`, `verify_model_layout`, `measure_model_layout`, `model_as_json`, `error_findings`, `all_example_models` and `contains_likely_secret` are removed because only tests called them. `aws_analyzer.py` and `gcp_analyzer.py` are now `cloud_signals.py`, `draft.py` is merged into `plan.py`, and `c4_layout.py` into `scene.py`. The RidePulse example plan (`examples_gcp.py`) and the host packaging code (`tools/host_packaging.py`) moved to `tools/`, so the shipped runtime no longer carries them.
- **Smaller examples:** `examples/` drops from 107 MB to about 23 MB. Every SVG embeds the font subset, and the generators keep only files that differ from a reference render (`tools/sample_dedupe.py`): the Google Cloud payments package omits files identical to AWS, the legacy-icon ride-dispatch views are the deployment only, and the second and third starter systems omit component and code views identical to the order platform. A test fails if two files under `examples/` are byte-identical, and the order-platform outputs are refreshed.
- **Packaging checks:** `tools/package_hosts.py` fails when a file under `skills/` is untracked and not ignored (git checkouts only), and importing it no longer writes `dist/`. `reports/coverage.json` and `reports/public-coverage.json` are no longer tracked; `record_validation.py` writes the coverage files under `test-results/`, which CI uploads.
- **Exit code 4 for internal errors:** an unexpected exception now exits 4 with `internal error: <type>: <message>` instead of a traceback with exit 1, which automation could not tell apart from lint findings.
- **`plan-lint --strict` catches template placeholders:** `placeholder` (leftover `Replace with ...`, `TBD` or `Unspecified` text) is now a lint advisory, so an unedited template fails `--strict`; `plan-review` reports it with the same question as before.

### Fixed

- **Plan lint never crashes on wrong types:** list or number values for a code `kind`, `layout.direction`, `layout.views`, an element `name` or `description`, and the top-level `evidence` section now give findings. Top-level `evidence` is linted (a string was split into one evidence entry per character, and a number crashed rendering).
- **Fewer false credential matches:** `password: str` in a signature and prose such as "session token: Redis-backed cache" are no longer redacted or reported. The plan `credential` finding names the field (for example `containers.0.description`).
- **No invented cloud:** a deployment whose nodes are all `off-cloud` or `device` no longer gets an "AWS Cloud" (or "Google Cloud") box, and execution environments may sit under an `off-cloud` node.
- **Clearer lint for nameless deployment nodes:** `deployment-node-name` names the node instead of a generic `deployment-shape` finding.
- **`scenario-render --format` accepts spaces** after commas, like the C4 commands.
- **PlantUML output is redacted like every other format:** names, descriptions and members pass through the same credential redaction and control-character filter, so a connection string redacted in Mermaid, SVG and Draw.io no longer appears in `.puml`.
- **Import flows follow real imports:** `plan-draft` and `analyze` read Python imports with `ast` (words like "from" and "import" in comments and docstrings no longer create flows, and standard-library imports such as `import logging` no longer link to a local `logging.py`), resolve relative imports against the importing file, and resolve JavaScript and TypeScript imports with an explicit extension (`./view.js`), multi-line imports and `index` files.
- **One cloud resource per declaration:** `--cloud-profile aws|gcp` counts only Terraform `resource` declarations and CloudFormation `Type:` lines, not references such as `aws_s3_bucket.logs.id` or attachment types (bucket policies, Lambda permissions, IAM members).
- **Infrastructure import edges:** Terraform plan `configuration` references now give edges; a resolved ID shared by several resources (a bucket and its versioning) and tag values no longer give false edges. CloudFormation `!GetAtt`, `Fn::GetAtt`, `!Sub` and `Fn::Sub` references give edges.
- **Overviews keep relationships with `flow_ids: []`:** an empty list no longer drops every relationship from the executive overview.
- **Scenario key:** sequence diagrams say "Arrow = message, in time order from top to bottom" instead of "directed dependency".
- **Read-only files no longer fail a publish:** on Windows, a read-only file in an existing output folder made a successful `--confirm-overwrite` publish exit 2 and leave a `.architecture-stage-*-backup` folder behind. Temporary folders are now removed including read-only files; if one still cannot be removed, the publish reports a warning instead of failing.
- **Edited files that a render replaces are reported:** dry runs and writes list `overwrites_edited`, the generated files edited since the last run that this run writes again.
- **Upgrades drop removed files:** installing a new version over an old one (`tools/install_skill.py`) no longer keeps files that the new version removed.
- **`bootstrap.py --no-browser` checks the rest of `doctor`:** it ignored every doctor failure; now only a missing browser is tolerated.
- **UTF-8 byte-order mark accepted:** plans, models, scenarios and infrastructure files saved with a BOM (Windows PowerShell 5.1 `Out-File`) are read normally.
- **LF line endings on every OS:** generated text files (`.mmd`, `.puml`, reports, JSON) no longer get CRLF on Windows.
- **`--browser auto` tries the installed browser:** when Playwright's Chromium is present but fails to start, `auto` now tries an installed Chrome or Edge before failing.
- **GitHub Copilot:** SKILL.md descriptions are now quoted YAML. Four descriptions contained ": ", which strict YAML parsers such as Copilot's reject, so those skills failed to load.

## 1.2.0 - PlantUML export

Editable C4-PlantUML output for every diagram and scenario.

### Added

- **PlantUML output:** `--format plantuml` (also part of `--format all`) writes C4-PlantUML `.puml` text for every diagram and scenario. Diagrams use the C4 macros (`Person`, `System`, `Container`, `ContainerDb`, `Component`, boundaries and `Deployment_Node`) from the `<C4/...>` library bundled with PlantUML, so they render offline; PlantUML computes its own layout. Claims that are not observed carry a dashed `claim` tag. Scenarios become PlantUML sequence diagrams.

## 1.1.0 - planning workflow, Visio export and new default formats

A planning workflow that checks a plan before anything is drawn, editable Visio output, and Mermaid and PNG as the default formats.

### Added

- **Visio output:** `--format visio` (also part of `--format all`) writes editable `.vsdx` drawings for every diagram and scenario. Boxes keep their role shapes and colours, connectors are glued to the boxes they join, claim status stays dotted, and cloud icons are embedded as PNG.
- **`architecture-plan` skill:** a planning workflow that runs before any diagram is drawn. It covers scope and target levels, sources (brief, documents, `plan-draft` or `import-infra` drafts), a level-by-level interview, evidence and claim status, then a readiness review. The plugin now has ten skills. The question bank, evidence rules, common mistakes and a ready-to-render checklist are in `references/planning.md`.
- **`plan-review` command:** reports for each level (system, container, component, code, deployment) whether it would render, the deepest ready C4 level, evidence and technology coverage, the claim-status mix, and findings with a level and a question for the user. Review findings are `no-people`, `no-external-systems`, `isolated-element`, `missing-technology`, `observed-without-evidence`, `thin-description`, `placeholder`, `unplaced-container`, `crowded-view` and `dropped-flow`, plus the plan-lint findings. `--output` also writes `plan-review.md`, and `--strict` fails on any finding. `c4-diagrams` and `reverse-engineer-c4` now run it before `plan-lint`.
- **`examples --format`:** the starter systems can be written in any format, including `visio` and `all`.

### Changed

- **Default formats are now Mermaid and PNG.** Draw.io joins SVG and Visio as opt-in: pass `--format mermaid,png,drawio` (or `all`) to `render`, `analyze`, `plan-render` and `examples`. `scenario-render` still defaults to every format. Re-rendering with defaults into a folder from an earlier run lists its unedited `.drawio` files under `would_remove` and retires them; add `drawio` to `--format` to keep them.

## 1.0.1 - audit fixes

Fixes from an external audit of 1.0.0, plus two additions.

### Added

- **Claim status:** plan elements and flows accept `status: observed|inferred|proposed|unknown`. Inferred, proposed and unknown claims are drawn dotted with a «status» tag and a notation-key line in SVG, PNG, Draw.io and Mermaid, so a forwarded diagram keeps the distinction; `architecture-report.md` counts claims by status. `plan-draft` and `import-infra` mark their candidates inferred. Plans without `status` render exactly as before.
- **Stale-file cleanup:** each publication records what it generated in `.architecture-suite-manifest.json`. Re-rendering removes earlier generated files that are no longer produced (renamed scopes, dropped levels or formats) if unchanged, keeps edited ones as reported conflicts, and never touches files it did not generate. Dry runs list `would_remove` and `conflicts`.
- **`--level deployment`** publishes only the AWS or Google Cloud deployment diagram and needs evidence only down to containers; the `c4-aws` and `c4-gcp` skills use it.
- Plans accept `tags` on elements, so rule selectors on tags work from plans.

### Fixed

- Terraform `sensitive_values` / `after_sensitive` masks are applied before anything is written (`[SENSITIVE]`), unknown-after-apply values are marked, and findings name the masked attribute paths.
- Infrastructure references need an exact value (`vpc-1` no longer matches `vpc-123`), and CloudFormation resource-level `DependsOn` becomes a `depends-on` relationship.
- An unsupported `deployment.provider` (such as `azure`) is a lint error instead of silently becoming AWS or GCP.
- A forced Google Cloud icon style without artwork keeps the element's service and only omits the icon.
- `plan-draft` and `inventory` refuse output inside the analyzed repository, as SECURITY.md states.
- `plan-draft` no longer models test folders inside a packaging root as components; inventory no longer reports HTTP client calls or `dict.get("key")` as routes.
- `--format all` includes SVG.
- `VALIDATION.json` in host packages lists the skills again instead of NOTICE/LICENSE paths.
- Overview diagrams no longer change between runs (frame order depended on Python hash seeds).
- Text is measured the same way on every host, so Linux no longer wraps labels differently (Pillow picked Raqm when libraqm was installed).
- Infrastructure import:
  - CloudFormation YAML short tags (`!Ref`, `!Sub |`, `!Base64`, `!Equals`, tags in flow sequences, trailing comments) are parsed as data, and `!Ref` creates a reference like the JSON `Ref`.
  - Empty and comment-only YAML documents (a Helm template that renders nothing, `--- # note`) are skipped.
  - Terraform IDs that are unknown until apply or masked no longer match each other as false relationships.
  - Sensitive masks on secret-named attributes are reported again.
  - Relationship order no longer depends on hash seeds.
  - Compose `depends_on` gives one relationship; undeclared services and networks are reported.
  - Distinct Kubernetes names that share a slug get numbered IDs.
- Names in non-Latin scripts or emoji, and names longer than 80 characters, get a short stable hash in their ID, so they no longer collide or produce file names too long to write. Latin names keep their IDs.
- Mermaid escapes `#`, and scenario Mermaid escapes `;`, so user text can no longer break or change the source.
- JSON output falls back to ASCII escapes on a console that cannot encode the text instead of failing.
- Scenario sequence diagrams:
  - Messages after a group no longer sit on its border, and consecutive groups no longer share a border.
  - Nested groups are inset.
  - `else` and `and` branches get divider lines.
- Frame titles in SVG and PNG are drawn over the edges that enter the frame.
- small-multiples packs panels into rows by their own widths, so moderate models fit PNG limits; the PNG size error names the diagram and the limits.
- Source inventory:
  - Files are parsed before secrets are redacted (redaction could break the syntax and lose every declaration); recorded names, routes and members are still redacted.
  - Python syntax errors become plan gaps.
  - Kotlin classes, objects, interfaces and functions get names, class scope and parameters.
- Diff, check and explore inputs:
  - `check` rejects rules and baselines without the right `schema_version` or types.
  - `diff --identities` rejects ids missing from either model.
  - `explore --diff` rejects documents that are not diffs.
  - Diff relationship ids read `source->destination` instead of a Python tuple.
- Plan lint:
  - Messages name the unknown section or flow field and the unknown endpoint, with a close match.
  - Placement and duplicate-ID errors say where they are.
  - Deployment node types of the other provider (for example `project` in an AWS deployment) are errors.
  - A service field of the other provider is an advisory.
- Flow `order` numbers the arrow label (`1. Requests trips`); it was validated and then discarded.
- An explicit `layout` direction of `down` carries over to Mermaid (`flowchart TB`).
- `--overview-style` with a level other than all or overview exits 2 (malformed arguments), as documented.
- AWS service acronyms MSK, KMS, IAM, SES, ECR, ELB and VPC resolve.
- Report evidence lines omit an empty line number or excerpt, and relationship status counts say they are per view.

## 1.0.0 - first public release

Architecture Suite generates enterprise-grade C4 architecture diagrams that you can modify and version control. Every package comes from a plain-text architecture plan and is published as editable Draw.io and Mermaid alongside PNG and SVG, so diagrams live in your repository, are reviewed in pull requests and evolve with the system. It is a versatile plugin with an option for everyone: an executive one-page overview, a cloud deployment view for platform teams, code-level views for developers, or rule checks in CI. Start from a conversation, a requirements document, an existing repository or your infrastructure code. Everything runs offline.

### Features

- **Built for change and version control:** architecture plans are Markdown and models are JSON, so they diff cleanly and fit code review. `diff` shows what changed between two versions, and every diagram can be edited in Draw.io or Mermaid instead of being regenerated from scratch.
- **Nine Claude Code skills, one shared runtime:** `c4-diagrams` (a full L1-L4 package plus overview from requirements, documents or chat), `reverse-engineer-c4` (draft, verify and render C4 from an existing repository), the single-level skills `c4-system`, `c4-container`, `c4-component` and `c4-code`, `c4-overview`, `c4-aws` and `c4-gcp`.
- **Editable architecture plans:** `plan-draft` drafts a Markdown plan from a repository, `plan-lint` checks it and `plan-render` publishes every C4 level or a single one, with fidelity reports.
- **An option for every audience:** five overview styles (executive, progressive, hierarchy, small-multiples and complete), the full C4 depth from system context to code, and output in Draw.io, Mermaid, PNG and SVG.
- **AWS and Google Cloud deployment diagrams** with the official icon sets (Google Cloud modern and legacy) bundled and checksum-verified.
- **Source inventory** for Python, C#, Java, Kotlin, Go, JavaScript, TypeScript and TSX, recording declarations, imports, routes and configuration with evidence and confidence.
- **Infrastructure import** from Terraform plan JSON, CloudFormation/CDK, Kubernetes/Helm and Compose into a topology and an editable plan.
- **Request scenarios** rendered as sequence diagrams (alt/opt/loop/par groups).
- **Architecture diffs and rule checks:** compare two models, and enforce allow/deny dependency rules with baselines and a CI-friendly `--fail-on error`.
- **Read-only offline HTML explorer** with search, filters, drill-down, evidence inspection, scenarios and diffs, in one shareable file.
- **Safe by default:** no code is executed from analyzed repositories. Scans are bounded, credential-like values are redacted, every write needs `--confirm-write` (dry runs available), and output is staged with rollback.

### Install and platforms

- **Claude Code:** install from the `latest` branch for automatic updates, or pin a version with its `architecture-suite-<version>` branch. Codex, GitHub Copilot and Factory archives are attached to each GitHub release.
- **Python 3.11-3.14 on Windows, macOS and Linux.** A one-time bootstrap installs hash-pinned dependencies into `~/.architecture-suite/runtime` (Chromium optional, for PNG). After that everything runs offline, and `doctor` checks the installation.
- **Apache-2.0**, with a NOTICE for bundled third-party assets (ELK, Roboto, AWS and Google Cloud icons).
