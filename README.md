# doxtr-epub-theme-aubergine

Default Aubergine Sphinx EPUB3 theme powered by `doxtr-theme-core`, `doxtr-theme-aubergine`, and `doxtr-epub-theme-core`.

## Features

- Aubergine light & dark palette (deep black, cobalt blue, warm orange, aubergine violet)
- Automatic WCAG AA contrast enforcement across prose, admonitions, tables, code blocks, Pygments tokens, and SVG cover typography
- Supports `light`, `dark`, and `auto` EPUB3 color schemes with `-dark` image pairing and automatic light/dark asset adaptation
- Auto-selected whenever `doxtr_theme_aubergine` is configured in `conf.py`

## Installation

```bash
pip install doxtr-epub-theme-aubergine
```

## Usage

Recommended (orchestrates HTML, PDF, and EPUB together):

```python
extensions = ["doxtr_theme_aubergine"]
```

Or standalone EPUB configuration:

```python
extensions = ["doxtr_epub_theme_aubergine"]
epub_theme = "doxtr_epub_aubergine"
```
