# Scripts

`scripts/` holds the command-line entry points. These files parse nothing and
decide nothing: they import the installed `line_set` package and delegate to it.

```bash
uv run python scripts/check_registry.py   # offline structural battery over the declaration
uv run python scripts/check_set.py        # live reading of the installed lines
uv run python scripts/build_figures.py    # deterministic SVG/PNG pairs into output/figures/
uv run python scripts/record_reading.py   # write docs/manuscript/reading_record.json
uv run python scripts/build_omnibus.py    # validate and report the omnibus plan
uv run python scripts/gen_formalism_ledger.py   # regenerate data/formalism_claim_ledger.json
uv run python scripts/build_api_docs.py --check # verify docs/api/index.md is current
uv run python scripts/check_render_smoke.py     # scan rendered output for tokens/?? refs
```

`check_registry.py` needs no sibling line package and exits non-zero if any
offline check fails. `check_set.py` takes a live reading, so with no sibling
importable it reports `SET_PARTIAL` and an unestablished self-disjointness and
exits non-zero — the contract was not checked, and an unchecked contract is not
a held one. `build_figures.py` needs `rsvg-convert` on `PATH`, not the siblings,
and fails closed with install guidance if the rasterizer is absent.
`record_reading.py` needs every declared line readable and refuses to write a
record of a reading it could not take; `--check` compares the record on disk
against a live reading without rewriting it. `build_api_docs.py --write`
regenerates `docs/api/index.md` from the package AST with the standard library;
`--check` fails when the committed file differs. `check_render_smoke.py` scans
rendered Markdown, HTML, and PDF text for unresolved `{{...}}` tokens and `??`
cross-references, and fails closed when no rendered output is present; it does
not render anything itself.

The default `build_omnibus.py` invocation validates the plan and reports what
it would write. From a separate render clone, use
`uv run python scripts/build_omnibus.py --write` to generate
`output/manuscript/`. The complete volume's source requirements are in the
[omnibus workflow](../docs/development.md#assembling-the-omnibus).

Every one of them refuses an argument it does not understand rather than
ignoring it, and `tests/test_scripts.py` runs each as a subprocess and requires
a non-zero exit on the failure it exists to catch.

What each command establishes, and what it does not, is in
[`../docs/development.md`](../docs/development.md) and
[`../docs/claim_boundaries.md`](../docs/claim_boundaries.md). The folder contract
is [AGENTS.md](AGENTS.md).
