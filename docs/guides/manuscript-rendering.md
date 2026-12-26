# Manuscript rendering

Manuscript sources live in `docs/manuscript/`:

- `config.yaml` — paper metadata (`paper.title`, `paper.version`, `authors`, `paper.frontmatter`, ordered `files`)
- `references.bib` — bibliography
- sections listed in `files`; the `paper.frontmatter` atlas pages open the paper
  between the cover and the table of contents, before `00_abstract.md`
- `figures/` — figure assets or registry

Every listed section must exist, be non-empty, and stay inside
`docs/manuscript/`. No unresolved placeholders (`{{token}}` or `<<TOKEN>>`)
may remain in manuscript sections.

Build the figures without sibling packages:

```bash
LINE_SET_SIBLINGS="$(mktemp -d)" uv run --no-sync python scripts/build_figures.py
```

Render and validate through the external, pinned `docxology/template` engine
(`scripts/pipeline/stage_03_render.py` and `scripts/pipeline/stage_04_validate.py`).
The exact isolated recipe and qualified Template revision are in the
[development guide](../development.md#rendering-the-manuscript). Rendered PDF,
HTML, and EPUB outputs land under `output/pdf/`, `output/web/`, and
`output/epub/`, with validation receipts under `output/reports/`. Do not
hand-edit anything under `output/`.

After rendering, scan the outputs for unresolved tokens and cross-references:

```bash
uv run --no-sync python scripts/check_render_smoke.py
```

The scan fails closed when no rendered output exists and reports any surviving
`{{...}}` token or `??` cross-reference. A successful render is evidence that
rendering succeeded, not independent validation of the manuscript's claims.
