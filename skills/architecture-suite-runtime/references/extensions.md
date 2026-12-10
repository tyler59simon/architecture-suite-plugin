# Extended architecture workflows

The canonical C4 model is schema 3.0. Opt-in companion documents use independent `/v1` versions. Generation is offline after setup; no MCP server or repository execution is introduced.

## Portable installation

Run `python <skills-dir>/architecture-suite-runtime/scripts/bootstrap.py` once to set up the dependency environment at `~/.architecture-suite/runtime`. It installs hash-pinned dependencies, plus Chromium for layout when Node.js is missing, then runs doctor. Run commands with that environment's Python and the skill's launcher, `scripts/architecture-suite.py` (see [runtime.md](runtime.md)).

The ten skills (`architecture-plan`, `c4-diagrams`, `reverse-engineer-c4`, `c4-system`, `c4-container`, `c4-component`, `c4-code`, `c4-overview`, `c4-aws`, `c4-gcp`) and the shared `architecture-suite-runtime` folder are installed as sibling folders. `python tools/package_hosts.py` produces deterministic ZIP archives in `dist/hosts`. Claude Code and Factory packages include a `plugin.json`; Codex and Copilot packages contain repository skill layouts. Extract project packages into the repository. Claude Code users normally install from the marketplace on the `latest` branch instead (see the README).

`python tools/install_skill.py --host codex|claude|copilot|factory|all --scope user|project [--project <directory>] [--confirm-overwrite]` installs all skills and the runtime without editing agent configuration. Project scope requires `--project`. Backups remain outside skill discovery folders. CLI dependencies are installed separately through bootstrap.

Claude Code behavior is covered by the `claude plugin eval` suite in `evals/`. Codex, Copilot and Factory packages are package-validated; their agent behavior is not separately evaluated.

## Source inventory

```text
architecture-suite inventory --repo <repository> --output <inventory-dir> --confirm-write
```

Python uses AST; C#, Java, Kotlin, Go, JavaScript, TypeScript and TSX use pinned Tree-sitter packages. The inventory records declarations, imports, explicit route annotations/calls (with the HTTP `method` when the annotation names one, otherwise null), with class and controller prefixes (Spring `@RequestMapping`, C# `[Route]`, NestJS `@Controller`) and Flask blueprint prefixes joined onto their routes. A `register_blueprint(..., url_prefix=...)` in another file is applied when its argument names exactly one blueprint; those routes have confidence 0.6 and a `prefix_reference`. Not resolved, so those routes are left out or keep the blueprint's own prefix: C# actions without a class `[Route]` (conventional routing), NestJS controllers whose path is not a string literal, nested blueprints and FastAPI router prefixes. The inventory also records unresolved calls and configuration addresses with evidence and confidence. Single-candidate import matching is conservative and is not compiler-level symbol resolution. Foreign-language declarations also feed the existing analyzer's code views. No builds, language servers, application code or repository dependency installation runs. Framework/configuration matching is partial and remains reviewable.

## Infrastructure imports

```text
architecture-suite import-infra --input <artifact> [--input <artifact>] --output <topology-dir> --confirm-write
```

Inputs: Terraform plan JSON, CloudFormation/CDK templates, Kubernetes manifests/rendered Helm YAML, and Compose YAML. Outputs are `topology.json` and an editable `architecture-plan.md`. `architecture-topology/v1` contains resources, relationships, explicit bindings and unresolved findings. Terraform plan `configuration` references (`bucket = aws_s3_bucket.logs.id`), Terraform resolved resource IDs (an ID shared by several resources, and tag or label values, never count), CloudFormation `Ref`, `GetAtt` and `Sub` (`${Name}`) references, Compose dependencies, Kubernetes Service selectors (matching Pod labels and workload template labels) and Ingress backends can establish edges; each Service gets a finding naming the workloads its selector matched, or none. Unsupported expressions remain unresolved; this importer does not execute infrastructure code or evaluate all provider semantics.

When the input has networks, subnets, clusters or load balancers, the plan also gets a drafted `deployment` section, built from those references:

- AWS (Terraform and CloudFormation): a VPC becomes a `vpc` node in its region (the availability zones of its subnets, minus the letter) under an `AWS account` node; each subnet a `subnet` node in an `availability-zone` node; an ALB or NLB a `load-balancer` infrastructure node on its VPC; an EKS cluster a `cluster` node. An Auto Scaling group or ECS service runs in an `execution-environment` on each subnet it names, placed once per subnet with the zone as its deployment group; an EC2 instance is placed on its subnet. `desired_count` (ECS) or `desired_capacity`, `min_size` and `max_size` (Auto Scaling) become the execution environment's `instances` when the workload uses one subnet.
- Google Cloud (Terraform): a network becomes a `vpc` node in the project (named by the resources' `project`), a subnetwork a `subnet` node, a GKE cluster a `cluster` node in its subnetwork, a forwarding rule a `load-balancer` and a security policy (global or regional) a `waf`. Each project the resources name gets its own `project` node. A managed instance group runs in an `execution-environment` on the subnetwork of its instance template, with `target_size` as its count; without a subnetwork in the input it is placed on its region, without a count. A Cloud Run service is placed on its `location` region, even when it names a subnetwork for VPC egress.
- Azure (Terraform `azurerm`): nodes nest as `Azure subscription` (always a placeholder to rename), then a `resource-group` named by the resources' `resource_group_name`, a `region` from their `location` (`West Europe` and `westeurope` are one region; a group with resources in two regions holds two region frames), a `vnet` for each virtual network and a `subnet` for each `azurerm_subnet`. Inline `subnet` blocks of a virtual network are a gap, not nodes. An AKS cluster is a `cluster` node in the subnet of its default node pool. An Application Gateway or internal load balancer is a `load-balancer` on its VNet; a public load balancer, WAF policy, firewall, NAT gateway, VPN gateway or API Management sits on its region; Front Door (`cdn`), its firewall policy and DNS zones sit on the resource group. A virtual machine reaches its subnet through its network interface, a container app through its environment's subnet; a scale set runs in an `execution-environment` with `instances` as its count. Azure subnets span zones, so a workload that names zones (`zone` or `zones`) is drawn in an `availability-zone` node inside its subnet, once per zone, with the zone as its deployment group; a count across several zones is a gap, never divided. App Service and Function Apps are placed on their region (the `Azure region` placeholder when their location is unstated); another workload whose subnet is not in the input sits on its region with a gap. A subnet whose `virtual_network_name` is not a reference takes the one VNet with that name in its resource group. A backend pool reaches a virtual machine through its network interface association, and Front Door routes to an origin only through a route, not through the origin group's profile. Azure resource IDs match case-insensitively.
- Kubernetes: a Deployment or StatefulSet runs in an `execution-environment` with `replicas` as its count, in the EKS, GKE or AKS cluster from the same import; a Service of type LoadBalancer becomes a `load-balancer` and an Ingress an `ingress` on that cluster. Without exactly one cluster in the import, nothing is placed.
- Links: a load balancer links to the workloads its listeners, target groups, URL maps, backend services or Services route to; a walk that has reached a backend never climbs to another frontend's listeners or URL maps, and `depends-on` ordering is not a route. A security policy links to the load balancer whose backends use it.
- Zones: a workload placed in several zones gets each zone as a deployment group; a workload in one zone joins every zone group, so the multi-zone workloads beside it link to it from each zone.

Networks, subnets, clusters, load balancers and their plumbing (listeners, target groups, templates, proxies, URL maps, backend services) leave `containers`; workloads, Kubernetes Services that are not drawn as load balancers, and everything else stay. Nothing the input does not state is guessed: an unnamed account, an unstated zone, region or project, a count split across subnets, a count of 0, a workload with no subnet, and a container that refers to a subnet each become a `gaps` entry naming the resource. `examples/cli-features/infrastructure-aws` shows the result for a Terraform plan.

Optional `--bindings <mapping.json> --model <model.json>` maps topology resource IDs to existing container IDs. Unknown resources/containers fail. Import order determines `input-N-` resource prefixes; preserve input ordering for repeatable imports. Bindings are recorded in the topology sidecar. With bindings and a drafted deployment (Compose input, and Kubernetes without a cluster, draft none), `deployment-plan.md` holds that deployment with each bound workload replaced by its container id, ready to copy into the model's plan. Its gaps are the draft's gaps plus one for each unbound workload (its placements, links and execution environments are left out) and one for each bound resource the draft did not place.

## Structured scenarios

`scenario-lint --model <model.json> --scenario <scenario.json>` checks a scenario. `scenario-render` accepts the same inputs plus `--output` and `--format all|mermaid,svg,drawio,png,visio,plantuml`.

`architecture-scenario/v1` requires name, a unique participants array of canonical element IDs, and steps. Message/response steps have `from`, `to`, `description`, and optional `type`. Groups have type alt/opt/loop/par, condition and steps. Alt/par groups may include branches, each with condition and steps. Nesting is limited to 12. SVG, PNG, editable Draw.io and Visio share sequence geometry; Mermaid uses sequenceDiagram and PlantUML a sequence diagram. See the generated [scenario example](../samples/extensions/scenario.json).

## Differences and rules

```text
architecture-suite diff --before <model.json> --after <model.json> --output <diff-dir> --confirm-write
architecture-suite check --model <model.json> --rules <rules.json> --output <check-dir> --confirm-write
```

Differences match element IDs and relationship endpoints; generated relationship ordinals and evidence/confidence changes do not create structural drift. Deployment is compared in five sections: `environments`, `nodes`, `infrastructure_nodes`, `instances` and `deployment_relationships`. An instance is named `<element-id>@<node-id>` and a deployment relationship by its ends (`<source>-><destination>`, instance ends as `element@node`), so renumbered instances and links are not changes; deployment groups compare as sets. A changed claim `status` (for example proposed to observed) is reported as a change. `--identities <mapping.json>` supplies explicit old-to-new identity mappings for element, deployment node and infrastructure node ids. No fuzzy rename matching is performed. A plan that pins an element's `id` keeps that id through a rename, so no mapping is needed. When an id itself changes (a name-derived id after a rename, or a pinned id that was edited), `--identities` maps the old id to the new one.

Rules use `architecture-rules/v1` and a rules array. Each rule has unique id, effect allow/deny, optional source/destination selectors and severity error/warning. Selectors accept arrays of ids, types and tags (plans set `tags` on elements); selector fields combine with AND. Within a field, `ids` and `types` match any listed value, while `tags` match only elements that carry every listed tag. An empty selector matches all elements. An allow rule constrains destinations for matching sources; a deny rule rejects matching pairs. A flow appears in several views (container, component, code); each rule reports it once, at the most specific level that breaks the rule. No rule executes code.

Checks default to report-only. `--fail-on error` returns 1 for new error findings; `--baseline <previous-baseline.json>` accepts reviewed fingerprints from a prior check. Reports include JSON, a Markdown summary table and a candidate baseline; updating the reviewed baseline is an explicit author action. Malformed inputs fail regardless of report-only policy. CI uploads artifacts without comments, pushes or branch-protection changes.

## Read-only offline explorer

```text
architecture-suite explore --model <model.json> [--scenario <scenario.json>] [--diff <diff.json>] --output <explorer-dir> --confirm-write
```

Open `explorer.html` directly. It embeds diagrams/data/fonts/icons, supports search, type filters, keyboard-operable containment trees, view selection, element/evidence inspection, drill-down to repeated scopes, scenarios, gaps and diff inspection. It cannot edit or write plans. Evidence locations are displayed rather than fetched from local disk. Files can be shared offline; inspect evidence before sharing.

All writing extension commands accept dry-run and existing write/overwrite controls. Their output directories use transactional staging and path checks. Each command owns its own files in `.architecture-suite-manifest.json`, so a scenario rendered into a C4 output folder never removes the C4 diagrams (see runtime.md). Examples are under `samples/extensions`.
