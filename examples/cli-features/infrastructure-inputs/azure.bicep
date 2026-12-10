// PayStream on Azure: the same deployment as azure-arm.json and azure-terraform-plan.json.

@description('Region for every regional resource')
param location string = 'westeurope'
param vnetName string = 'paystream-vnet'
param instanceCount int = 6
@secure()
param adminPassword string

var appSubnetId = vnet.properties.subnets[1].id

resource vnet 'Microsoft.Network/virtualNetworks@2023-09-01' = {
  name: vnetName
  location: location
  properties: {
    addressSpace: {
      addressPrefixes: ['10.30.0.0/16']
    }
    subnets: [
      { name: 'snet-gateway', properties: { addressPrefix: '10.30.0.0/24' } }
      { name: 'snet-app', properties: { addressPrefix: '10.30.1.0/24' } }
    ]
  }

  resource aksSubnet 'subnets' = {
    name: 'snet-aks'
    properties: {
      addressPrefix: '10.30.2.0/23'
    }
  }
}

resource gatewayIp 'Microsoft.Network/publicIPAddresses@2023-09-01' = {
  name: 'pip-gateway'
  location: location
  sku: { name: 'Standard' }
  properties: {
    publicIPAllocationMethod: 'Static'
  }
}

resource wafPolicy 'Microsoft.Network/ApplicationGatewayWebApplicationFirewallPolicies@2023-09-01' = {
  name: 'waf-paystream'
  location: location
  properties: {
    policySettings: { mode: 'Prevention' }
  }
}

resource gateway 'Microsoft.Network/applicationGateways@2023-09-01' = {
  name: 'agw-paystream'
  location: location
  properties: {
    gatewayIPConfigurations: [
      { name: 'gateway', properties: { subnet: { id: vnet.properties.subnets[0].id } } }
    ]
    frontendIPConfigurations: [
      { name: 'public', properties: { publicIPAddress: { id: gatewayIp.id } } }
    ]
    backendAddressPools: [
      { name: 'api' }
    ]
    firewallPolicy: { id: wafPolicy.id }
  }
}

resource scaleSet 'Microsoft.Compute/virtualMachineScaleSets@2024-03-01' = {
  name: 'vmss-payments-api'
  location: location
  zones: ['1', '2', '3']
  sku: {
    name: 'Standard_D2s_v5'
    capacity: instanceCount
  }
  properties: {
    virtualMachineProfile: {
      osProfile: {
        adminUsername: 'payments'
        adminPassword: adminPassword
      }
      networkProfile: {
        networkInterfaceConfigurations: [
          {
            name: 'nic'
            properties: {
              ipConfigurations: [
                {
                  name: 'ip'
                  properties: {
                    subnet: { id: appSubnetId }
                    applicationGatewayBackendAddressPools: [
                      { id: resourceId('Microsoft.Network/applicationGateways/backendAddressPools', gateway.name, 'api') }
                    ]
                  }
                }
              ]
            }
          }
        ]
      }
    }
  }
}

resource workerNic 'Microsoft.Network/networkInterfaces@2023-09-01' = {
  name: 'nic-worker'
  location: location
  properties: {
    ipConfigurations: [
      { name: 'ip', properties: { subnet: { id: appSubnetId } } }
    ]
  }
}

resource worker 'Microsoft.Compute/virtualMachines@2024-03-01' = {
  name: 'vm-settlement-worker'
  location: location
  zones: ['1']
  properties: {
    networkProfile: {
      networkInterfaces: [
        { id: workerNic.id }
      ]
    }
  }
}

resource aks 'Microsoft.ContainerService/managedClusters@2024-05-01' = {
  name: 'aks-paystream'
  location: location
  properties: {
    dnsPrefix: 'paystream'
    agentPoolProfiles: [
      { name: 'system', vnetSubnetID: vnet::aksSubnet.id }
    ]
  }
}

resource plan 'Microsoft.Web/serverfarms@2023-12-01' = {
  name: 'asp-portal'
  location: location
  sku: { name: 'P1v3' }
  kind: 'linux'
}

resource portal 'Microsoft.Web/sites@2023-12-01' = {
  name: 'app-merchant-portal'
  location: location
  properties: {
    serverFarmId: plan.id
  }
}

resource frontDoor 'Microsoft.Cdn/profiles@2024-02-01' = {
  name: 'afd-paystream'
  location: 'global'
  sku: { name: 'Premium_AzureFrontDoor' }
}

resource endpoint 'Microsoft.Cdn/profiles/afdEndpoints@2024-02-01' = {
  parent: frontDoor
  name: 'paystream'
  location: 'global'
}

resource originGroup 'Microsoft.Cdn/profiles/originGroups@2024-02-01' = {
  parent: frontDoor
  name: 'portal'
}

resource origin 'Microsoft.Cdn/profiles/originGroups/origins@2024-02-01' = {
  parent: originGroup
  name: 'portal'
  properties: {
    hostName: portal.properties.defaultHostName
  }
}

resource route 'Microsoft.Cdn/profiles/afdEndpoints/routes@2024-02-01' = {
  parent: endpoint
  name: 'portal'
  properties: {
    originGroup: { id: originGroup.id }
  }
}

resource ledger 'Microsoft.DocumentDB/databaseAccounts@2024-05-15' = {
  name: 'cosmos-ledger'
  location: location
  properties: {
    databaseAccountOfferType: 'Standard'
  }
}

resource vault 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: 'kv-paystream'
  location: location
  properties: {
    sku: { family: 'A', name: 'standard' }
    tenantId: subscription().tenantId
  }
}
