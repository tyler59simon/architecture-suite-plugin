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
- id: input-0-azurerm-linux-virtual-machine-scale-set-api
  name: api
  description: azurerm_linux_virtual_machine_scale_set
  azure_service: VM Scale Sets
  evidence: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json
    (azurerm_linux_virtual_machine_scale_set.api)
  status: inferred
- id: input-0-azurerm-linux-virtual-machine-worker
  name: worker (Virtual Machine)
  description: azurerm_linux_virtual_machine
  azure_service: Virtual Machine
  evidence: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json
    (azurerm_linux_virtual_machine.worker)
  status: inferred
- id: input-0-azurerm-linux-web-app-portal
  name: portal (App Services)
  description: azurerm_linux_web_app
  azure_service: App Services
  evidence: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json
    (azurerm_linux_web_app.portal)
  status: inferred
- id: input-0-azurerm-cosmosdb-account-ledger
  name: ledger
  description: azurerm_cosmosdb_account
  azure_service: Azure Cosmos DB
  evidence: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json
    (azurerm_cosmosdb_account.ledger)
  status: inferred
- id: input-0-azurerm-key-vault-main
  name: main (Key Vaults)
  description: azurerm_key_vault
  azure_service: Key Vault
  evidence: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json
    (azurerm_key_vault.main)
  status: inferred
flows: []
assumptions: []
gaps:
- 'Azure subscription: the input does not name it; rename the `Azure subscription`
  node'
- 'input-0-azurerm-linux-virtual-machine-scale-set-api: 6 instances across 3 zones;
  the count per zone is not stated'
deployment:
  provider: azure
  nodes:
  - id: azure-subscription
    name: Azure subscription
    type: subscription
    status: unknown
    children:
    - id: azure-rg-rg-paystream
      name: rg-paystream
      type: resource-group
      evidence: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json
        (azurerm_virtual_network.main)
      status: inferred
      infrastructure:
      - id: input-0-azurerm-cdn-frontdoor-profile-main
        name: main (cdn)
        role: cdn
        evidence: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json
          (azurerm_cdn_frontdoor_profile.main)
        status: inferred
        azure_service: Front Door and CDN Profiles
      children:
      - id: azure-region-westeurope-rg-rg-paystream
        name: westeurope
        type: region
        evidence: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json
          (azurerm_virtual_network.main)
        status: inferred
        infrastructure:
        - id: input-0-azurerm-web-application-firewall-policy-main
          name: main (waf)
          role: waf
          evidence: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json
            (azurerm_web_application_firewall_policy.main)
          status: inferred
          azure_service: Web Application Firewall Policies(WAF)
        children:
        - id: input-0-azurerm-virtual-network-main
          name: main (virtual network)
          type: vnet
          evidence: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json
            (azurerm_virtual_network.main)
          status: inferred
          infrastructure:
          - id: input-0-azurerm-application-gateway-main
            name: main (load balancer)
            role: load-balancer
            evidence: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json
              (azurerm_application_gateway.main)
            status: inferred
            azure_service: Application Gateways
          children:
          - id: input-0-azurerm-subnet-gateway
            name: gateway (subnet)
            type: subnet
            evidence: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json
              (azurerm_subnet.gateway)
            status: inferred
          - id: input-0-azurerm-subnet-app
            name: app
            type: subnet
            evidence: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json
              (azurerm_subnet.app)
            status: inferred
            children:
            - id: zone-input-0-azurerm-subnet-app-1
              name: Zone 1
              type: availability-zone
              evidence: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json
                (azurerm_linux_virtual_machine_scale_set.api)
              status: inferred
              children:
              - id: ee-zone-input-0-azurerm-subnet-app-1-input-0-azurerm-linux-virtual-machine-scale-set-api
                name: api instances
                type: execution-environment
                evidence: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json
                  (azurerm_linux_virtual_machine_scale_set.api)
                status: inferred
            - id: zone-input-0-azurerm-subnet-app-2
              name: Zone 2
              type: availability-zone
              evidence: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json
                (azurerm_linux_virtual_machine_scale_set.api)
              status: inferred
              children:
              - id: ee-zone-input-0-azurerm-subnet-app-2-input-0-azurerm-linux-virtual-machine-scale-set-api
                name: api instances
                type: execution-environment
                evidence: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json
                  (azurerm_linux_virtual_machine_scale_set.api)
                status: inferred
            - id: zone-input-0-azurerm-subnet-app-3
              name: Zone 3
              type: availability-zone
              evidence: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json
                (azurerm_linux_virtual_machine_scale_set.api)
              status: inferred
              children:
              - id: ee-zone-input-0-azurerm-subnet-app-3-input-0-azurerm-linux-virtual-machine-scale-set-api
                name: api instances
                type: execution-environment
                evidence: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json
                  (azurerm_linux_virtual_machine_scale_set.api)
                status: inferred
          - id: input-0-azurerm-subnet-aks
            name: aks
            type: subnet
            evidence: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json
              (azurerm_subnet.aks)
            status: inferred
            children:
            - id: input-0-azurerm-kubernetes-cluster-main
              name: main (Kubernetes Services)
              type: cluster
              evidence: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json
                (azurerm_kubernetes_cluster.main)
              status: inferred
  placements:
  - element: input-0-azurerm-linux-virtual-machine-scale-set-api
    node: ee-zone-input-0-azurerm-subnet-app-1-input-0-azurerm-linux-virtual-machine-scale-set-api
    evidence: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json
      (azurerm_linux_virtual_machine_scale_set.api)
    status: inferred
    groups:
    - Zone 1
  - element: input-0-azurerm-linux-virtual-machine-scale-set-api
    node: ee-zone-input-0-azurerm-subnet-app-2-input-0-azurerm-linux-virtual-machine-scale-set-api
    evidence: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json
      (azurerm_linux_virtual_machine_scale_set.api)
    status: inferred
    groups:
    - Zone 2
  - element: input-0-azurerm-linux-virtual-machine-scale-set-api
    node: ee-zone-input-0-azurerm-subnet-app-3-input-0-azurerm-linux-virtual-machine-scale-set-api
    evidence: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json
      (azurerm_linux_virtual_machine_scale_set.api)
    status: inferred
    groups:
    - Zone 3
  - element: input-0-azurerm-linux-virtual-machine-worker
    node: zone-input-0-azurerm-subnet-app-1
    evidence: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json
      (azurerm_linux_virtual_machine.worker)
    status: inferred
    groups:
    - Zone 1
    - Zone 2
    - Zone 3
  - element: input-0-azurerm-linux-web-app-portal
    node: azure-region-westeurope-rg-rg-paystream
    evidence: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json
      (azurerm_linux_web_app.portal)
    status: inferred
  links:
  - from: input-0-azurerm-web-application-firewall-policy-main
    to: input-0-azurerm-application-gateway-main
    description: Filters requests
  - from: input-0-azurerm-application-gateway-main
    to: input-0-azurerm-linux-virtual-machine-scale-set-api
    description: Routes requests
  - from: input-0-azurerm-cdn-frontdoor-profile-main
    to: input-0-azurerm-linux-web-app-portal
    description: Routes requests
```
