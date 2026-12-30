"""PNG and Visio icons through resvg, the default engine (no browser)."""

import io
import json
import math

import pytest
from PIL import Image

from architecture_suite import cli, renderers
from architecture_suite.aws import ASSETS
from architecture_suite.cli import main
from architecture_suite.emit import render_scene_svg
from architecture_suite.renderers import ChromeCli, Resvg
from architecture_suite.safety import SafetyError


def _container_scene(model):
    view = next(v for v in model["views"] if v["type"] == "container")
    return renderers._scene(model, view)


@pytest.mark.parametrize("choice", ["auto", "resvg"])
def test_auto_and_resvg_rasterize_without_a_browser(choice, monkeypatch):
    monkeypatch.setenv("ARCHITECTURE_SUITE_BROWSER", choice)
    monkeypatch.setattr(renderers, "browser_page", lambda: pytest.fail("opened a browser"))
    with renderers.raster_page() as page:
        assert isinstance(page, Resvg)


def test_resvg_choice_means_auto_for_a_real_browser(monkeypatch):
    monkeypatch.setenv("ARCHITECTURE_SUITE_BROWSER", "resvg")
    assert renderers._browser_setting() == "auto"
    monkeypatch.setenv("ARCHITECTURE_SUITE_BROWSER", "chrome-cli")
    assert renderers._browser_setting() == "chrome-cli"


def test_auto_falls_back_to_a_browser_without_resvg(monkeypatch):
    def missing(self):
        raise SafetyError("PNG export needs the resvg_py package; rerun bootstrap")

    monkeypatch.setattr(Resvg, "__init__", missing)
    monkeypatch.setattr(renderers, "_playwright_api", lambda: None)
    monkeypatch.setattr(renderers, "find_system_chrome", lambda: renderers.Path("chrome"))
    monkeypatch.setenv("ARCHITECTURE_SUITE_BROWSER", "auto")
    with renderers.raster_page() as page:
        assert isinstance(page, ChromeCli)
    monkeypatch.setenv("ARCHITECTURE_SUITE_BROWSER", "resvg")
    with pytest.raises(SafetyError, match="resvg_py"):
        with renderers.raster_page():
            pass


def test_png_keeps_the_scene_size_and_draws_icons(model, monkeypatch, tmp_path):
    monkeypatch.setenv("ARCHITECTURE_SUITE_BROWSER", "auto")
    scene = _container_scene(model)
    svg = render_scene_svg(scene)
    assert "data:image/svg+xml" in svg
    # A fractional size: resvg rounds down, the PNG must still be the rounded-up size.
    width, height = scene.width + 0.4, scene.height + 0.4
    output = tmp_path / "container.png"
    renderers.render_svg_png(svg, output, width, height)
    assert renderers.validate_png(output) == (math.ceil(width), math.ceil(height))


def test_icons_are_drawn_once_as_png(model):
    scene = _container_scene(model)
    engine = Resvg()
    engine.png(render_scene_svg(scene), math.ceil(scene.width), math.ceil(scene.height))
    # One picture for each icon and size: the legend draws its icons smaller.
    drawn = {(b.label.icon, b.label.icon_size) for b in scene.boxes if b.label.icon}
    legend = {item.icon for item in scene.legend if item.icon}
    assert drawn and len(engine._icons) == len(drawn) + len(legend)


def test_visio_icons_keep_their_shape(model):
    icons = renderers.rasterize_icons(_container_scene(model), Resvg())
    assert icons
    for data in icons.values():
        with Image.open(io.BytesIO(data)) as icon:
            assert icon.format == "PNG" and min(icon.size) >= 40
            assert icon.convert("RGBA").getchannel("A").getbbox() is not None


@pytest.mark.parametrize(
    "reference",
    [
        '<image href="red.png" width="10" height="10"/>',
        '<image href="C:/Windows/win.ini" width="10" height="10"/>',
        "<image xlink:href='/etc/passwd' width='10' height='10'/>",
        '<rect width="10" height="10" style="fill:url(other.svg#paint)"/>',
    ],
)
def test_external_references_are_refused(reference):
    # resvg reads local files named by an href; the browser page's CSP blocks them.
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"'
        f' width="20" height="20">{reference}</svg>'
    )
    with pytest.raises(SafetyError, match="external resource"):
        Resvg().png(svg, 20, 20)


def test_bundled_icons_pass_the_reference_check():
    icons = sorted(ASSETS.glob("aws/*.svg")) + sorted(ASSETS.glob("gcp/*/*.svg"))
    assert len(icons) > 100
    refused = [p.name for p in icons if Resvg._EXTERNAL.search(p.read_text(encoding="utf-8"))]
    assert refused == []


def test_doctor_reports_resvg(monkeypatch, capsys):
    monkeypatch.setenv("ARCHITECTURE_SUITE_BROWSER", "auto")
    monkeypatch.setattr(cli, "find_browser", lambda: None)  # no browser launch
    main(["doctor"])
    result = json.loads(capsys.readouterr().out)
    assert result["png"] == "ok" and result["png_engine"] == "resvg"
