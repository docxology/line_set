# Line Set documentation

Line Set declares the line set, reads whichever line packages are installed, and
checks that no two of them share a status token. It is a wrapper and a reader,
not an instrument of its own.

Start with [claim_boundaries.md](claim_boundaries.md) if you are evaluating what
this project asserts, and with [architecture.md](architecture.md) if you are
about to change it.

- [Standalone guide](standalone.md) for local checks with optional siblings absent.
- [Manuscript source](manuscript/README.md) and the [public render recipe](development.md#rendering-the-manuscript).
- [Binding contract](binding_contract.md) for discovery, provenance, and record formats.
- [Open work](TODO.md) and [changes by version](../CHANGELOG.md).

- Architectural placement of Copper and Iron and the native extension
  alternatives considered. [November 8 decision](admission/decision-20261108.md)
- The October 21 no-addition decision, dossier, hypothetical cases, proposed
  protocol and owner requirements. [Admission materials](admission/README.md)
- The optional companion profile and its hypothetical example.
  [Evidence and replay](evidence/README.md)

- [claim_boundaries.md](claim_boundaries.md) — what a reading does and, at
  length, does not establish; the meaning of each status; the evidence classes.
- [architecture.md](architecture.md) — module map, the five reader stages,
  status precedence, the resolver seam, the self-application property, and
  digest semantics.
- [invariants.md](invariants.md) — the offline structural battery, the live
  self-disjointness check, the proof-of-detection discipline, and the rule that
  an empty scan set fails.
- [extensibility.md](extensibility.md) — the exact recipe for adding a color,
  with an executed example, and the list of files it does and does not touch.
- [API and command interfaces](api/README.md) — package imports, record and figure producers, and the render entry point.
- [Documentation assets](assets/README.md) — the architecture illustration and its ownership.
- [development.md](development.md) — the local command surface, what each
  command needs, figures, and the render path.
- [render-smoke.md](render-smoke.md) — the standing render workflow, its
  pinned Template revision, uploaded artifacts, and how to record an observed
  run.
- [envelope.md](envelope.md) — the set-wide report envelope convention
  (`line.report-envelope/1.0`): the shape the instruments publish, alignment
  by convention rather than import, and why the shared string is invisible to
  the collision scan.
- [correspondence.md](correspondence.md) — external design reviews received
  and what this repository did about each.
- [publication.md](publication.md) — how to cite, the DOI discipline, and the
  reserve-first workflow.
- [releases/v0.9.1.md](releases/v0.9.1.md) — standalone paper opening atlas and render notes.
- [releases/v0.9.0.md](releases/v0.9.0.md) — current public-source reading and producer pins. See the [release index](releases/README.md) for earlier editions.
- [releases/README.md](releases/README.md) — current and historical release packets.

The declaration lives in [`../src/line_set/registry.py`](../src/line_set/registry.py),
the staged reader in [`../src/line_set/reader.py`](../src/line_set/reader.py),
the checks in [`../src/line_set/invariants.py`](../src/line_set/invariants.py),
and the single sibling-import seam in
[`../src/line_set/binding.py`](../src/line_set/binding.py). The package contract
is [`../src/line_set/AGENTS.md`](../src/line_set/AGENTS.md); repository working
rules are [`../AGENTS.md`](../AGENTS.md).

This project's ancestor is `docs/line-set.md`, a short internal note in the
author's private projects tree that first recorded the set, its colors, and its
non-overlap contract. It is unpublished and does not travel with this
repository, so it is named rather than linked. It stays as the short map; this
project is the paper. The durable references for the declared instruments are their
own repositories: [red_line](https://github.com/docxology/red_line),
[black_line](https://github.com/docxology/black_line),
[golden_line](https://github.com/docxology/golden_line),
[white_line](https://github.com/docxology/white_line),
[silver_line](https://github.com/docxology/silver_line),
[violet_line](https://github.com/docxology/violet_line),
[blue_line](https://github.com/docxology/blue_line),
[green_line](https://github.com/docxology/green_line),
[copper_line](https://github.com/docxology/copper_line), and
[iron_line](https://github.com/docxology/iron_line). The registry supplies the
current questions and nonclaims.
