# Publication and citation

## How to cite

Cite an inspected source checkout by repository, declared version, and full
commit SHA. For a checkout of `main`, use `git rev-parse HEAD` to obtain the
exact revision and substitute it in this development example.

> Friedman, D. A. (2026). *The Line Set: The Collected Volume* (source
> version 2026.12.29, commit `<checkout-sha>`) [Software source].
> <https://github.com/docxology/line_set>.

```bibtex
@software{friedman_line_set_source_2026,
  author  = {Friedman, Daniel Ari},
  title   = {The Line Set: The Collected Volume},
  version = {2026.12.29},
  year    = {2026},
  url     = {https://github.com/docxology/line_set},
  note    = {Software source at Git commit <checkout-sha>}
}
```

The [0.9.1 source tag](https://github.com/docxology/line_set/tree/v0.9.1)
retains its December 11, 2026 date and opening atlas. The development version
continues to use the reviewed 0.9.0 reading and producer pins.

The owner-chosen **Collected Volume** display title is retained. It labels
this software-source citation, not evidence of a public compiled-volume
deposit. Three objects remain separate:

- The public Main software source archive. Zenodo published the source ZIP
  from the **v0.9.0** tag on December 10, 2026.
  [Version DOI 10.5281/zenodo.25071244](https://doi.org/10.5281/zenodo.25071244) ·
  [GitHub v0.9.0 release](https://github.com/docxology/line_set/releases/tag/v0.9.0)
- The standalone wrapper paper, *The Line Set: Holding Instruments Apart*.
  A source-ZIP DOI does not independently identify a rendered PDF/HTML/EPUB.
- The **PRIVATE eleven-work omnibus**, excluding Witness. No omnibus deposit
  or DOI is claimed, and source publication does not authorize its disclosure.

Earlier source ZIPs include [0.8.0](https://doi.org/10.5281/zenodo.24124421) and
[0.7.0](https://doi.org/10.5281/zenodo.24069475).
The **0.2.0** archive keeps its
published title, *The Line Set: Holding Instruments Apart*, and DOI
<https://doi.org/10.5281/zenodo.22833507>. The citation file retains all
four of its own historical source references. The manuscript config identifies
v0.9.0 as the latest verified source ZIP listed here.

`CITATION.cff` carries the citation metadata in machine-readable form, and
`.zenodo.json` carries the deposit metadata. The version declarations are
synchronized with `docs/manuscript/config.yaml`; publication metadata is checked
by `tests/test_publication_metadata.py`.

On 2026-10-21 the [Zenodo API](https://zenodo.org/api/records/22833507)
reported the historical DOI as version 0.2.0 under the title
*The Line Set: Holding Instruments Apart*. Preserve that observed identity
and the owner's separate Collected Volume display-title decision. Any future
deposit must describe its actual object; title similarity is not evidence that
a source archive, standalone wrapper, and private omnibus are the same object.
The [archived identity receipt](releases/evidence/archived-identity-v0.2.0.json)
binds that reference's title, version and DOI to the retained API response hash.

## Persistent Identifiers and Verification

Verify a version DOI against the external record before citing it. Check the
repository, tag, version, access, and deposited contents. Keep placeholder
identifiers out of citations. A reserved identifier records the reservation
only.

## Manual reserve-first DOI publication

This is an alternative for a specifically owner-authorized object, not a
prerequisite for the normal authorized public GitHub Release plus existing
Zenodo hook workflow.

1. Create the authorized Zenodo draft without publishing and reserve its DOI.
2. Verify the reservation and exact object/version/access metadata externally.
   Record the reservation as reserved, not as a published source identity.
   Do not replace a source archive's identifier with a standalone paper's DOI
   or move an older DOI into current citation/config fields.
3. Prepare and re-render that object's DOI-bearing artifacts, inspect them, and
   retain checksums and provenance appropriate to the authorized access scope.
4. Upload and publish only the authorized object, then independently verify its
   actual record and deposited contents. A local test or metadata edit is not
   a publication receipt. A published exact-edition DOI may occupy supported
   current citation/config fields; permanent DOI absence is not the policy.

## The other works

This work is one of the collected set. The works reference each other by name,
repository URL, and — where minted — DOI. Native instruments do not import
siblings; Main reads their published bindings, and Witness accepts reports by
value. The shared envelope schema is aligned by published convention rather
than a runtime dependency between instruments. The membership is declared in
`src/line_set/registry.py`; this table is a citation convenience and does not
define it.

The DOI column names the verified earlier or archive edition for each work
where one is asserted; it names that edition, not a later source checkout. The
[producer pins](releases/evidence/producer-pins-v0.9.0.json)
identify the exact software sources used by the current reading.

| Work | Role | Repository | DOI |
| --- | --- | --- | --- |
| `red_line` | line — what I refuse (personal security boundary) | <https://github.com/docxology/red_line> | `https://doi.org/10.5281/zenodo.21754240` |
| `black_line` | line — how I try to do strong work (declaration coverage) | <https://github.com/docxology/black_line> | `https://doi.org/10.5281/zenodo.22833503` |
| `golden_line` | line — what is worth reaching toward (directional readings) | <https://github.com/docxology/golden_line> | `https://doi.org/10.5281/zenodo.22833506` |
| `white_line` | line — what is absent, withheld, or unknowable (absence ledger) | <https://github.com/docxology/white_line> | `https://doi.org/10.5281/zenodo.21754242` |
| `witness_register` | companion beside the set — co-registration without aggregation | <https://github.com/docxology/witness_register> | `https://doi.org/10.5281/zenodo.22833511` |
| `silver_line` | memory and succession | <https://github.com/docxology/silver_line> | <https://doi.org/10.5281/zenodo.24124425> |
| `violet_line` | consent records | <https://github.com/docxology/violet_line> | <https://doi.org/10.5281/zenodo.25069476> |
| `blue_line` | continuing stewardship | <https://github.com/docxology/blue_line> | <https://doi.org/10.5281/zenodo.24124418> |
| `green_line` | capacity under development | <https://github.com/docxology/green_line> | <https://doi.org/10.5281/zenodo.24124419> |
| `copper_line` | finite-resource arithmetic and burden attribution | <https://github.com/docxology/copper_line> | <https://doi.org/10.5281/zenodo.25069691> |
| `iron_line` | scenario-bound recorded recovery comparisons | <https://github.com/docxology/iron_line> | <https://doi.org/10.5281/zenodo.25069693> |

Superseded companion references remain historical in `CITATION.cff`:
`black_line` `10.5281/zenodo.21754236`, `golden_line` `10.5281/zenodo.21754238`,
and `witness_register` `10.5281/zenodo.21754246` are earlier manuscript
editions. The older source archives are `silver_line` 0.4.0
`10.5281/zenodo.24069439` and 0.1.0 `10.5281/zenodo.22833486`; `blue_line`
0.3.1 `10.5281/zenodo.24069451` and 0.1.0 `10.5281/zenodo.22833490`; and
`green_line` 0.4.0 `10.5281/zenodo.24069457` and 0.1.0 `10.5281/zenodo.22833492`.

The current declaration has ten public instruments. Main is their colorless
reader. Witness and the privately held eleven-work omnibus have separate custody.

The owner authorized the November 8, 2026 campaign's GitHub Releases with the
existing public Zenodo hooks active. That dated authority is not evidence of
this candidate's publication or blanket future authority. For a future
owner-authorized release, inspect authenticated hooks immediately before
publication, retain the authorized existing public integration, and verify
each resulting record's repository, tag, version, access, and contents.
Never guess a DOI, assign an older object's DOI to later source, or amend
immutable tags to insert a later identifier. PyPI, private-source disclosure,
and new private deposit automation remain unauthorized.

## Before a public release

- [ ] Every gate in `AGENTS.md` green on a clean checkout.
- [ ] `LICENSE` present and accurate.
- [ ] Screen tracked source and assets for absolute local paths, secrets,
      and undisclosed historical provenance. Link Violet through its clean
      public source project.
- [ ] Git history and staged files reviewed for unauthorized private content;
      preserve existing history and immutable tags rather than rewriting them.
- [ ] The rendered PDF regenerated at the release tree.
