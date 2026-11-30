# Changelog

All notable changes to `doxtr-epub-theme-aubergine` will be documented here.

## [0.2.0] - 2026-11-30

### Added & Fixed

- Added ``epub_theme = "doxtr_epub_aubergine"`` / ``"doxtr_epub_theme_aubergine"`` auto-loading without requiring an entry in ``extensions``.
- Adopted ``activate_brand_theme()`` and ``has_explicit_brand_config()`` from ``doxtr-theme-core>=0.3.0`` to eliminate extension setup recursion errors.
- Guarded EPUB hooks with active-theme directory isolation and deferred cover styling cleanly for lazily activated themes.

## [0.1.0] - 2026-11-30

### Added

- Initial Aubergine EPUB3 theme (`doxtr_epub_aubergine`) integrated with `doxtr-theme-core`, `doxtr-theme-aubergine`, and `doxtr-epub-theme-core`.
- Light, dark, and auto color-scheme stylesheets using Aubergine black/blue/orange/violet palettes and WCAG-checked contrast.
- Branded Aubergine SVG cover defaults with dark-aubergine background, vibrant orange accent rule, and shared default icon fallback.
