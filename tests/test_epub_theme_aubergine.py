"""Unit and Sphinx EPUB3 integration tests for doxtr-epub-theme-aubergine."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw
from sphinx.application import Sphinx

from doxtr_theme_core import ColorPalette, ThemeSpec, get_contrast_ratio, register_brand_theme
from doxtr_epub_theme_aubergine import __version__, build_aubergine_cover_style


def _make_sample_png(path: Path) -> None:
    img = Image.new("RGBA", (80, 60), (255, 255, 255, 255))
    draw = ImageDraw.Draw(img)
    draw.rectangle([8, 8, 72, 52], outline=(20, 20, 20, 255), width=3)
    img.save(path)


def _validate_epub_archive(epub_path: Path) -> dict[str, bytes]:
    assert epub_path.is_file()
    with zipfile.ZipFile(epub_path, "r") as zf:
        names = zf.namelist()
        assert names[0] == "mimetype"
        contents = {name: zf.read(name) for name in names}
    assert contents["mimetype"] == b"application/epub+zip"
    for name, raw in contents.items():
        if name.endswith((".xhtml", ".svg", ".opf", ".ncx", ".xml")):
            ET.fromstring(raw)
    return contents


def test_cover_style_defaults_contrast() -> None:
    assert __version__ == "0.1.0"
    for mode in ("light", "dark", "auto"):
        style = build_aubergine_cover_style(mode)
        assert get_contrast_ratio(style["title_color"], style["background_color"]) >= 4.5
        assert get_contrast_ratio(style["muted_color"], style["background_color"]) >= 4.5


def test_aubergine_brand_orchestration_and_light_dark_epub(tmp_path: Path) -> None:
    for mode in ("auto", "light", "dark"):
        src = tmp_path / f"src_{mode}"
        out = tmp_path / f"out_{mode}"
        dt = tmp_path / f"dt_{mode}"
        src.mkdir()
        _make_sample_png(src / "flow.png")
        (src / "conf.py").write_text(
            f"""
project = "Aubergine EPUB Book"
author = "Doxtr"
release = "0.1.0"
extensions = ["doxtr_theme_aubergine"]
epub_basename = "aubergine_{mode}"
doxtr_color_scheme = {mode!r}
""",
            encoding="utf-8",
        )
        (src / "index.rst").write_text(
            """
Aubergine EPUB
==============

.. note::

   Aubergine note callout.

.. warning::

   Aubergine warning callout.

.. code-block:: python

   answer = 42

.. list-table:: Metrics
   :header-rows: 1

   * - Item
     - Status
   * - EPUB3
     - Active

.. image:: flow.png
   :alt: Flow
""",
            encoding="utf-8",
        )

        app = Sphinx(str(src), str(src), str(out), str(dt), buildername="epub")
        assert app.config.epub_theme == "doxtr_epub_aubergine"
        app.build()

        archive = _validate_epub_archive(out / f"aubergine_{mode}.epub")
        assert "_static/doxtr-epub-aubergine.css" in archive
        assert "_static/doxtr-epub-core.css" in archive
        assert "_static/doxtr-epub-tokens.css" in archive
        assert "_static/doxtr-epub-cover.svg" in archive
        # Ensure HTML theme web assets are never mixed into EPUB archives
        assert "_static/doxtr-core.js" not in archive
        assert "_static/doxtr-nav.js" not in archive
        assert "_static/doxtr-search.js" not in archive

        tokens = archive["_static/doxtr-epub-tokens.css"].decode("utf-8")
        cover_svg = archive["_static/doxtr-epub-cover.svg"].decode("utf-8")
        assert "Aubergine EPUB Book" in cover_svg
        assert "light-dark(" not in tokens

        pyg_css = archive["_static/pygments.css"].decode("utf-8")
        if mode == "dark":
            assert "#111015" in tokens
            assert "#F3F1F8" in tokens
            assert "#1A1721" in pyg_css
            assert 'src="_images/flow-dark.png"' in archive["index.xhtml"].decode("utf-8")
            for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", pyg_css):
                if sel.strip() == ".highlight":
                    continue
                bg_m = re.search(r"background-color:\s*(#[0-9A-Fa-f]{6})", body)
                eff_bg = bg_m.group(1) if bg_m else "#1A1721"
                for fg in re.findall(r"(?<![-\w])color:\s*(#[0-9A-Fa-f]{6})", body):
                    assert get_contrast_ratio(fg, eff_bg) >= 4.5
        elif mode == "auto":
            assert "#5B21B6" in tokens
            assert "#111015" in tokens
            assert "doxtr-img-dark" in archive["index.xhtml"].decode("utf-8")
        else:
            assert "#5B21B6" in tokens
            assert "_images/flow-dark.png" not in archive


def test_standalone_aubergine_and_foreign_brand_preservation(tmp_path: Path) -> None:
    # 1) Standalone extension activation without explicit epub_theme auto-selects aubergine
    src1 = tmp_path / "standalone"
    out1 = tmp_path / "out_standalone"
    src1.mkdir()
    (src1 / "conf.py").write_text(
        """
project = "Standalone Aubergine"
extensions = ["doxtr_epub_theme_aubergine"]
epub_basename = "standalone"
""",
        encoding="utf-8",
    )
    (src1 / "index.rst").write_text("Hello\n=====\n\nBody.\n", encoding="utf-8")
    app1 = Sphinx(str(src1), str(src1), str(out1), str(tmp_path / "dt1"), buildername="epub")
    assert app1.config.doxtr_active_brand == "aubergine"
    assert app1.config.epub_theme == "doxtr_epub_aubergine"
    assert app1.config.doxtr_epub_cover_style["background_color"] == "#2C001E"
    app1.build()
    _validate_epub_archive(out1 / "standalone.epub")

    # 2) Foreign brand keeps its own cover style when explicitly configured
    foreign = ThemeSpec(
        name="emerald_epub_test",
        light=ColorPalette(primary="#065F46", page="#FFFFFF"),
        dark=ColorPalette(primary="#6EE7B7", page="#0B1410"),
    )
    register_brand_theme(foreign)
    src2 = tmp_path / "foreign"
    src2.mkdir()
    (src2 / "conf.py").write_text(
        """
project = "Foreign Brand"
extensions = ["doxtr_epub_theme_aubergine"]
doxtr_theme_brand = "emerald_epub_test"
doxtr_epub_cover_style = {"background_color": "#064E3B"}
""",
        encoding="utf-8",
    )
    (src2 / "index.rst").write_text("Foreign\n=======\n\nBody.\n", encoding="utf-8")
    app2 = Sphinx(str(src2), str(src2), str(tmp_path / "out_foreign"), str(tmp_path / "dt2"), buildername="epub")
    assert app2.config.doxtr_active_brand == "emerald_epub_test"
    assert app2.config.doxtr_epub_cover_style == {"background_color": "#064E3B"}
