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
from doxtr_theme_core import (
    activate_brand_theme,
    deep_update,
    get_active_theme,
    has_explicit_brand_config,
    register_renderer,
    sync_color_scheme,
)

__version__ = "0.3.4"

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


def _is_aubergine_epub_active(app: Any) -> bool:
    builder = getattr(app, "builder", None)
    if builder is None:
        return False
    if not str(getattr(builder, "name", "") or "").lower().startswith("epub"):
        return False
    theme = getattr(builder, "theme", None)
    if theme is not None and hasattr(theme, "get_theme_dirs"):
        dirs = {Path(str(d)).resolve() for d in theme.get_theme_dirs()}
        return THEME_DIR.resolve() in dirs
    return True


def _on_config_inited_aubergine_epub(app: Any, config: Any) -> None:
    """Apply Aubergine EPUB cover defaults without overriding user values or foreign brands."""
    try:
        app._doxtr_aubergine_epub_cover_applied = True
    except AttributeError:
        pass
    active = get_active_theme(config)
    if active.name != "aubergine" and not (
        active.name == "core" and not has_explicit_brand_config(config)
    ):
        return
    is_dark = sync_color_scheme(config)
    scheme = "dark" if is_dark else str(getattr(config, "doxtr_color_scheme", "auto") or "auto").lower()
    defaults = build_aubergine_cover_style(scheme)
    existing = dict(getattr(config, "doxtr_epub_cover_style", {}) or {})
    config.doxtr_epub_cover_style = deep_update(defaults, existing)


def _on_builder_inited_aubergine_epub(app: Any) -> None:
    if not _is_aubergine_epub_active(app):
        return
    if not getattr(app, "_doxtr_aubergine_epub_cover_applied", False):
        _on_config_inited_aubergine_epub(app, app.config)
    app.add_css_file("doxtr-epub-aubergine.css", priority=200)


def setup(app: Any) -> dict[str, Any]:
    """Sphinx extension entry point for ``doxtr_epub_theme_aubergine``."""
    app.setup_extension("doxtr_epub_theme_core")

    if (
        get_active_theme(app.config).name == "core"
        and not has_explicit_brand_config(app.config)
        and "doxtr_theme_aubergine" not in getattr(app, "extensions", {})
    ):
        activate_brand_theme(app, "aubergine")

    app.add_html_theme("doxtr_epub_aubergine", str(THEME_DIR))
    app.add_html_theme("doxtr_epub_theme_aubergine", str(THEME_DIR))
    app.connect("config-inited", _on_config_inited_aubergine_epub, priority=850)
    app.connect("builder-inited", _on_builder_inited_aubergine_epub, priority=100)

    return {
        "version": __version__,
        "parallel_read_safe": True,
        "parallel_write_safe": True,
    }
