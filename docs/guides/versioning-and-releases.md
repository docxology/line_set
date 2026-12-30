# Versioning and releases

`line_set` uses calendar versioning (`YYYY.MM.DD[.N]`). The version
declared in `pyproject.toml` must agree with the package `__version__`
(`src/line_set/__init__.py`, re-exported by `src/line_set/version.py`),
`CITATION.cff`, `docs/manuscript/config.yaml`,
`codemeta.json`, `.zenodo.json`, and the first numbered heading in
`CHANGELOG.md`. See
[`tests/test_publication_metadata.py`](../../tests/test_publication_metadata.py).

Reserve `date-released` for a published edition. For planned versions,
record the development date in CodeMeta and the manuscript. The declaration
version and the producer pins stay tied to the reviewed reading.

Before release, regenerate derived docs with
`uv run --no-sync python scripts/build_api_docs.py --write` (and
`scripts/gen_formalism_ledger.py` when the reading changes), run the local
checks in [verification.md](../verification.md), and render/validate with the
pinned `docxology/template` pipeline plus `scripts/check_render_smoke.py`. Add
release notes under `docs/releases/`, and tag only with maintainer
authorization. Never move or delete tags or minted DOIs.
