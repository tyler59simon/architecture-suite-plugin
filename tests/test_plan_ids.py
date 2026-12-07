"""Explicit plan ids pin an element's identity, so a rename is a change, not a new element."""

from copy import deepcopy

import pytest

from architecture_suite.changes import check_rules, diff_models
from architecture_suite.model import validate_model
from architecture_suite.plan import compile_plan, errors, lint_plan
from architecture_suite.review import review_plan
from architecture_suite.scenarios import validate_scenario


def plan() -> dict:
    return {
        "system": {"name": "Shop", "description": "Online shop", "classification": "internal",
                   "scope": "Shop"},
        "people": [{"name": "Shopper", "description": "Buys things", "evidence": "brief.md"}],
        "containers": [
            {"id": "orders", "name": "Order Service", "description": "Takes orders",
             "evidence": "brief.md", "components": [
                 {"id": "order-api", "name": "Order Controller", "description": "HTTP API",
                  "evidence": "brief.md"},
                 {"name": "Order Repository", "description": "Stores orders",
                  "evidence": "brief.md"}]},
            {"name": "Order Database", "description": "Stores orders", "evidence": "brief.md"},
        ],
        "flows": [
            # One end by name, one by id.
            {"from": "Shopper", "to": "order-api", "description": "Places orders",
             "evidence": "brief.md"},
            {"from": "Order Controller", "to": "Order Repository", "description": "Saves",
             "evidence": "brief.md"},
            {"from": "Order Repository", "to": "Order Database", "description": "Writes",
             "evidence": "brief.md"},
        ],
        "layout": {"views": {"component-orders": "right"}},
        "deployment": {
            "provider": "aws",
            "nodes": [{"name": "Shop account", "type": "account", "infrastructure": [
                {"id": "edge-lb", "name": "Public load balancer", "role": "load-balancer"}]}],
            "placements": [{"element": "orders", "node": "Shop account"},
                           {"element": "Order Database", "node": "Shop account"}],
            "links": [{"from": "edge-lb", "to": "orders", "description": "Forwards"}],
        },
    }


def model(source=None) -> dict:
    built = compile_plan(source or plan())[0]
    assert validate_model(built, "component") == []
    return built


def codes(source) -> set[str]:
    return {f.code for f in errors(lint_plan(source))}


def test_explicit_ids_name_elements_and_their_children():
    built = model()
    elements = {e["name"]: e for e in built["elements"]}
    assert elements["Order Service"]["id"] == "orders"
    assert elements["Order Controller"]["parent_id"] == "orders"
    # Without an id, the name's slug as before.
    assert elements["Order Repository"]["id"] == "order-repository"
    assert {v["id"] for v in built["views"]} >= {"component-orders"}
    flows = {(r["source_id"], r["destination_id"]) for v in built["views"]
             for r in built["relationships"] if r["id"] in v["relationship_ids"]}
    assert ("shopper", "order-api") in flows


def test_placements_links_and_infrastructure_take_ids():
    deployment = model()["deployment"]
    assert {i["element_id"] for i in deployment["instances"]} == {"orders", "order-database"}
    assert [n["id"] for n in deployment["infrastructure_nodes"]] == ["edge-lb"]
    assert [(r["source_id"], r["destination_id"]) for r in deployment["relationships"]
            if not r.get("linked_relationship_id")] == [("edge-lb", "default-orders-1")]


def test_a_renamed_element_with_a_pinned_id_is_one_change():
    renamed = plan()
    renamed["containers"][0]["name"] = "Ordering Service"
    before, after = model(), model(renamed)
    elements = [c for c in diff_models(before, after)["changes"] if c["section"] == "elements"]
    assert [(c["id"], c["kind"]) for c in elements] == [("orders", "changed")]
    assert elements[0]["after"]["name"] == "Ordering Service"
    # A check baseline keyed on ids survives the rename.
    rules = {"rules": [{"id": "no-db-from-orders", "effect": "deny",
                        "source": {"ids": ["orders"]}, "destination": {"ids": ["order-database"]}}]}
    first = check_rules(before, rules)
    assert first["new_errors"] == 1
    baseline = {"fingerprints": first["fingerprints"]}
    assert check_rules(after, rules, baseline)["new_errors"] == 0
    # Scenario participants are ids, so they still resolve.
    validate_scenario({"schema_version": "architecture-scenario/v1", "name": "Order",
                       "participants": ["shopper", "orders"],
                       "steps": [{"from": "shopper", "to": "orders", "description": "Order"}]}, after)


def test_review_resolves_flow_ends_given_as_ids():
    findings = review_plan(plan())["findings"]
    assert [f for f in findings if f["code"] == "isolated-element"] == []
    assert [f for f in findings if f["severity"] == "error"] == []


@pytest.mark.parametrize(
    "change, code",
    [
        (lambda p: p["containers"][1].update(id="orders"), "duplicate-id"),
        (lambda p: p["containers"][1].update(id="Order DB"), "element-id"),
        (lambda p: p["containers"][1].update(id=7), "element-id"),
        # "order-repository" would mean this element's name and another's id.
        (lambda p: p["containers"][1].update(id="order-repository", name="Order Storage"),
         "duplicate-id"),
        (lambda p: p["people"][0].update(name="orders", id="buyer"), "ambiguous-reference"),
        # Names stay unique even when ids differ.
        (lambda p: p["containers"][1].update(name="Order Service", id="db"), "duplicate-name"),
    ],
)
def test_bad_ids_are_reported(change, code):
    source = deepcopy(plan())
    change(source)
    assert code in codes(source)
