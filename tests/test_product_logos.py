"""Product logos: only allowed brands, only on containers, and with what their terms ask."""

import io
import json
from pathlib import Path
import re
import tomllib
import zipfile

import pytest

from architecture_suite import aws
from architecture_suite.emit import render_scene_drawio, render_scene_svg, render_scene_vsdx
from architecture_suite.plan import compile_plan
from architecture_suite.renderers import Resvg, rasterize_icons
from architecture_suite.report import render_architecture_report
from architecture_suite.scene import build_view_scene_elk
from architecture_suite.style import Look, box_style, element_icon


def logo_model(*technologies):
    names = [f"Part {n}" for n in range(len(technologies))]
    plan = {
        "schema_version": "architecture-plan/v1",
        "system": {"name": "Shop", "description": "Sells things", "classification": "Test", "scope": "All"},
        "evidence": [{"id": "ev", "reference": "test"}],
        "people": [{"name": "Buyer", "description": "Buys", "evidence": ["ev"]}],
        "containers": [
            {"name": n, "description": "Does work", "technology": t, "evidence": ["ev"]} for n, t in zip(names, technologies)
        ],
        "flows": [
            {"from": "Buyer", "to": n, "description": "Uses", "evidence": ["ev"]} for n in names
        ],
    }
    return compile_plan(plan)[0]


def scene_of(model, look=Look()):
    view = next(v for v in model["views"] if v["type"] == "container")
    return build_view_scene_elk(model, view, look)


def icons(scene):
    return {b.element["name"]: b.label.icon for b in scene.boxes if b.element}


@pytest.mark.parametrize(
    "technology, logo",
    [
        ("Python", "Logo-python"),
        ("Python 3.13", "Logo-python"),
        ("Python, Django 5.2", "Logo-django"),
        ("Python, FastAPI", "Logo-python"),
        ("TypeScript, Angular 19", "Logo-angular"),
        ("C# / .NET 8", "Logo-dotnet"),
        ("Ruby on Rails 8.0", "Logo-rails"),
        ("PHP 8.4", "Logo-php"),
        ("OpenSearch 2.x", "Logo-opensearch"),
        ("Supabase", "Logo-supabase"),
        ("Go, OpenSearch", None),  # the service is Go; it only uses OpenSearch
        ("OpenSearch client", None),
        ("AngularJS", None),  # another product with another logo
        ("PostgreSQL", None),  # its terms do not allow this use
        ("", None),
    ],
)
def test_a_technology_names_its_product(technology, logo):
    assert aws.product_logo(technology) == logo


def test_every_logo_is_checked_safe_and_documented():
    catalog = aws.catalog("logos")
    terms = (aws.ASSETS / "licenses/PRODUCT-LOGOS.md").read_text(encoding="utf-8")
    provenance = json.loads((aws.ASSETS / "provenance.json").read_text(encoding="utf-8"))["logos"]
    assert {f"Logo-{n}" for n in provenance["files"]} == set(catalog)
    assert {f"logos/{v['file']}" for v in catalog.values()} == {
        k for k in aws.verify_assets() if k.startswith("logos/")
    }
    for key, logo in catalog.items():
        canvas = re.search(rb'viewBox="\S+ \S+ (\S+) (\S+)"', aws.icon_bytes(key))
        assert canvas[1] == canvas[2]  # rasterizers align a wide file to the top
        assert logo["notice"]
        assert f"| {logo['label']} |" in terms


def test_logos_replace_glyphs_on_containers_only():
    model = logo_model("Python", "Go")
    assert icons(scene_of(model))["Part 0"] == "Logo-python"
    assert icons(scene_of(model))["Part 1"] == "Suite-service"
    assert icons(scene_of(model, Look(logos=False)))["Part 0"] == "Suite-service"
    part = {"type": "container", "name": "A", "technology": "Python"}
    assert element_icon({**part, "type": "component"}, logos=True) == "Suite-component"
    assert element_icon({**part, "icon": "worker"}, logos=True) == "Suite-worker"
    assert element_icon({**part, "cloud": {"service": "AWS-Lambda_32"}}, logos=True) == "AWS-Lambda_32"


def test_terms_on_size_background_and_link_are_met():
    scene = scene_of(logo_model(".NET 8", "OpenSearch", "Django"))
    boxes = {b.label.icon: b for b in scene.boxes if b.element}
    assert boxes["Logo-dotnet"].label.icon_size == 50
    assert box_style(boxes["Logo-opensearch"])[2] == "#ffffff"
    svg = render_scene_svg(scene)
    assert svg.count('<a href="https://www.djangoproject.com/"') == 1
    assert 'link="https://www.djangoproject.com/"' in render_scene_drawio(scene)
    assert Resvg().png(svg, int(scene.width), int(scene.height)).startswith(b"\x89PNG")
    page = zipfile.ZipFile(io.BytesIO(render_scene_vsdx(scene, rasterize_icons(scene, Resvg()))))
    assert b"https://www.djangoproject.com/" in page.read("visio/pages/page1.xml")


def test_the_report_credits_the_logos_it_draws():
    model = logo_model("PHP", "Go")
    text = render_architecture_report(model)
    assert "PHP logo by Colin Viebrock, CC BY-SA 4.0" in text and "Django" not in text
    assert "## Product logos" not in render_architecture_report(model, logos=False)
    assert "## Product logos" not in render_architecture_report(logo_model("Go"))


def test_the_python_package_ships_every_asset_folder():
    project = tomllib.loads((Path(__file__).parents[1] / "pyproject.toml").read_text(encoding="utf-8"))
    globs = project["tool"]["setuptools"]["package-data"]["architecture_suite"]
    package = aws.ASSETS.parent
    shipped = {f for g in globs for f in package.glob(g) if f.is_file()}
    assert {f for f in aws.ASSETS.rglob("*") if f.is_file()} <= shipped
