# Verification — line_set

Run from a clean checkout with uv and Python 3.14:

```bash
uv sync --locked --dev
uv run --no-sync pytest tests/ --cov=src --cov-branch --cov-report=term-missing
uv run --no-sync ruff check src tests scripts
uv run --no-sync ruff format --check src tests scripts
uv run --no-sync mypy src/line_set
uv run --no-sync python scripts/check_registry.py
uv run --no-sync python scripts/build_figures.py
```

`.github/workflows/ci.yml` runs these gates on its matrix. The suite under `tests/` covers the declaration registry, five-stage reader, binding/resolution, invariants, formalism ledger, claim ledger, figures/layout/typography, documentation links, and manuscript bindings. Manuscript metadata is in `docs/manuscript/config.yaml` (ordered files list) and references in `references.bib`.
