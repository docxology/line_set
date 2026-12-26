# Versioning and releases

`line_set` uses Semantic Versioning (or CalVer `YYYY.MM.DD[.N]`). The version
declared in `pyproject.toml` must agree with the package `__version__`
(`src/line_set/__init__.py`, re-exported by `src/line_set/version.py`),
`CITATION.cff`, `docs/manuscript/config.yaml`,
`.zenodo.json`, and the newest released `CHANGELOG.md` heading; see
[`tests/test_publication_metadata.py`](../../tests/test_publication_metadata.py).

Before release: regenerate derived docs with
`uv run --no-sync python scripts/build_api_docs.py --write` (and
`scripts/gen_formalism_ledger.py` when the reading changes), run the local
checks in [verification.md](../verification.md), and render/validate with the
pinned `docxology/template` pipeline plus `scripts/check_render_smoke.py`. Add
release notes under `docs/releases/`, and tag only with maintainer
authorization. Never move or delete tags or minted DOIs.
