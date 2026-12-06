# Changelog

All notable changes to `doxtr-epub-theme-aubergine` will be documented here.

## [0.4.1] - 2026-12-06

### Fixed

- **Single-box inline verbatim styling (`code.literal` without `span.pre`).** Require `doxtr-epub-theme-core>=0.5.1` and add Aubergine light/dark and Apple Books fallbacks for single-boxed inline literals while keeping `span.pre`, links, headings, table headers, captions, and fenced code blocks clean.

## [0.4.0] - 2026-12-06

### Changed & Fixed

- **Apple Books dark-mode table header contrast.** Use surface-alt table header backgrounds (`#F2ECF9` light / `#241F2E` dark) paired with high-contrast text and `-webkit-text-fill-color` overrides across Sphinx, `doxtr-doto`, `doxtr-secops`, and `sphinx-needs` tables so headers stay legible under Apple Books Night/dark overrides.
- **Require `doxtr-epub-theme-core>=0.5.0`** for title-page bookshelf covers, full-screen layered SVG part dividers, and table interaction hints.

## [0.3.4] - 2026-12-06

### Updated

- Rebuilt theme preview EPUB3 and light/dark screenshots against Doxamples v1.3.0 and `doxtr-secops` v0.1.2.

## [0.3.3] - 2026-12-03

- Bundled Ubuntu and Ubuntu Mono EPUB3 font embedding.

## [0.3.2] - 2026-12-03

### Updated

- Rebuilt theme preview EPUB3 and light/dark screenshots against Doxamples v1.2.0 and `doxtr-d2` v0.5.0.

## [0.3.1] - 2026-12-02

### Fixed

- **Apple Books dark-mode CSS & dark image switching.** Add explicit dark-mode
  image switching rules and contrast styling matching `doxtr-epub-theme-core>=0.4.0`.
- **External URL suffix suppression.** Align default external link rendering
  with clickable EPUB links (no trailing bracketed URL suffix).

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
