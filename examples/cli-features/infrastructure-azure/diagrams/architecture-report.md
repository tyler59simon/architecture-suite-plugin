# Imported Infrastructure

Internal

Imported declarations; ownership requires review

## Evidence

- evidence-1: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json (azurerm_linux_virtual_machine_scale_set.api)
- evidence-10: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json (azurerm_subnet.gateway)
- evidence-11: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json (azurerm_subnet.app)
- evidence-12: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json (azurerm_subnet.aks)
- evidence-13: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json (azurerm_kubernetes_cluster.main)
- evidence-2: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json (azurerm_linux_virtual_machine.worker)
- evidence-3: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json (azurerm_linux_web_app.portal)
- evidence-4: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json (azurerm_cosmosdb_account.ledger)
- evidence-5: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json (azurerm_key_vault.main)
- evidence-6: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json (azurerm_virtual_network.main)
- evidence-7: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json (azurerm_cdn_frontdoor_profile.main)
- evidence-8: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json (azurerm_web_application_firewall_policy.main)
- evidence-9: examples/cli-features/infrastructure-inputs/azure-terraform-plan.json (azurerm_application_gateway.main)

## Assumptions


## Gaps

- Azure subscription: the input does not name it; rename the `Azure subscription` node
- input-0-azurerm-linux-virtual-machine-scale-set-api: 6 instances across 3 zones; the count per zone is not stated

## Elements

| Name | Type | Technology | Cloud service | Description | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| Imported Infrastructure | software system |  |  | Reviewable infrastructure candidates |  |  |
| ledger | container |  | Azure Cosmos DB | azurerm_cosmosdb_account | inferred | evidence-4 |
| main (Key Vaults) | container |  | Key Vaults | azurerm_key_vault | inferred | evidence-5 |
| api | container |  | VM Scale Sets | azurerm_linux_virtual_machine_scale_set | inferred | evidence-1 |
| worker (Virtual Machine) | container |  | Virtual Machine | azurerm_linux_virtual_machine | inferred | evidence-2 |
| portal (App Services) | container |  | App Services | azurerm_linux_web_app | inferred | evidence-3 |

## Claim status

- inferred: 5 elements, 0 relationships (counted per view; a flow can appear at several levels)
- not stated: 1 elements, 0 relationships (counted per view; a flow can appear at several levels)

## Deployment views

- `06-deployment/`: Default (Azure)

## Where each part runs

| Environment | Part | Runs in | Status | Source |
| --- | --- | --- | --- | --- |
| Default | api | Microsoft Azure > Azure subscription > rg-paystream > westeurope > main (virtual network) > app > Zone 1 > api instances | inferred | examples/cli-features/infrastructure-inputs/azure-terraform-plan.json (azurerm_linux_virtual_machine_scale_set.api) |
| Default | api | Microsoft Azure > Azure subscription > rg-paystream > westeurope > main (virtual network) > app > Zone 2 > api instances | inferred | examples/cli-features/infrastructure-inputs/azure-terraform-plan.json (azurerm_linux_virtual_machine_scale_set.api) |
| Default | api | Microsoft Azure > Azure subscription > rg-paystream > westeurope > main (virtual network) > app > Zone 3 > api instances | inferred | examples/cli-features/infrastructure-inputs/azure-terraform-plan.json (azurerm_linux_virtual_machine_scale_set.api) |
| Default | worker (Virtual Machine) | Microsoft Azure > Azure subscription > rg-paystream > westeurope > main (virtual network) > app > Zone 1 | inferred | examples/cli-features/infrastructure-inputs/azure-terraform-plan.json (azurerm_linux_virtual_machine.worker) |
| Default | portal (App Services) | Microsoft Azure > Azure subscription > rg-paystream > westeurope | inferred | examples/cli-features/infrastructure-inputs/azure-terraform-plan.json (azurerm_linux_web_app.portal) |
| Default | main (load balancer) | Microsoft Azure > Azure subscription > rg-paystream > westeurope > main (virtual network) | inferred | examples/cli-features/infrastructure-inputs/azure-terraform-plan.json (azurerm_application_gateway.main) |
| Default | main (cdn) | Microsoft Azure > Azure subscription > rg-paystream | inferred | examples/cli-features/infrastructure-inputs/azure-terraform-plan.json (azurerm_cdn_frontdoor_profile.main) |
| Default | main (waf) | Microsoft Azure > Azure subscription > rg-paystream > westeurope | inferred | examples/cli-features/infrastructure-inputs/azure-terraform-plan.json (azurerm_web_application_firewall_policy.main) |

## Layout verification

```json
{
  "ok": true,
  "diagrams": {
    "06-deployment/deployment": {
      "findings": [],
      "warnings": [],
      "crossings": 0,
      "bends": 2,
      "detour_excess_max": 0,
      "label_reach_max": 78,
      "aspect_ratio": 1.039,
      "name_px_on_screen": 16,
      "score": 7.038795986622073,
      "advisories": []
    }
  }
}
```
