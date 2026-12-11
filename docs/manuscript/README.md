# Manuscript source

The numbered Markdown files are the source sections for *The Line Set: Holding
Instruments Apart*. Start with [`config.yaml`](config.yaml) for publication
metadata, then [`02_method.md`](02_method.md) for the declaration and the staged
reader, [`02a_formalism.md`](02a_formalism.md) for the same machinery stated as
definitions and propositions, and [`05_limits.md`](05_limits.md) for what a
reading does not establish.

The standalone paper opens with a cover and three atlas plates before the
contents. The plates use the declaration, reader contract, and held public
reading. Render with the [development recipe](../development.md#rendering-the-manuscript).
The compiled omnibus uses its own opening and the wrapper's body sections.

Body section order:

| File | Contents |
| --- | --- |
| [`00_abstract.md`](00_abstract.md) | The claim and its boundary; the measured collision result |
| [`01_introduction.md`](01_introduction.md) | Why a set of small instruments needs a checkable separation |
| [`01b_the_set.md`](01b_the_set.md) | The declared instruments, shared tokens, architectural admission, and symbolic naming caveats |
| [`02_method.md`](02_method.md) | Declaration, five reader stages, fail-closed exemption matcher, eight checks, digests |
| [`02a_formalism.md`](02a_formalism.md) | The records, the matcher, the reading, the precedence rule, and the self-application, stated as definitions and propositions |
| [`02b_scholarship.md`](02b_scholarship.md) | Modularity, boundary objects, and the hazard of the index |
| [`03_extensibility.md`](03_extensibility.md) | Historical executed extension example and current admission boundary |
| [`04_examples.md`](04_examples.md) | Dated ten-line 0.9.0 reading from public source pins, with links to earlier records |
| [`05_limits.md`](05_limits.md) | What the reader cannot see |
| [`06_conclusion.md`](06_conclusion.md) | What the project earns |
| [`99_references.md`](99_references.md) | Bibliography anchor |

Measured sibling versions, registry sizes, digests and vocabulary counts come
from the explicitly dated reading record, not constants of the set.
`tests/test_manuscript_bindings.py` checks semantic reference resolution and
record integrity rather than matching authored sentences. Review measured
passages against the record whenever it changes.

The cover and opening plates use generated SVGs. The body figures use generated
PNGs. Rebuild both formats with `uv run python scripts/build_figures.py`.
Plates based on the live reading
show the siblings available during the build. The dated prose uses the separately
retained [reading record](reading_record.json). Follow the [public render
recipe](../development.md#rendering-the-manuscript) to build and validate the
PDF, HTML, and EPUB. Do not hand-edit anything under `output/`.

For compiled volumes, the assembler omits only actual heading-only **References**
stubs (optionally with an empty `#refs` Div), not arbitrary `99_` sections.
Fenced, inline, and indented literal examples remain source text, not active
anchors, references, or figure embeds. Generated part/cover identifiers and image
basenames may not collide with reproduced source content. Assembly plans the
complete config and accessibility registry before writing, refuses unsupported
bibliography/config syntax explicitly, and cleans obsolete sections only from
the prior assembly report's inventory. See the
[assembly contract](../development.md#assembling-the-omnibus) for the supported subsets, output
containment rules, and image-source mapping. This does not measure the rendered
volume's physical legibility.

Read [AGENTS.md](AGENTS.md), [../README.md](../README.md), and
[../../README.md](../../README.md) next.
