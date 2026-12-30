"""Azure repository signals (AZ-SIGNALS): declarations, SDK use and service endpoints."""

import time

import pytest

from architecture_suite.analyzer import analyze_repository
from architecture_suite.aws import normalize_cloud_profile, resolve_azure_service
from architecture_suite.cli import build_parser
from architecture_suite.cloud_signals import AZURE_SERVICES, detect_azure
from architecture_suite.safety import scan_repository


def found(files, kind=None):
    return [
        (s["reference"], s["line"], s["service"], s["kind"])
        for s in detect_azure(files)
        if kind in (None, s["kind"])
    ]


def test_every_azure_label_resolves_to_a_bundled_icon():
    for label in AZURE_SERVICES:
        assert resolve_azure_service(label), label


def test_terraform_arm_and_bicep_declarations():
    files = {
        "main.tf": 'resource "azurerm_storage_account" "logs" {}\n'
        "output \"id\" { value = azurerm_storage_account.logs.id }\n"
        'resource "azurerm_storage_container" "c" {}\n',
        "main.tf.json": '{"resource": {"azurerm_key_vault": {"kv": {}}}}\n',
        "azuredeploy.json": '{"resources": [\n'
        '  {"type": "Microsoft.DocumentDB/databaseAccounts", "name": "db"},\n'
        '  {"type": "Microsoft.Storage/storageAccounts/blobServices", "name": "x"},\n'
        '  {"type": "microsoft.web/sites", "name": "web"}\n'
        "]}\n",
        "main.bicep": "resource bus 'Microsoft.ServiceBus/namespaces@2022-10-01-preview' = {\n"
        "}\n"
        "resource old 'Microsoft.KeyVault/vaults@2023-07-01' existing = {\n"
        "}\n"
        "resource q 'Microsoft.ServiceBus/namespaces/queues@2022-10-01-preview' = {\n"
        "}\n",
    }
    assert found(files) == [
        ("azuredeploy.json", 2, "Azure-Cosmos-DB", "infrastructure"),
        ("azuredeploy.json", 4, "Azure-App-Services", "infrastructure"),
        ("main.bicep", 1, "Azure-Service-Bus", "infrastructure"),
        ("main.tf", 1, "Azure-Storage-Accounts", "infrastructure"),
        ("main.tf.json", 1, "Azure-Key-Vaults", "infrastructure"),
    ]


@pytest.mark.parametrize(
    "path, text, service",
    [
        ("app.py", "from azure.servicebus import ServiceBusClient", "Azure-Service-Bus"),
        ("Program.cs", "using Azure.Messaging.EventHubs;", "Azure-Event-Hubs"),
        ("Main.java", "import com.azure.cosmos.CosmosClient;", "Azure-Cosmos-DB"),
        ("Repo.cs", "using Microsoft.Azure.Cosmos;", "Azure-Cosmos-DB"),
        ("index.ts", 'import { BlobServiceClient } from "@azure/storage-blob";', "Azure-Storage-Accounts"),
        ("main.go", '"github.com/Azure/azure-sdk-for-go/sdk/security/keyvault/azsecrets"', "Azure-Key-Vaults"),
        ("worker.py", "from azure.eventhub import EventHubProducerClient", "Azure-Event-Hubs"),
    ],
)
def test_sdk_imports(path, text, service):
    assert found({path: text + "\n"}) == [(path, 1, service, "sdk")]


def test_endpoints_are_their_own_kind():
    files = {
        "settings.py": "VAULT = 'https://payments-kv.vault.azure.net/'\n"
        "DB = 'orders.database.windows.net'\n"
        "BUS = 'sb://payments.servicebus.windows.net/'\n"
        "DOCS = 'see *.documents.azure.com'\n"
    }
    assert found(files) == [
        ("settings.py", 1, "Azure-Key-Vaults", "endpoint"),
        ("settings.py", 2, "Azure-SQL-Database", "endpoint"),
    ]


def test_endpoint_suffix_must_end_the_hostname():
    files = {"a.py": "URL = 'https://example.vault.azure.net.example.org/'\n"}
    assert found(files) == []


def test_long_values_scan_in_linear_time():
    # Each endpoint pattern used to retry from every character of a long run (quadratic:
    # 40,000 characters took over 30 s), outside the scan's --timeout.
    start = time.perf_counter()
    assert found({"bundle.json": "x" * 1_000_000 + "\n" + "a." * 200_000}) == []
    assert time.perf_counter() - start < 5


def test_commented_out_bicep_resource_is_not_a_declaration():
    files = {
        "main.bicep": "// resource old 'Microsoft.KeyVault/vaults@2023-07-01' = {\n"
        "@description('payments')\n"
        "  resource kv 'Microsoft.KeyVault/vaults@2023-07-01' = {\n"
    }
    assert found(files) == [("main.bicep", 3, "Azure-Key-Vaults", "infrastructure")]


def test_same_line_declarations_get_distinct_names(tmp_path):
    (tmp_path / "azuredeploy.json").write_text(
        '{"resources":[{"type":"Microsoft.Storage/storageAccounts","name":"a"},'
        '{"type":"Microsoft.Storage/storageAccounts","name":"b"}]}\n'
    )
    model, _ = analyze_repository(tmp_path, cloud_profile="azure", profile="container")
    names = sorted(e["name"] for e in model["elements"] if e.get("cloud"))
    assert names == [
        "a", "b",
    ]


def test_equal_names_add_the_service_then_the_place(tmp_path):
    kinds = ("google_pubsub_topic", "google_bigquery_dataset", "google_bigquery_table")
    (tmp_path / "main.tf").write_text("".join(f'resource "{k}" "events" {{}}\n' for k in kinds))
    model, _ = analyze_repository(tmp_path, cloud_profile="gcp", profile="container")
    names = {e["name"]: e["evidence_ids"] for e in model["elements"] if e.get("cloud")}
    assert set(names) == {"events", "events (BigQuery)", "BigQuery main.tf:3"}
    assert all(names.values())


@pytest.mark.parametrize("text, name", [
    ('resource "aws_sqs_queue" "jobs" {}', "jobs"),
    ('{"resource": {"aws_sqs_queue": {"jobs": {}}}}', "jobs"),
    ("Resources:\n  Jobs:\n    Type: AWS::SQS::Queue\n", "Jobs"),
    ('{"Resources": {"Jobs": {"Type": "AWS::SQS::Queue"}}}', "Jobs"),
    ('{"Resources": {"Jobs": {"DependsOn": "Role", "Type": "AWS::SQS::Queue"}}}', ""),
])
def test_a_signal_carries_the_declared_name(text, name):
    from architecture_suite.cloud_signals import detect_aws

    (signal,) = detect_aws({"stack": text})
    assert signal["name"] == name


def test_redacted_connection_string_keeps_its_endpoint(tmp_path):
    key = "QUJD" + "REVG" * 21 + "Rw=="
    (tmp_path / "settings.py").write_text(
        "CONN = 'DefaultEndpointsProtocol=https;AccountName=paylogs;"
        f"AccountKey={key};EndpointSuffix=core.windows.net'\n"
        "BLOB = 'https://paylogs.blob.core.windows.net/archive'\n"
    )
    texts = scan_repository(tmp_path).texts
    assert key not in texts["settings.py"]
    assert found(texts, "endpoint") == [
        ("settings.py", 1, "Azure-Storage-Accounts", "endpoint"),
        ("settings.py", 2, "Azure-Storage-Accounts", "endpoint"),
    ]


def test_cloud_profile_azure_drafts_azure_resources(tmp_path):
    (tmp_path / "infra").mkdir()
    (tmp_path / "infra/main.bicep").write_text(
        "resource kv 'Microsoft.KeyVault/vaults@2023-07-01' = {\n}\n"
    )
    (tmp_path / "app").mkdir()
    (tmp_path / "app/pyproject.toml").write_text('[project]\nname="app"\n')
    (tmp_path / "app/main.py").write_text(
        "from azure.servicebus import ServiceBusClient\nHOST = 'orders.documents.azure.com'\n"
    )
    model, _ = analyze_repository(tmp_path, cloud_profile="azure", profile="container")
    clouds = [e["cloud"] for e in model["elements"] if e.get("cloud")]
    assert [(c["provider"], c["service"]) for c in clouds] == [("azure", "Azure-Key-Vaults")]
    assert any(
        e["name"] == "kv"
        for e in model["elements"]
    )
    gaps = model["gaps"]
    assert any("SDK usage of Azure-Service-Bus" in g for g in gaps)
    assert any("Azure-Cosmos-DB endpoint reference" in g for g in gaps)
    assert any(g.startswith("Azure subscription, region, VNet") for g in gaps)
    assert "deployment" not in model


def test_cli_accepts_the_azure_profile():
    args = build_parser().parse_args(
        ["analyze", "--repo", "x", "--output", "y", "--cloud-profile", "azure"]
    )
    assert normalize_cloud_profile(args.cloud_profile) == "azure"
    with pytest.raises(ValueError, match="none, aws, gcp, azure"):
        normalize_cloud_profile("oracle")
