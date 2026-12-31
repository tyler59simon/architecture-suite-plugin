"""Conservative static AWS, GCP and Azure signals; SDK usage and endpoints never establish
deployment topology."""

from __future__ import annotations
import re
from .aws import resolve_service

# Service label -> (Terraform resource types, CloudFormation types, SDK pattern). Only
# declarations count as infrastructure: `resource "aws_s3_bucket" "x"` (HCL),
# `"aws_s3_bucket": {` (.tf.json) and `Type: AWS::S3::Bucket`, not references
# (`aws_s3_bucket.x.id`) or attachment types (bucket policies, Lambda permissions).
AWS_SERVICES = {
    "Amazon Simple Storage Service": (
        ["aws_s3_bucket"],
        ["S3::Bucket"],
        r"boto3\.(?:client|resource)\(['\"]s3['\"]|@aws-sdk/client-s3|software\.amazon\.awssdk\.services\.s3|Amazon\.S3",
    ),
    "AWS Lambda": (
        ["aws_lambda_function"],
        ["Lambda::Function"],
        r"@aws-sdk/client-lambda|boto3\.client\(['\"]lambda['\"]",
    ),
    "Amazon DynamoDB": (
        ["aws_dynamodb_table"],
        ["DynamoDB::Table", "DynamoDB::GlobalTable"],
        r"@aws-sdk/client-dynamodb|boto3\.(?:client|resource)\(['\"]dynamodb['\"]",
    ),
    "Amazon Simple Queue Service": (
        ["aws_sqs_queue"],
        ["SQS::Queue"],
        r"@aws-sdk/client-sqs|boto3\.client\(['\"]sqs['\"]",
    ),
    "Amazon Elastic Container Service": (
        ["aws_ecs_service", "aws_ecs_cluster"],
        ["ECS::Service", "ECS::Cluster"],
        r"@aws-sdk/client-ecs",
    ),
    "Amazon Relational Database Service": (
        ["aws_db_instance", "aws_rds_cluster"],
        ["RDS::DBInstance", "RDS::DBCluster"],
        None,
    ),
    "Amazon Elastic Compute Cloud": (["aws_instance"], ["EC2::Instance"], None),
}


def declaration_pattern(terraform: list[str], cloud: str, stacks: list[str]) -> re.Pattern:
    """Terraform `resource "type" "name"` / .tf.json `"type": {`, and stack `Type: <cloud>::X`."""
    types = "|".join(re.escape(t) for t in terraform)
    kinds = "|".join(re.escape(t) for t in stacks) or "(?!)"
    return re.compile(
        rf"\bresource\s+\"(?:{types})\"\s+\""
        rf"|\"(?:{types})\"\s*:\s*\{{"
        rf"|\bType[\"']?\s*:\s*[\"']?{cloud}::(?:{kinds})(?![\w:])"
    )


AWS_PATTERNS = {
    service: (
        declaration_pattern(terraform, "AWS", stacks),
        re.compile(sdk, re.I) if sdk else None,
    )
    for service, (terraform, stacks, sdk) in AWS_SERVICES.items()
}


def declared_name(text: str, start: int) -> str:
    """What a file calls the resource declared at `start`: a Terraform or Bicep name, a
    template's logical id, or the service of a `gcloud run deploy`. Empty when unclear."""
    after = text[start : start + 400]
    found = (
        re.match(r'resource\s+"[^"]+"\s+"([\w-]+)"', after)
        or re.match(r"[ \t]*resource\s+(\w+)\s+'", after)
        or re.match(r'"[a-z]+_\w+"\s*:\s*\{\s*"([\w-]+)"\s*:', after)
        or re.match(r'"type"\s*:\s*"[^"]+"[^{}]{0,200}?"name"\s*:\s*"([\w-]+)"', after)
        or re.match(r"gcloud run deploy\s+([\w-]+)", after)
        # YAML or JSON: `Name:` or `"Name": {` directly before the type.
        or re.search(r'"?(\w+)"?[ \t]*:[ \t]*\{?\s*"?$', text[max(0, start - 200) : start])
    )
    return found[1] if found and found[1] not in {"Resources", "resources"} else ""


SIGNAL_KINDS = ("infrastructure", "sdk", "endpoint")


def signals_in(files: dict[str, str], patterns: dict, provider: str = "aws") -> list[dict]:
    """One signal per declaration (kind infrastructure), SDK use (kind sdk) or service
    endpoint (kind endpoint), in file order. Patterns are (declaration, sdk[, endpoint])."""
    signals = []
    for path, text in sorted(files.items()):
        for service, kinds in patterns.items():
            service_id = resolve_service(service, provider)
            if not service_id:
                continue
            matches = sorted(
                (match.start(), kind)
                for kind, pattern in zip(SIGNAL_KINDS, kinds)
                if pattern is not None
                for match in pattern.finditer(text)
            )
            for start, kind in matches:
                line = text.count("\n", 0, start) + 1
                signals.append(
                    {
                        "service": service_id,
                        "reference": path,
                        "line": line,
                        "excerpt": text.splitlines()[line - 1][:240],
                        "kind": kind,
                        "name": declared_name(text, start) if kind == "infrastructure" else "",
                        "confidence": 0.85,
                    }
                )
    return signals


def detect_aws(files: dict[str, str]) -> list[dict]:
    return signals_in(files, AWS_PATTERNS)


# Service label -> (Terraform resource types, SDK pattern). Labels resolve to catalogue
# icons. Only declarations (`resource "google_storage_bucket" "x"`) and `gcloud run deploy`
# count as infrastructure; references and IAM bindings do not.
GCP_SERVICES = {
    "Cloud Storage": (
        ["google_storage_bucket"],
        r"@google-cloud/storage|google\.cloud(?:\.|\s+import\s+)storage|cloud\.google\.com/go/storage",
    ),
    "Cloud Run": (
        ["google_cloud_run_service", "google_cloud_run_v2_service"],
        r"@google-cloud/run|google\.cloud(?:\.|\s+import\s+)run",
    ),
    "Pub/Sub": (
        ["google_pubsub_topic", "google_pubsub_subscription"],
        r"@google-cloud/pubsub|google\.cloud(?:\.|\s+import\s+)pubsub\w*|cloud\.google\.com/go/pubsub",
    ),
    "Cloud Spanner": (
        ["google_spanner_instance", "google_spanner_database"],
        r"@google-cloud/spanner|google\.cloud(?:\.|\s+import\s+)spanner",
    ),
    "BigQuery": (
        ["google_bigquery_dataset", "google_bigquery_table"],
        r"@google-cloud/bigquery|google\.cloud(?:\.|\s+import\s+)bigquery",
    ),
    "Bigtable": (
        ["google_bigtable_instance", "google_bigtable_table"],
        r"@google-cloud/bigtable|google\.cloud(?:\.|\s+import\s+)bigtable",
    ),
    "Google Kubernetes Engine": (["google_container_cluster", "google_container_node_pool"], None),
    "Cloud SQL": (["google_sql_database_instance"], None),
    "Memorystore": (["google_redis_instance"], None),
    "Compute Engine": (["google_compute_instance"], None),
    "Cloud Functions": (["google_cloudfunctions_function", "google_cloudfunctions2_function"], None),
}


def _declaration(terraform: list[str], service: str) -> re.Pattern:
    pattern = declaration_pattern(terraform, "GCP", []).pattern
    if service == "Cloud Run":
        pattern += r"|gcloud run deploy"
    return re.compile(pattern)


GCP_PATTERNS = {
    service: (_declaration(terraform, service), re.compile(sdk, re.I) if sdk else None)
    for service, (terraform, sdk) in GCP_SERVICES.items()
}


def detect_gcp(files: dict[str, str]) -> list[dict]:
    return signals_in(files, GCP_PATTERNS, "gcp")


def _host(suffix: str) -> str:
    """A hostname ending in `suffix`. A match starts only where a DNS label starts, and the
    label is at most 63 characters, so a long run of word characters costs linear time. The
    suffix must end the hostname (`x.vault.azure.net.example.org` is not Key Vault)."""
    return rf"(?<![\w-])[\w-]{{1,63}}\.{suffix}(?![\w-]|\.[\w-])"


# Service label -> (Terraform resource types, ARM and Bicep resource types, SDK pattern,
# endpoint pattern). Declarations are Terraform `resource "azurerm_x" "y"`, ARM
# `"type": "Microsoft.X/y"` and Bicep `resource y 'Microsoft.X/y@version'` at the start of
# a line (so a `//` comment does not count); child types
# (`Microsoft.Storage/storageAccounts/blobServices`), Bicep `existing` resources and
# references (`azurerm_storage_account.x.id`) do not count. SDK patterns cover the Python,
# .NET, Java, JavaScript and Go client libraries. `*.servicebus.windows.net` is shared by
# Service Bus and Event Hubs namespaces, so it is not an endpoint signal.
AZURE_SERVICES = {
    "Storage Accounts": (
        ["azurerm_storage_account"],
        ["Microsoft.Storage/storageAccounts"],
        r"azure\.storage\.(?:blob|queue|file)|@azure/storage-(?:blob|queue|file)|sdk/storage/az(?:blob|queue|file|datalake)",
        _host(r"(?:blob|queue|file|dfs|table)\.core\.windows\.net")
        + r"|DefaultEndpointsProtocol=https?;AccountName=",
    ),
    "Service Bus": (
        ["azurerm_servicebus_namespace", "azurerm_servicebus_queue", "azurerm_servicebus_topic"],
        ["Microsoft.ServiceBus/namespaces"],
        r"azure\.(?:messaging\.)?servicebus|@azure/service-bus|sdk/messaging/azservicebus",
        None,
    ),
    "Event Hubs": (
        ["azurerm_eventhub_namespace", "azurerm_eventhub"],
        ["Microsoft.EventHub/namespaces"],
        r"azure\.(?:messaging\.)?eventhubs?|@azure/event-hubs|sdk/messaging/azeventhubs",
        None,
    ),
    "Azure Cosmos DB": (
        ["azurerm_cosmosdb_account"],
        ["Microsoft.DocumentDB/databaseAccounts"],
        r"azure\.cosmos|@azure/cosmos|sdk/data/azcosmos",
        _host(r"documents\.azure\.com"),
    ),
    "Key Vault": (
        ["azurerm_key_vault"],
        ["Microsoft.KeyVault/vaults"],
        r"azure\.(?:security\.)?keyvault|@azure/keyvault-|sdk/security/keyvault/",
        _host(r"vault\.azure\.net"),
    ),
    "Function Apps": (["azurerm_linux_function_app", "azurerm_windows_function_app"], [], None, None),
    "App Services": (
        ["azurerm_linux_web_app", "azurerm_windows_web_app", "azurerm_app_service"],
        ["Microsoft.Web/sites"],
        None,
        None,
    ),
    "Kubernetes Services": (
        ["azurerm_kubernetes_cluster"],
        ["Microsoft.ContainerService/managedClusters"],
        None,
        None,
    ),
    "Container Apps": (["azurerm_container_app"], ["Microsoft.App/containerApps"], None, None),
    "SQL Database": (
        ["azurerm_mssql_database"],
        ["Microsoft.Sql/servers/databases"],
        None,
        _host(r"database\.windows\.net"),
    ),
    "Azure Cache for Redis": (
        ["azurerm_redis_cache"],
        ["Microsoft.Cache/redis"],
        None,
        _host(r"redis\.cache\.windows\.net"),
    ),
    "Azure Database for PostgreSQL": (
        ["azurerm_postgresql_flexible_server"],
        ["Microsoft.DBforPostgreSQL/flexibleServers"],
        None,
        _host(r"postgres\.database\.azure\.com"),
    ),
    "Virtual Machine": (
        ["azurerm_linux_virtual_machine", "azurerm_windows_virtual_machine"],
        ["Microsoft.Compute/virtualMachines"],
        None,
        None,
    ),
}


def _azure_declaration(terraform: list[str], resource_types: list[str]) -> re.Pattern:
    pattern = declaration_pattern(terraform, "Azure", []).pattern
    if resource_types:
        types = "|".join(re.escape(t) for t in resource_types)
        pattern += (
            rf"|\"type\"\s*:\s*\"(?i:{types})\""
            rf"|(?m:^)[ \t]*resource\s+\w+\s+'(?i:{types})@[^']*'(?!\s+existing\b)"
        )
    return re.compile(pattern)


AZURE_PATTERNS = {
    service: (
        _azure_declaration(terraform, resource_types),
        re.compile(sdk, re.I) if sdk else None,
        re.compile(endpoint, re.I) if endpoint else None,
    )
    for service, (terraform, resource_types, sdk, endpoint) in AZURE_SERVICES.items()
}


def detect_azure(files: dict[str, str]) -> list[dict]:
    return signals_in(files, AZURE_PATTERNS, "azure")


# Declared types that repository scans do not look for, but that infrastructure imports meet.
_MORE_TYPES = {
    "aws": {
        "EC2 Auto Scaling": ["aws_autoscaling_group", "AutoScaling::AutoScalingGroup"],
        "Amazon Simple Notification Service": ["aws_sns_topic", "SNS::Topic"],
        "Amazon ElastiCache": [
            "aws_elasticache_cluster", "aws_elasticache_replication_group",
            "ElastiCache::CacheCluster", "ElastiCache::ReplicationGroup",
        ],
        "Amazon EventBridge": ["aws_cloudwatch_event_bus", "aws_cloudwatch_event_rule", "Events::EventBus", "Events::Rule"],
        "Amazon Managed Streaming for Apache Kafka": ["aws_msk_cluster", "MSK::Cluster"],
        "AWS Secrets Manager": ["aws_secretsmanager_secret", "SecretsManager::Secret"],
        "AWS Key Management Service": ["aws_kms_key", "KMS::Key"],
        "Amazon Elastic Container Registry": ["aws_ecr_repository", "ECR::Repository"],
        "Amazon EFS": ["aws_efs_file_system", "EFS::FileSystem"],
        "AWS Step Functions": ["aws_sfn_state_machine", "StepFunctions::StateMachine"],
        "Amazon Cognito": ["aws_cognito_user_pool", "Cognito::UserPool"],
    },
    "gcp": {
        "Compute Engine": [
            "google_compute_instance_group_manager", "google_compute_region_instance_group_manager",
        ],
        "Secret Manager": ["google_secret_manager_secret"],
        "Cloud Tasks": ["google_cloud_tasks_queue"],
        "Cloud Scheduler": ["google_cloud_scheduler_job"],
    },
    "azure": {
        "VM Scale Sets": [
            "azurerm_linux_virtual_machine_scale_set", "azurerm_windows_virtual_machine_scale_set",
            "azurerm_orchestrated_virtual_machine_scale_set", "Microsoft.Compute/virtualMachineScaleSets",
        ],
    },
}


def _declared_types() -> dict[str, tuple[str, str]]:
    found = {}
    for service, (terraform, stacks, _) in AWS_SERVICES.items():
        found |= {t: ("aws", service) for t in (*terraform, *("AWS::" + s for s in stacks))}
    for service, (terraform, _) in GCP_SERVICES.items():
        found |= {t: ("gcp", service) for t in terraform}
    for service, (terraform, types, _, _) in AZURE_SERVICES.items():
        found |= {t.lower(): ("azure", service) for t in (*terraform, *types)}
    for provider, services in _MORE_TYPES.items():
        for service, types in services.items():
            for t in types:
                key = "AWS::" + t if provider == "aws" and "::" in t else t
                found[key.lower() if provider == "azure" else key] = (provider, service)
    return found


DECLARED_TYPES = _declared_types()


def declared_service(resource_type: str) -> tuple[str, str] | None:
    """(provider, service name) of a declared resource type; None when it is no known service.
    ARM types are case-insensitive."""
    return DECLARED_TYPES.get(resource_type) or DECLARED_TYPES.get(resource_type.lower())
