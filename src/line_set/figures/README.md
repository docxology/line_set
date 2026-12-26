# Line Set figures

Eleven deterministic plates, hand-written as SVG and rasterized with
`rsvg-convert`. Importing this package reads nothing: plates are assembled by
`figure_plates()` when a build asks for them, so nothing here imports a sibling
line package or touches `sys.path` at import time.

| Plate | Drawn from |
| --- | --- |
| `atlas_roster` | the declaration and wrapper — the opening roster page |
| `atlas_reader` | `READER_STAGES` and `STATUS_PRECEDENCE` — the opening reader page |
| `atlas_evidence` | the held public reading record — the opening evidence page |
| `set_compass` | the declaration — one card per line, plus the wrapper below a rule |
| `two_orders` | the declaration and `OPUS_STAGE_ORDER`, with the live divergence check |
| `vocabulary_matrix` | a live reading — faceted rows of every observed name and its carrying working positions; unread lines stay unknown |
| `set_reading_pipeline` | `READER_STAGES` and `STATUS_PRECEDENCE` |
| `installation_surface` | a live reading — what this machine could actually read |
| `exemption_gate` | `line_set.probes` — the production matcher over the full exemption table and its named mutation controls |
| `self_application` | the reading that includes the wrapper, with the verdict from `invariants.self_disjointness_from_reading()` |
| `line_set_cover` | the declaration — the title-page cover: one stroke per declared line in a dotted register, the reader beneath |

Build them with `uv run python scripts/build_figures.py`. Artifacts land in
`output/figures/`: eleven SVGs, eleven PNGs, `set_registry.json` (the canonical
declaration and its digest), and `figure_registry.json` (the manifest the
manuscript embeds read).

`rsvg-convert` must be on `PATH`, or `LINE_SET_RSVG_CONVERT` must name the
executable to use. Without one the build raises with install guidance and
writes nothing — it never skips a figure and reports success.

Every plate that lays out declared lines takes `lines` as an argument and
computes every position from it, so appending a color to `registry.py` changes
those plates with no edit here. Nothing in a plate is a score, and no plate says
a line works — only what the declaration says a line is for, and what the reader
could read.

See [AGENTS.md](AGENTS.md) for the working contract.
