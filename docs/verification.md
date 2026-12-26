# Verification — line_set

Run from a clean checkout with uv and Python 3.14:

```bash
uv sync --locked --dev
export LINE_SET_SIBLINGS="$(mktemp -d)"
uv run --no-sync pytest tests/ --cov=src --cov-branch --cov-report=term-missing
uv run --no-sync ruff check src tests scripts
uv run --no-sync ruff format --check src tests scripts
uv run --no-sync mypy src/line_set
uv run --no-sync python scripts/check_registry.py
uv run --no-sync python scripts/gen_formalism_ledger.py
uv run --no-sync python scripts/build_api_docs.py --check
uv run --no-sync python scripts/build_figures.py
```

`LINE_SET_SIBLINGS` points at an empty directory so the sibling-free contract is
what these commands exercise. `.github/workflows/ci.yml` runs these gates on
its matrix, and `.github/workflows/render.yml` renders and validates the
manuscript with the pinned Template revision then runs
`uv run --no-sync python scripts/check_render_smoke.py`. The suite under
`tests/` covers the declaration registry, five-stage reader, binding/resolution,
invariants, formalism ledger, claim ledger, figures/layout/typography,
documentation links, API documentation freshness, and manuscript bindings.
Manuscript metadata is in `docs/manuscript/config.yaml` (ordered files list)
and references in `references.bib`.
