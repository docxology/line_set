# Line Set interfaces

Use the `line_set` package to read the declared status vocabularies or check the declaration. Use the scripts to produce evidence records, figures, and the omnibus. The [package exports](../../src/line_set/__init__.py) name the public Python surface. See the [claim boundaries](../claim_boundaries.md) before interpreting a result.

The complete generated reference covering every package module, including all
`line_set.figures` modules, is the [API index](index.md). Do not hand-edit it:
`uv run --no-sync python scripts/build_api_docs.py --write` regenerates the
page from the standard-library AST, and `--check` fails when the committed file
differs. CI runs `--check`, and [`tests/test_api_docs.py`](../../tests/test_api_docs.py)
covers completeness and drift detection.

## Python package

| Interface | Contract |
| --- | --- |
| `LINE_SET`, `SHARED_TOKENS`, `WRAPPER_LINE`, `find_line()`, `line_ids()` | Read the declarations, exact shared-token entries, and wrapper record. [Registry](../../src/line_set/registry.py) |
| `admit_declaration(lines)`, `declaration_problems(lines)` | Check the structure of caller-supplied declarations. Admission raises `DeclarationError` if problems exist. [Declaration admission](../../src/line_set/admission.py) |
| `read_set(lines=LINE_SET, shared=SHARED_TOKENS, *, resolver=None, as_of=None)` | Return a `SetReading` containing observations, collisions, exempted collisions, and stage details. Each declared package yields a read outcome. Absence is `NOT_INSTALLED`; import or binding failure is `IMPORT_FAILED`; a successful binding with no tokens is `NO_VOCABULARY`. Only successfully resolved undeclared candidates appear in `undeclared_lines`. The `discovery` record retains all undeclared candidate outcomes. Supply a calendar date for dated replay. [Reader](../../src/line_set/reader.py) · [Record types](../../src/line_set/models.py) |
| `default_resolver`, `sibling_path_resolver()`, `PackageResolver` | The default uses ordinary imports. The explicit sibling resolver can add discovered source paths and reports which paths it added. A custom resolver returns a `Resolution` for a package name. The binding module owns discovery, import diagnostics, and the metadata and enum census. [Binding](../../src/line_set/binding.py) · [Binding contract](../binding_contract.md) |
| `exemption_for()`, `all_invariants()`, `registry_sound()`, `live_invariants()`, `check_self_disjointness()` | Match exact shared-token declarations and check the registry's structural or live properties. The offline battery imports no siblings. The live battery also checks self-disjointness and needs readable sibling observations to establish it. [Exemptions](../../src/line_set/reader.py) · [Checks](../../src/line_set/invariants.py) · [Probe helpers](../../src/line_set/probes.py) |
| `canonical_registry()`, `canonical_reading()`, `reading_from_canonical()`, `validate_reading()`, `registry_digest()`, `reading_digest()` | Serialize and compare declarations and readings, reconstruct a reading from a `line-set-reading/2` JSON string with `reading_from_canonical(text)`, and check the record's internal consistency. The parser checks the schema and re-derived fields. The digests identify canonical content for comparison. [Serialization](../../src/line_set/serialization.py) |

The declaration and reader use the [project's staged architecture](../architecture.md). The [report envelope](../envelope.md) describes a convention used by sibling packages. Line Set's own interfaces have their own record types.

## Package export index

| Owning module | Names importable from `line_set` |
| --- | --- |
| [`admission`](../../src/line_set/admission.py) | `DeclarationError`, `admit_declaration`, `declaration_problems` |
| [`binding`](../../src/line_set/binding.py) | `DIGEST_ATTRS`, `ImportResolver`, `LINE_PACKAGE_SUFFIX`, `PackageResolver`, `Resolution`, `SIBLING_BASE_ENV`, `VERSION_ATTRS`, `Vocabulary`, `VocabularyCensus`, `candidate_packages`, `default_resolver`, `diagnostic`, `discover_packages`, `enum_tokens`, `exported_enums`, `read_vocabulary`, `resolve_package`, `sibling_base`, `sibling_path_resolver`, `sibling_source_roots`, `valid_source_revision`, `vocabulary_census` |
| [`invariants`](../../src/line_set/invariants.py) | `SoundnessResult`, `all_invariants`, `check_contiguous_working_positions`, `check_declaration_admission`, `check_distinct_colors`, `check_distinct_line_ids`, `check_distinct_opus_stages`, `check_must_not_become_declared`, `check_orders_diverge`, `check_pinned_sources`, `check_self_disjointness`, `check_shared_tokens_disambiguated`, `live_invariants`, `registry_sound`, `self_disjointness_from_reading` |
| [`models`](../../src/line_set/models.py) | `BindingProvenance`, `CandidateOutcome`, `DerivationStage`, `Diagnostic`, `Discovery`, `LineEntry`, `LineObservation`, `OPUS_STAGE_ORDER`, `ReadCode`, `SetReading`, `SetStatus`, `SharedToken`, `TokenCollision` |
| [`probes`](../../src/line_set/probes.py) | `DERIVED_LINE_SUFFIX`, `ExemptionProbe`, `exemption_probes`, `probes_hold`, `spare_line_id` |
| [`reader`](../../src/line_set/reader.py) | `READER_STAGES`, `STATUS_PRECEDENCE`, `exemption_for`, `read_set` |
| [`registry`](../../src/line_set/registry.py) | `LINE_SET`, `SHARED_TOKENS`, `WRAPPER_LINE`, `find_line`, `line_ids` |
| [`serialization`](../../src/line_set/serialization.py) | `canonical_reading`, `canonical_registry`, `reading_digest`, `reading_from_canonical`, `registry_digest`, `validate_reading` |
| [`version`](../../src/line_set/version.py) | `SET_VERSION`, `__version__` |

## Commands and written records

These entry points are run from a Line Set checkout. The [development guide](../development.md) covers setup, the sibling-free render sequence, and pinned evidence prerequisites.

| Entry point | Inputs and outputs |
| --- | --- |
| [`scripts/build_api_docs.py`](../../scripts/build_api_docs.py) | Write or check (`--write`/`--check`) the generated [`docs/api/index.md`](index.md) from the package AST. Exit nonzero when the committed page is stale. |
| [`scripts/check_registry.py`](../../scripts/check_registry.py) | Print offline structural check results and the registry digest. Exit nonzero if a check fails. |
| [`scripts/check_set.py`](../../scripts/check_set.py) | Print a reading and live check results. Use `--imports-only` for ordinary imports, `--as-of` for an explicit date, or `--require-pinned` to require pinned sources as well. Exit nonzero for a reading other than `SET_LEGIBLE` or a failed check. |
| [`scripts/record_reading.py`](../../scripts/record_reading.py) | Record a complete legible and pinned reading via the [recorder](../../src/line_set/recording.py). The full record uses schema `2.0`. Use `--as-of` to set an ISO review date. By default the recorder uses the manuscript review date in `config.yaml`. Use `--withhold-source` for the defined `2.0-public` view, `--out` to set its destination, and `--check` to compare with an existing record without writing. See [evidence and replay](../evidence/README.md). |
| [`scripts/gen_formalism_ledger.py`](../../scripts/gen_formalism_ledger.py) | Regenerate `data/formalism_claim_ledger.json` from manuscript labels and the recorded reading. The [producer](../../src/line_set/formalism_ledger.py) documents the limits of those records. |
| [`scripts/build_figures.py`](../../scripts/build_figures.py) | Generate SVG and PNG figures, `set_registry.json`, and `figure_registry.json` under `output/figures/`. Use `--project-root` to select the receiving project. The [figure builder](../../src/line_set/figures/build.py) uses `rsvg-convert` and accepts injected resolvers for programmatic calls. |
| [`scripts/build_omnibus.py`](../../scripts/build_omnibus.py) | Plan a publication derivative from the declared corpus. `--base` selects the corpus directory, `--project-root` selects the receiving project, and `--write` assembles into `output/manuscript/`. See the [assembler](../../src/line_set/omnibus.py) and the [omnibus guide](../development.md#assembling-the-omnibus). |

For PDF, HTML, and EPUB use the [render recipe](../development.md#rendering-the-manuscript). It builds the cover and registered plates before invoking the external, pinned Template renderer and validator.
