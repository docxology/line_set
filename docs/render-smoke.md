# Render smoke

The [render recipe](development.md#rendering-the-manuscript) was a manual step
without a standing check. [`.github/workflows/render.yml`](../.github/workflows/render.yml)
now runs that recipe on push to `main`, on pull requests, and by manual
dispatch, then scans the rendered text before uploading it.

## What the workflow does

- Checks out this repository and the
  [pinned Template revision](https://github.com/docxology/template/commit/9a258000e7d762e77f554fe416d1aa21f269d7ee),
  including its `infrastructure/steganography/kmyth` submodule.
- Installs `librsvg2-bin`, `poppler-utils`, `fonts-dejavu`, `texlive-xetex`,
  `texlive-fonts-recommended`, `texlive-latex-extra`, `texlive-plain-generic`,
  `texlive-bibtex-extra`, and `lmodern`, plus the pinned Pandoc 3.11 archive
  and matching pandoc-crossref v0.3.25a binary verified by SHA-256.
- Syncs Line Set with Python 3.14, builds the figures with no sibling packages,
  links the checkout at `projects/working/line_set` in the Template checkout,
  and runs `stage_03_render.py --skip-manuscript-hydration` followed by
  `stage_04_validate.py`.
- Runs `uv run --no-sync python scripts/check_render_smoke.py`, which scans the
  combined Markdown, web HTML files, and PDF text extracted by `pdftotext` for
  unresolved `{{...}}` tokens and `??` cross-references. The scan fails closed
  when there is no rendered text to inspect.
- Uploads `output/pdf/`, `output/web/`, `output/epub/`, and `output/reports/`
  as the run artifact. The validation report and rendered outputs in that
  artifact are the evidence of a render; this page does not replace them.

## What it does not establish

The workflow checks that the pinned Template can render this source tree and
that the rendered text contains no surviving template tokens or unresolved
cross-references. It is not a review of the manuscript's claims, not proof that
a sibling package is installed, and not a substitute for inspecting the PDF,
HTML, and EPUB. A YAML file or a passing source test is not a successful render.
The first observed successful run is recorded below. It proves the pinned
Template can render this source revision; it does not certify the claims or
replace visual review of the uploaded PDF, HTML, and EPUB.

## Running the smoke scan locally

After rendering with the recipe in `docs/development.md`, run:

```bash
uv run --no-sync python scripts/check_render_smoke.py
```

Use `--root <path>` to point at another checkout whose `output/` directory holds
rendered files. The command exits non-zero on any unresolved token or
cross-reference, on a failed PDF text extraction, or when no rendered output is
present.

## Recording an observed run

Add a row only after the workflow run has completed and its artifact has been
inspected. Leave the section empty until then rather than extrapolating from an
earlier edition.

| Workflow run | Commit | Template revision | Smoke result | Artifact |
| --- | --- | --- | --- | --- |
| [51874528367](https://github.com/docxology/line_set/actions/runs/51874528367), 2026-12-25 | `ba18b9e1360bcc2147d2cbafc3e3d96df2465317` | `9a258000e7d762e77f554fe416d1aa21f269d7ee` | `PASS` | `line-set-render-ba18b9e1360bcc2147d2cbafc3e3d96df2465317-1` |

The 2026-12-25 run completed the pinned Template stages and reported zero
unresolved `{{TOKEN}}` tokens or `??` cross-references across the rendered
Markdown, web HTML, and extracted PDF text. Its uploaded artifact holds
`output/pdf/`, `output/web/`, `output/epub/`, and `output/reports/` (8.9 MB).
Record the artifact contents that were actually inspected and any failure that
was observed. Do not relabel a historical render as the current tree.
