# Worked readings {#sec:examples}

The dated measurement below comes from the retained reading record. Figures
that use a live reading describe the build environment. In a sibling-free
build, those plates show unread lines while this section preserves the
recorded ten-line census.

## Ten-line 0.9.0 reading from public sources

The 2026-12-10 reading used the earlier seven public pins and the subsequently
released Violet 0.5.0, Copper 0.3.0, and Iron 0.2.1 sources. Each snapshot carries
the public Git revision for the package it supplies. Eight producers use
`convention-heuristic` binding. Copper and Iron use explicit
`line-set-binding/1` descriptors. Every observation has
`pinned-source-snapshot` provenance.

The canonical `2.0` record includes all 10 public revisions and relative
module origins. Its reading digest is `a257970282b771614d936bc8a2840a8f6c7939397ef45f76264c7e9f9578c8ad`.
The declaration digest is `73b407e1fe8a84c03412453cd1bab6e89f78530e55011728f628dca4d90446f9`.
Both held values support comparison against independently held records.

Point `LINE_SET_SIBLINGS` at the verified snapshot parent to reproduce the
reading. Canonical recording requires every declared vocabulary and pinned
source. An absent installation yields a partial reading.

```bash
uv run python scripts/check_set.py --require-pinned --as-of 2026-12-10
uv run python scripts/record_reading.py --as-of 2026-12-10 --check
```

| Package | Reported version | Root enum classes | Declared members | Distinct per-line names |
| --- | --- | ---: | ---: | ---: |
| red_line | 0.5.2 | 7 | 42 | 41 |
| black_line | 0.6.2 | 3 | 13 | 10 |
| golden_line | 0.7.0 | 2 | 7 | 7 |
| white_line | 0.9.2 | 7 | 28 | 24 |
| silver_line | 0.5.0 | 4 | 16 | 12 |
| violet_line | 0.5.0 | 5 | 19 | 16 |
| blue_line | 0.3.2 | 3 | 11 | 8 |
| green_line | 0.5.0 | 3 | 13 | 10 |
| copper_line | 0.3.0 | 6 | 21 | 21 |
| iron_line | 0.2.1 | 3 | 15 | 15 |
| Total | — | 43 | 185 | 164 line-and-name pairs |

Ordinary enum iteration reaches 185 canonical members.
Removing 21 within-line repetitions leaves 164
line-and-name pairs. Collapsing 12 cross-line repetitions leaves
152 globally distinct spellings. The shared names are
`COMMUNICATION`, `KEPT`, `METHOD`, `NEEDS_REWORK`, `OUTSIDE_SCOPE`, `STALE`, `STEWARDSHIP`, `VERIFICATION`. All 8 exact exemptions were observed, with zero
unexempted collisions. These results describe the published namespaces.

The November 11, 2026 ten-line reading is preserved in its original
`2.0-public` form, including its three source omissions.
[Historical 0.8.0 reading](https://github.com/docxology/line_set/blob/f6c5c9223deb7b98dac4d79cb1d8d4b5494bcaf3/docs/manuscript/reading_record.json)
The earlier [ten-line 0.7.0 reading](https://github.com/docxology/line_set/blob/main/docs/releases/evidence/reading-record-v0.7.0-ten-line-public.json)
and [eight-line 0.6.1 reading](https://github.com/docxology/line_set/blob/main/docs/releases/evidence/reading-record-v0.6.1-eight-line-public.json)
retain their original edition identities.

![Vocabulary matrix: every published name, including aliases, with observed carrier positions keyed to declared lines. Rows distinguish declared exemptions from unexempted collisions using shape and label. Unread lines remain unknown.](../../output/figures/vocabulary_matrix.png){#fig:vocabulary-matrix width=100%}

## Additional carriers and discovery

The isolated real-package regressions in `tests/test_reader.py` and `tests/test_review_regressions.py` exercise `set_colliding` when an additional carrier makes an exemption's exact set cease to match. No exemption stretches to cover a new party. A missing declared carrier is also retained as uncertainty; collision precedence remains conservative rather than shrinking the exemption.

The tests also produce `set_undeclared` for an importable candidate outside the declaration. Discovery follows the resolver's convention, not an exhaustive search. Capability, attempt, completion and candidate failures travel as structured data. A failed generator after its first yield retains that yield without claiming a completed scan. No enumerator and a completed zero-hit enumeration are different records even when their namespace status agrees.

## Lines that will not read

Real temporary packages and plain resolver callables produce `set_partial` for absence, failed import and unavailable vocabulary. `NO_VOCABULARY` preserves whatever version or registry metadata was actually read. `NOT_INSTALLED` and `IMPORT_FAILED` leave version, size and digest unset. No missing value becomes zero. Process-control exceptions propagate; in-process imports execute package code and have no sandbox or hanging-import guarantee.

The eight offline checks pass with no sibling installed because they inspect the declaration. The live self-disjointness check fails when no vocabulary is available to compare. An empty scan cannot establish separation. The release's absent-sibling test lane exercises this outcome separately from its pinned integration lane.

![Installation surface: one card per declared line in two columns. Each card pairs its line and read code with version, registry size, token count, and digest-prefix fields. Missing metadata remains visibly absent.](../../output/figures/installation_surface.png){#fig:installation-surface width=100%}

## A weakened exemption

The production matcher refuses missing meanings, blank rationale, mismatched carrier sets and duplicate declarations. The full-table mutation suite executes the named controls for every shipped exemption, including later table entries; its matrix is a finite demonstration, not proof against every possible malformed declaration. A declaration cannot establish its own conceptual distinction merely by spelling out two meanings. That remains a human review boundary.
