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
    assert __version__ == "0.4.1"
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
        assert "_static/doxtr-epub-cover.png" in archive
        from io import BytesIO

        with Image.open(BytesIO(archive["_static/doxtr-epub-cover.png"])) as cov_im:
            assert cov_im.width >= 600 and cov_im.height >= 900
        ttf_entries = [n for n in archive if n.startswith("_static/fonts/") and n.endswith(".ttf")]
        assert len(ttf_entries) == 12
        opf_text = archive["content.opf"].decode("utf-8")
        assert "Ubuntu-Regular.ttf" in opf_text
        assert "UbuntuMono-Regular.ttf" in opf_text
        assert 'properties="cover-image"' in opf_text
        # Ensure HTML theme web assets are never mixed into EPUB archives
        assert "_static/doxtr-core.js" not in archive
        assert "_static/doxtr-nav.js" not in archive
        assert "_static/doxtr-search.js" not in archive

        tokens = archive["_static/doxtr-epub-tokens.css"].decode("utf-8")
        assert "@font-face" in tokens
        assert "Ubuntu-Regular.ttf" in tokens
        assert "UbuntuMono-Regular.ttf" in tokens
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


def test_autoload_via_epub_theme_and_mix_and_match(tmp_path: Path) -> None:
    # 1) Zero-extension auto-loading via epub_theme
    for idx, theme_name in enumerate(("doxtr_epub_aubergine", "doxtr_epub_theme_aubergine")):
        src = tmp_path / f"auto_aub_{idx}"
        out = tmp_path / f"out_auto_aub_{idx}"
        src.mkdir()
        (src / "conf.py").write_text(
            f"""
project = "Auto Aubergine EPUB"
extensions = []
epub_theme = "{theme_name}"
epub_basename = "auto_aub"
doxtr_color_scheme = "dark"
""",
            encoding="utf-8",
        )
        (src / "index.rst").write_text("Auto Aub EPUB\n=============\n\nBody.\n", encoding="utf-8")
        app = Sphinx(str(src), str(src), str(out), str(tmp_path / f"dt_aub_{idx}"), buildername="epub")
        assert "doxtr_epub_theme_aubergine" in app.extensions
        assert "doxtr_html_theme_aubergine" not in app.extensions
        assert "doxtr_pdf_theme_aubergine" not in app.extensions
        assert app.config.doxtr_active_brand == "aubergine"
        assert app.config.doxtr_epub_cover_style["background_color"] == "#1A1120"
        app.build()
        archive = _validate_epub_archive(out / "auto_aub.epub")
        tokens = archive["_static/doxtr-epub-tokens.css"].decode("utf-8").lower()
        assert "#c4b5fd" in tokens
        assert "_static/doxtr-epub-aubergine.css" in archive

    # 2) Shared Aubergine colors with Core EPUB layout (mix-and-match)
    src_m = tmp_path / "shared_core_epub"
    out_m = tmp_path / "out_shared_core_epub"
    src_m.mkdir()
    (src_m / "conf.py").write_text(
        """
project = "Shared Aubergine Core EPUB"
extensions = ["doxtr_theme_aubergine"]
epub_theme = "doxtr_epub_core"
epub_basename = "shared_core"
""",
        encoding="utf-8",
    )
    (src_m / "index.rst").write_text("Shared\n======\n\nBody.\n", encoding="utf-8")
    app_m = Sphinx(str(src_m), str(src_m), str(out_m), str(tmp_path / "dt_shared_m"), buildername="epub")
    assert "doxtr_epub_theme_core" in app_m.extensions
    assert "doxtr_epub_theme_aubergine" not in app_m.extensions
    app_m.build()
    archive_m = _validate_epub_archive(out_m / "shared_core.epub")
    tokens_m = archive_m["_static/doxtr-epub-tokens.css"].decode("utf-8").lower()
    assert "#5b21b6" in tokens_m
    assert "_static/doxtr-epub-aubergine.css" not in archive_m


def test_aubergine_epub_with_preloaded_pdf_core(tmp_path: Path) -> None:
    import importlib.util
    from io import StringIO

    src = tmp_path / "preloaded_pdf_epub"
    out = tmp_path / "out_preloaded_pdf_epub"
    src.mkdir()
    has_pdf_core = importlib.util.find_spec("doxtr_pdf_theme_core") is not None
    preloaded_exts = ["doxtr_pdf_theme_core"] if has_pdf_core else ["doxtr_theme_core"]
    (src / "conf.py").write_text(
        f"""
project = "Preloaded PDF Core EPUB"
extensions = {preloaded_exts!r}
epub_theme = "doxtr_epub_aubergine"
epub_basename = "preloaded_pdf"

def _stale_core_dark(app, config):
    config.doxtr_dark_semantic_palette = {{"primary": "#AABBDE", "page": "#242424"}}

def setup(app):
    app.connect("config-inited", _stale_core_dark, priority=900)
""",
        encoding="utf-8",
    )
    (src / "index.rst").write_text("Preloaded EPUB\n==============\n\nBody.\n", encoding="utf-8")
    warn = StringIO()
    app = Sphinx(
        str(src),
        str(src),
        str(out),
        str(tmp_path / "dt_preloaded_epub"),
        buildername="epub",
        status=None,
        warning=warn,
    )
    assert "maximum recursion depth exceeded" not in warn.getvalue().lower()
    assert "Could not load renderer" not in warn.getvalue()
    assert app.config.doxtr_active_brand == "aubergine"
    assert "doxtr_pdf_theme_aubergine" not in app.extensions
    assert app.config.doxtr_epub_cover_style["background_color"] == "#2C001E"
    app.build()
    archive = _validate_epub_archive(out / "preloaded_pdf.epub")
    tokens = archive["_static/doxtr-epub-tokens.css"].decode("utf-8").lower()
    assert "#5b21b6" in tokens
    assert "#111015" in tokens
    assert "_static/doxtr-epub-aubergine.css" in archive


def test_epub_aubergine_preserves_foreign_brand_dark_tokens_and_cover(tmp_path: Path) -> None:
    src = tmp_path / "foreign_epub"
    out = tmp_path / "out_foreign_epub"
    src.mkdir()
    (src / "conf.py").write_text(
        """
from doxtr_theme_core import BrandConfig, ColorPalette, ThemeSpec

project = "Foreign Brand EPUB"
extensions = ["doxtr_epub_theme_aubergine"]
epub_theme = "doxtr_epub_aubergine"
epub_basename = "foreign_brand"
doxtr_color_scheme = "dark"
doxtr_theme_spec = ThemeSpec(
    name="sepia_brand",
    light=ColorPalette(
        primary="#268BD2",
        secondary="#2AA198",
        accent="#CB4B16",
        page="#FDF6E3",
        text="#586E75",
        surface="#EEE8D5",
        border="#93A1A1",
    ),
    dark=ColorPalette(
        primary="#268BD2",
        secondary="#2AA198",
        accent="#CB4B16",
        page="#002B36",
        text="#839496",
        text_muted="#93A1A1",
        surface="#073642",
        surface_alt="#002B36",
        border="#586E75",
        extra={"link": "#268BD2"},
    ),
    branding=BrandConfig(name="sepia_brand", display_name="Sepia", tagline="Sepia Edition"),
)
""",
        encoding="utf-8",
    )
    (src / "index.rst").write_text("Foreign\n=======\n\nBody `link <https://example.com>`_.\n", encoding="utf-8")

    app = Sphinx(str(src), str(src), str(out), str(tmp_path / "dt_foreign"), buildername="epub")
    app.build()

    archive = _validate_epub_archive(out / "foreign_brand.epub")
    aub_css = archive["_static/doxtr-epub-aubergine.css"].decode("utf-8")
    assert "background-color: var(--dd-bg, #111015);" in aub_css
    assert "color: var(--dd-text, #F3F1F8);" in aub_css
    assert "color: var(--dd-link, var(--dd-secondary, #60A5FA));" in aub_css

    tokens = archive["_static/doxtr-epub-tokens.css"].decode("utf-8")
    assert "--dd-bg: #002B36;" in tokens
    assert "--dd-surface: #073642;" in tokens
    assert "#111015" not in tokens

    assert "_static/doxtr-epub-cover.png" in archive
    from io import BytesIO

    with Image.open(BytesIO(archive["_static/doxtr-epub-cover.png"])) as cov_im:
        assert cov_im.width >= 600 and cov_im.height >= 900
        px = cov_im.getpixel((5, cov_im.height // 2))
        # Dark sepia accent/bg should dominate rather than Aubergine purple
        assert px != (91, 33, 182)


def test_aubergine_epub_sphinx_needs_tables_light_and_dark(tmp_path: Path) -> None:
    from doxtr_epub_theme_core.tokens import resolve_epub_palettes

    for scheme in ("light", "dark", "auto"):
        src = tmp_path / f"aub_needs_{scheme}"
        out = tmp_path / f"out_aub_needs_{scheme}"
        src.mkdir()
        (src / "conf.py").write_text(
            f"""
project = "Aubergine Needs EPUB"
author = "Doxtr"
extensions = ["doxtr_theme_aubergine", "sphinx_needs"]
epub_basename = "aub_needs_{scheme}"
doxtr_color_scheme = {scheme!r}
""",
            encoding="utf-8",
        )
        (src / "index.rst").write_text(
            """
Aubergine EPUB Needs
====================

.. req:: Aub Req
   :id: AUBE_001
   :status: implemented

   Cross-reference :need:`AUBE_002`.

.. spec:: Aub Spec
   :id: AUBE_002
   :status: open
   :links: AUBE_001

   Second need item.

.. needtable:: Aub Needs Table
   :columns: id, title, status
   :style: datatables
   :style_row: needs_[[copy('status')]]
""",
            encoding="utf-8",
        )
        app = Sphinx(str(src), str(src), str(out), str(tmp_path / f"dt_aub_{scheme}"), buildername="epub")
        app.build()

        archive = _validate_epub_archive(out / f"aub_needs_{scheme}.epub")
        assert "_static/doxtr-epub-needs.css" in archive
        aub_css = archive["_static/doxtr-epub-aubergine.css"].decode("utf-8")
        assert "table.docutils thead th p" in aub_css
        assert "var(--dd-surface-alt" in aub_css
        assert "-webkit-text-fill-color:" in aub_css
        assert "var(--dd-on-primary" not in aub_css
        assert not re.search(r"(?<![-\w])color:\s*#111015", aub_css)

        needs_css = archive["_static/doxtr-epub-needs.css"].decode("utf-8")
        for forbidden in ("light-dark(", "color-mix(", ":has("):
            assert forbidden not in needs_css
        if scheme == "dark":
            assert "#111015" in needs_css.lower()
            assert "#c4b5fd" in needs_css.lower()
        else:
            assert "#5b21b6" in needs_css.lower()

        idx_xhtml = archive["index.xhtml"].decode("utf-8")
        assert idx_xhtml.index("modern.css") < idx_xhtml.index("doxtr-epub-needs.css")

        _, lp, dp, wcag, _, _ = resolve_epub_palettes(app.config)
        for pal in (lp, dp):
            assert get_contrast_ratio(pal["on_primary"], pal["primary"]) >= wcag
            for tone in ("success", "danger", "warning", "info"):
                tint = pal[f"tint_{tone}"]
                assert get_contrast_ratio(pal["text"], tint) >= wcag
                assert get_contrast_ratio(pal["link"], tint) >= wcag


def test_aubergine_epub_links_and_apple_books_dark_hooks(tmp_path: Path) -> None:
    for scheme in ("auto", "light", "dark"):
        src = tmp_path / f"aub_links_{scheme}"
        out = tmp_path / f"out_aub_links_{scheme}"
        src.mkdir()
        (src / "conf.py").write_text(
            f"""
project = "Aubergine Links EPUB"
author = "Doxtr"
extensions = ["doxtr_theme_aubergine"]
epub_basename = "aub_links_{scheme}"
doxtr_color_scheme = {scheme!r}
""",
            encoding="utf-8",
        )
        (src / "index.rst").write_text(
            """
Links Test
==========

See `sphinxcontrib.plantuml <https://plantuml.com/>`_ for diagrams.
""",
            encoding="utf-8",
        )
        app = Sphinx(str(src), str(src), str(out), str(tmp_path / f"dt_links_{scheme}"), buildername="epub")
        assert app.config.epub_show_urls == "no"
        app.build()

        archive = _validate_epub_archive(out / f"aub_links_{scheme}.epub")
        idx_xhtml = archive["index.xhtml"].decode("utf-8")
        assert 'href="https://plantuml.com/"' in idx_xhtml
        assert ">sphinxcontrib.plantuml<" in idx_xhtml
        assert 'class="link-target"' not in idx_xhtml
        assert "[https://plantuml.com/]" not in idx_xhtml
        assert re.search(r"<html\b[^>]*ibooks-dark-theme-use-custom-text-color", idx_xhtml)

        if scheme == "auto":
            tokens = archive["_static/doxtr-epub-tokens.css"].decode("utf-8")
            aub_css = archive["_static/doxtr-epub-aubergine.css"].decode("utf-8")
            assert ':root[__ibooks_internal_theme*="Night"]' in tokens
            assert ':root[__ibooks_internal_theme*="Night"]' in aub_css


def test_zero_extension_aubergine_epub_embeds_bundled_ubuntu_fonts(tmp_path: Path) -> None:
    src = tmp_path / "zero_ext_aub_fonts"
    out = tmp_path / "out_zero_ext_aub_fonts"
    src.mkdir()
    (src / "conf.py").write_text(
        """
project = "Zero Ext Aubergine EPUB Fonts"
extensions = []
epub_theme = "doxtr_epub_aubergine"
epub_basename = "zero_ext_fonts"
""",
        encoding="utf-8",
    )
    (src / "index.rst").write_text("Fonts\n=====\n\nBody text and ``code()``.\n", encoding="utf-8")
    app = Sphinx(str(src), str(src), str(out), str(tmp_path / "dt_zero_fonts"), buildername="epub")
    assert app.config.doxtr_epub_embed_fonts is True
    app.build()

    archive = _validate_epub_archive(out / "zero_ext_fonts.epub")
    ttf_entries = [n for n in archive if n.startswith("_static/fonts/") and n.endswith(".ttf")]
    assert len(ttf_entries) == 12
    tokens = archive["_static/doxtr-epub-tokens.css"].decode("utf-8")
    assert "@font-face" in tokens
    assert "Ubuntu-Light.ttf" in tokens
    assert "UbuntuMono-Regular.ttf" in tokens
    core_arch_css = archive["_static/doxtr-epub-core.css"].decode("utf-8")
    aub_arch_css = archive["_static/doxtr-epub-aubergine.css"].decode("utf-8")
    assert "code.literal, span.pre" not in core_arch_css
    assert "code.literal, span.pre" not in aub_arch_css


def test_aubergine_table_header_apple_books_contrast_resilience() -> None:
    css = (
        Path(__file__).resolve().parent.parent
        / "doxtr_epub_theme_aubergine"
        / "static"
        / "doxtr-epub-aubergine.css"
    ).read_text(encoding="utf-8")
    assert not re.search(r"(?<![-\w])color:\s*#111015", css)
    assert "-webkit-text-fill-color: #5B21B6;" in css
    assert "-webkit-text-fill-color: #F3F1F8;" in css
    # Light header text (#5B21B6) stays >= 4.5:1 on both tinted surface-alt and stripped #FFFFFF
    assert get_contrast_ratio("#5B21B6", "#F2ECF9") >= 4.5
    assert get_contrast_ratio("#5B21B6", "#FFFFFF") >= 4.5
    # Dark header text (#F3F1F8) stays >= 4.5:1 on both dark surface-alt and forced #000000
    assert get_contrast_ratio("#F3F1F8", "#241F2E") >= 4.5
    assert get_contrast_ratio("#F3F1F8", "#000000") >= 4.5

    # Built Aubergine EPUB keeps inline verbatim literals single-boxed (span.pre unboxed)
    core_css = (
        Path(__file__).resolve().parent.parent.parent
        / "doxtr-epub-theme-core-dev"
        / "doxtr_epub_theme_core"
        / "static"
        / "doxtr-epub-core.css"
    )
    if core_css.is_file():
        assert "code.literal, span.pre" not in core_css.read_text(encoding="utf-8")
    assert "code.literal, span.pre" not in css
    assert re.search(
        r"span\.pre,\s*code\s+span\.pre,\s*code\.literal\s+span\.pre\s*\{[^}]*border:\s*none[^}]*padding:\s*0",
        css,
        re.S,
    )
    assert re.search(r"code\.literal,\s*:not\(pre\)\s*>\s*code\s*\{", css)
    assert get_contrast_ratio("#111318", "#F2ECF9") >= 4.5
    assert get_contrast_ratio("#F3F1F8", "#241F2E") >= 4.5
