"""Default Aubergine Sphinx EPUB3 theme powered by ``doxtr-theme-aubergine`` & ``doxtr-epub-theme-core``."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from doxtr_theme_aubergine import (
    AUBERGINE,
    DARK_AUBERGINE,
    LIGHT_AUBERGINE,
    ORANGE_VIBRANT,
    WARM_GREY,
)
from doxtr_theme_core import deep_update, get_active_theme, register_renderer, sync_color_scheme

__version__ = "0.1.0"

THEME_DIR = Path(__file__).resolve().parent

register_renderer(
    "epub",
    "aubergine",
    "doxtr_epub_theme_aubergine",
    html_theme_name="doxtr_epub_aubergine",
)


def build_aubergine_cover_style(scheme: str = "auto") -> dict[str, str]:
    """Return Aubergine light/dark SVG cover defaults."""
    if str(scheme).lower() == "dark":
        return {
            "background_color": "#1A1120",
            "surface_color": AUBERGINE,
            "accent_color": "#FB923C",
            "title_color": "#F3F1F8",
            "muted_color": "#B6AFC7",
            "subtitle": "Aubergine Edition",
        }
    return {
        "background_color": DARK_AUBERGINE,
        "surface_color": LIGHT_AUBERGINE,
        "accent_color": ORANGE_VIBRANT,
        "title_color": "#FFFFFF",
        "muted_color": WARM_GREY,
        "subtitle": "Aubergine Edition",
    }


def _on_config_inited_aubergine_epub(app: Any, config: Any) -> None:
    """Apply Aubergine EPUB cover defaults without overriding user values or foreign brands."""
    active = get_active_theme(config)
    if active.name not in {"aubergine", "core"}:
        return
    is_dark = sync_color_scheme(config)
    scheme = "dark" if is_dark else str(getattr(config, "doxtr_color_scheme", "auto") or "auto").lower()
    defaults = build_aubergine_cover_style(scheme)
    existing = dict(getattr(config, "doxtr_epub_cover_style", {}) or {})
    config.doxtr_epub_cover_style = deep_update(defaults, existing)


def _on_builder_inited_aubergine_epub(app: Any) -> None:
    builder = getattr(app, "builder", None)
    if builder is None:
        return
    if str(getattr(builder, "name", "") or "").lower().startswith("epub"):
        app.add_css_file("doxtr-epub-aubergine.css", priority=200)


def setup(app: Any) -> dict[str, Any]:
    """Sphinx extension entry point for ``doxtr_epub_theme_aubergine``."""
    app.setup_extension("doxtr_epub_theme_core")

    raw_cfg = getattr(getattr(app, "config", None), "_raw_config", None) or {}
    if (
        get_active_theme(app.config).name == "core"
        and not raw_cfg.get("doxtr_theme_brand")
        and "doxtr_theme_aubergine" not in getattr(app, "extensions", {})
    ):
        app.setup_extension("doxtr_theme_aubergine")

    app.add_html_theme("doxtr_epub_aubergine", str(THEME_DIR))
    app.connect("config-inited", _on_config_inited_aubergine_epub, priority=850)
    app.connect("builder-inited", _on_builder_inited_aubergine_epub, priority=200)

    return {
        "version": __version__,
        "parallel_read_safe": True,
        "parallel_write_safe": True,
    }
