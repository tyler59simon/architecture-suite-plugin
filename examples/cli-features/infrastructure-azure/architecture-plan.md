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
  status: inferred
- id: input-0-azurerm-linux-virtual-machine-worker
  name: worker (Virtual Machine)
  description: azurerm_linux_virtual_machine
  azure_service: Virtual Machine
  evidence: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json
  status: inferred
- id: input-0-azurerm-linux-web-app-portal
  name: portal (App Services)
  description: azurerm_linux_web_app
  azure_service: App Services
  evidence: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json
  status: inferred
- id: input-0-azurerm-cosmosdb-account-ledger
  name: ledger
  description: azurerm_cosmosdb_account
  azure_service: Azure Cosmos DB
  evidence: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json
  status: inferred
- id: input-0-azurerm-key-vault-main
  name: main (Key Vaults)
  description: azurerm_key_vault
  azure_service: Key Vault
  evidence: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json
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
    children:
    - id: azure-rg-rg-paystream
      name: rg-paystream
      type: resource-group
      infrastructure:
      - id: input-0-azurerm-cdn-frontdoor-profile-main
        name: main (cdn)
        role: cdn
        status: inferred
        azure_service: Front Door and CDN Profiles
      children:
      - id: azure-region-westeurope-rg-rg-paystream
        name: westeurope
        type: region
        infrastructure:
        - id: input-0-azurerm-web-application-firewall-policy-main
          name: main (waf)
          role: waf
          status: inferred
          azure_service: Web Application Firewall Policies(WAF)
        children:
        - id: input-0-azurerm-virtual-network-main
          name: main (virtual network)
          type: vnet
          infrastructure:
          - id: input-0-azurerm-application-gateway-main
            name: main (load balancer)
            role: load-balancer
            status: inferred
            azure_service: Application Gateways
          children:
          - id: input-0-azurerm-subnet-gateway
            name: gateway (subnet)
            type: subnet
          - id: input-0-azurerm-subnet-app
            name: app
            type: subnet
            children:
            - id: zone-input-0-azurerm-subnet-app-1
              name: Zone 1
              type: availability-zone
              children:
              - id: ee-zone-input-0-azurerm-subnet-app-1-input-0-azurerm-linux-virtual-machine-scale-set-api
                name: api instances
                type: execution-environment
            - id: zone-input-0-azurerm-subnet-app-2
              name: Zone 2
              type: availability-zone
              children:
              - id: ee-zone-input-0-azurerm-subnet-app-2-input-0-azurerm-linux-virtual-machine-scale-set-api
                name: api instances
                type: execution-environment
            - id: zone-input-0-azurerm-subnet-app-3
              name: Zone 3
              type: availability-zone
              children:
              - id: ee-zone-input-0-azurerm-subnet-app-3-input-0-azurerm-linux-virtual-machine-scale-set-api
                name: api instances
                type: execution-environment
          - id: input-0-azurerm-subnet-aks
            name: aks
            type: subnet
            children:
            - id: input-0-azurerm-kubernetes-cluster-main
              name: main (Kubernetes Services)
              type: cluster
  placements:
  - element: input-0-azurerm-linux-virtual-machine-scale-set-api
    node: ee-zone-input-0-azurerm-subnet-app-1-input-0-azurerm-linux-virtual-machine-scale-set-api
    groups:
    - Zone 1
  - element: input-0-azurerm-linux-virtual-machine-scale-set-api
    node: ee-zone-input-0-azurerm-subnet-app-2-input-0-azurerm-linux-virtual-machine-scale-set-api
    groups:
    - Zone 2
  - element: input-0-azurerm-linux-virtual-machine-scale-set-api
    node: ee-zone-input-0-azurerm-subnet-app-3-input-0-azurerm-linux-virtual-machine-scale-set-api
    groups:
    - Zone 3
  - element: input-0-azurerm-linux-virtual-machine-worker
    node: zone-input-0-azurerm-subnet-app-1
    groups:
    - Zone 1
    - Zone 2
    - Zone 3
  - element: input-0-azurerm-linux-web-app-portal
    node: azure-region-westeurope-rg-rg-paystream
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
