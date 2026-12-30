# Getting started

Development edition 2026.12.29 · Cite this work · 0.9.0 source archive

## Run the local checks

```bash
uv sync --locked --dev
LINE_SET_SIBLINGS="$(mktemp -d)" uv run --no-sync pytest -q
```

Inspect [../verification.md](../verification.md) for what each check proves and
[../repository-standard.md](../repository-standard.md) for the repository
contract.
