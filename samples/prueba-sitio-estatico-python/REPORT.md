# Static site generator in Python — report

Python sample, standard library only, zero dependencies.

## Usage

```bash
uv run --python 3.14 python sitio.py construir ejemplo/contenido salida
uv run --python 3.14 python sitio.py construir contenido salida --estricto
```

Converts a subset of Markdown to HTML, applies an optional
template, detects broken internal links and rebuilds only what
changed. Hidden files are not published. An English example
content tree is in `ejemplo/contenido-en/`.

## Figures

| Stage | Lines | Tests | Result |
|---|---:|---:|---|
| First version | 434 | 7/7 | example output recorded |
| Final version | 626 | 14/14 | same example output on 3.13 and 3.14 |

Scale measured with 10,001 pages and 10,000 broken links
detected:

- Full build: 6.14 s and 58.4 MiB of memory.
- No changes: 0 pages rebuilt in 1.99 s.
- Changing the body of 1 page: 1 rebuilt in 2.31 s.
- Changing the title of 1 page: 201 rebuilt in 2.43 s.
- Deleting a 200-page section: 200 outputs removed in
  2.08 s.
- Interruption mid-write: no empty HTML; on repeating, the
  build completed.

## Limits

- Markdown is a subset: no tables or embedded HTML.
- If the incremental-build record is lost, outputs of already
  deleted pages may remain.
- A power cut may lose the last thing written, although it does
  not leave half-written pages.
- Hidden files are not published, even if some are legitimate.
