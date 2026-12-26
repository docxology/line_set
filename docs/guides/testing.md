# Testing

Tests live under `tests/` and run with:

```bash
uv sync --locked --dev
LINE_SET_SIBLINGS="$(mktemp -d)" uv run --no-sync pytest -q
```

CI in `.github/workflows/` invokes the test suite with an empty sibling
directory. Keep tests deterministic, offline, and based on real files or
crafted temporary fixtures.
