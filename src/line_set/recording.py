"""Record the complete pinned namespace reading quoted by the manuscript.

The artifact retains observed sibling versions, registry identities, source
revisions, published names and a vocabulary census. Tests replay its canonical
reading and check its identity and arithmetic without requiring the siblings;
freshness is compared wherever the same pinned sources are accessible.
Authored prose must be reviewed against the record, not certified by matching
sentences. None of these measurements evaluates a sibling's conclusions.

The default date comes from ``docs/manuscript/config.yaml``, not the clock.
When preserving an earlier measurement across a publication update, pass its
recorded date with ``--as-of``. A new write records the running producer version;
``--check`` retains the historical producer while requiring every measurement
field and canonical byte to match. Defaulting to today would move ``recorded_on`` and the
digest derived from it on every run, which would leave the record disagreeing
with the prose that quotes it and with its own freshness check the next
morning. Taking a reading for a *new* review date is a deliberate act: pass
``--as-of`` and update the manuscript date, the set version, and any prose
whose numbers moved.

Canonical recording additionally requires complete package metadata, pinned
source receipts and completed discovery. Readable unpinned development
packages remain valid inputs to ``read_set`` but cannot become canonical
manuscript evidence.

An explicitly requested public view withholds selected source identities only
after the complete underlying reading has passed those gates. Its distinct
schema and withheld-source list disclose that it is not publicly pinned source
proof. Checking that view recomputes the same admitted measurement and projection.
"""

from __future__ import annotations

import argparse
from dataclasses import replace
from datetime import date
import json
import os
from stat import S_IMODE, S_ISREG
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from . import (
    LINE_SET,
    SET_VERSION,
    SHARED_TOKENS,
    ReadCode,
    SetStatus,
    __version__,
    canonical_reading,
    read_set,
    check_pinned_sources,
    reading_digest,
    registry_digest,
    sibling_path_resolver,
    vocabulary_census,
)
from .omnibus import OmnibusError, _read_paper_fields
from .record_identity import record_bytes_match

#: Where the record lives, beside the prose that quotes it.
RECORD_PATH = (
    Path(__file__).resolve().parents[2] / "docs" / "manuscript" / "reading_record.json"
)

#: The manuscript configuration that carries the review date.
CONFIG_PATH = (
    Path(__file__).resolve().parents[2] / "docs" / "manuscript" / "config.yaml"
)


def review_date(config_path: Path = CONFIG_PATH) -> str:
    """Return the manuscript's review date, or refuse to guess one.

    Read from the manuscript rather than taken from the clock, so the record
    stays pinned to the paper it is filed beside. A missing or dateless config
    raises instead of falling back to today: a silent fallback would write a
    record dated to whenever the script last ran, which is the drift this
    function exists to prevent.
    """
    try:
        value = _read_paper_fields(config_path).get("date", "")
    except OSError as error:
        raise SystemExit(
            f"cannot read {config_path} for the review date: {error}"
        ) from error
    except OmnibusError as error:
        raise SystemExit(
            f"{error}; supply paper.date or pass --as-of explicitly"
        ) from error

    try:
        if date.fromisoformat(value).isoformat() == value:
            return value
    except ValueError:
        pass
    raise SystemExit(
        f"{config_path} declares no ISO review date, so there is no date to "
        "record against; add a paper.date field or pass --as-of explicitly"
    )


#: Bumped when the record's shape changes, so a reader can tell which it holds.
SCHEMA_VERSION = "2.0"
PUBLIC_SCHEMA_VERSION = "2.0-public"

#: How the census was taken, recorded so the numbers are not bare.
CENSUS_METHOD = (
    "Every enum exported at each declared package's root was counted, together "
    "with all __members__ names including aliases, deduplicating class objects. "
    "canonical_members counts values reached by ordinary enum iteration; declared_members counts names with repeats; "
    "distinct_names is what survives deduplication within one line, which is "
    "what the collision scan compares."
)


def build_record(
    as_of: str | None, *, withheld_sources: tuple[str, ...] = ()
) -> tuple[dict[str, object], list[str]]:
    """Read pinned sources, optionally withholding identities in a public view."""
    withheld = tuple(sorted(set(withheld_sources)))
    unknown = set(withheld) - {entry.id for entry in LINE_SET}
    if unknown:
        raise ValueError(f"cannot withhold undeclared sources: {sorted(unknown)}")
    resolver = sibling_path_resolver(entry.package_name for entry in LINE_SET)
    reading = read_set(LINE_SET, SHARED_TOKENS, resolver=resolver, as_of=as_of)

    refusals: list[str] = []
    unread = sorted(
        observation.line_id
        for observation in reading.observations
        if observation.code is not ReadCode.RESOLVED
    )
    if unread:
        refusals.append(f"these declared lines could not be read: {unread}")
    if reading.status is not SetStatus.SET_LEGIBLE:
        refusals.append(f"the reading is {reading.status.value}, not set_legible")
    if not refusals:
        pinned = check_pinned_sources(reading)
        if not pinned.passed:
            refusals.append(pinned.detail)

    census: dict[str, dict[str, int]] = {}
    if not refusals:
        for entry in LINE_SET:
            module = sys.modules[entry.package_name]
            counted = vocabulary_census(module)
            census[entry.id] = {
                "enum_classes": counted.enum_classes,
                "declared_members": counted.declared_members,
                "distinct_names": counted.distinct_names,
                "within_line_repeats": counted.within_line_repeats,
                "canonical_members": counted.canonical_members,
            }

    pairs = sum(len(observation.tokens) for observation in reading.observations)
    distinct = len(
        {token for observation in reading.observations for token in observation.tokens}
    )
    recorded_reading = reading
    if withheld:
        recorded_reading = replace(
            reading,
            observations=tuple(
                replace(
                    observation,
                    provenance=replace(
                        observation.provenance,
                        module_origin=None,
                        source_revision=None,
                    ),
                )
                if observation.line_id in withheld
                else observation
                for observation in reading.observations
            ),
        )
    record = {
        "schema_version": PUBLIC_SCHEMA_VERSION if withheld else SCHEMA_VERSION,
        "package_version": __version__,
        "set_version": SET_VERSION,
        "recorded_on": reading.read_as_of,
        "resolver_mode": "sibling_path_resolver",
        "source_revisions": {
            item.line_id: item.provenance.source_revision
            for item in recorded_reading.observations
        },
        "set_digest": registry_digest(LINE_SET, SHARED_TOKENS),
        "reading_digest": reading_digest(recorded_reading),
        "reading": json.loads(canonical_reading(recorded_reading)),
        "vocabulary_census": {
            "method": CENSUS_METHOD,
            "per_line": census,
            "enum_classes": sum(item["enum_classes"] for item in census.values()),
            "declared_members": sum(
                item["declared_members"] for item in census.values()
            ),
            "canonical_members": sum(
                item["canonical_members"] for item in census.values()
            ),
            "line_and_name_pairs": pairs,
            "distinct_names": distinct,
            "names_carried_by_more_than_one_line": sorted(
                collision.token
                for collision in (*reading.collisions, *reading.exempted_collisions)
            ),
        },
    }
    if withheld:
        record["withheld_sources"] = list(withheld)
    return record, refusals


def _write_record(path: Path, payload: bytes) -> None:
    """Replace the reading record after the complete payload is on disk."""
    path.parent.mkdir(parents=True, exist_ok=True)
    destination = path.resolve()
    try:
        previous = destination.stat()
    except FileNotFoundError:
        previous_mode = None
    else:
        if not S_ISREG(previous.st_mode):
            raise ValueError(f"Reading record is not a regular file: {destination}")
        # Require write access to the existing file without truncating it.
        os.close(os.open(destination, os.O_WRONLY))
        previous_mode = S_IMODE(previous.st_mode)

    with TemporaryDirectory(
        dir=destination.parent, prefix=".reading-record-"
    ) as staging:
        pending = Path(staging) / "record.json"
        with pending.open("wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        if previous_mode is not None:
            pending.chmod(previous_mode)
        pending.replace(destination)


def main(argv: list[str] | None = None) -> None:
    """Write the record, or refuse and say which prerequisite was missing."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--as-of",
        help=(
            "ISO review date to record (defaults to the manuscript's review "
            "date from config.yaml, never to today)"
        ),
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=RECORD_PATH,
        help="where to write the record (defaults to docs/manuscript/reading_record.json)",
    )
    parser.add_argument(
        "--withhold-source",
        action="append",
        choices=tuple(entry.id for entry in LINE_SET),
        default=[],
        help=(
            "write an explicitly unpinned public view without this line's source "
            "revision or module path; repeat for additional lines. Complete "
            "underlying pinned-source admission is still required"
        ),
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="compare against the record on disk without rewriting it",
    )
    args = parser.parse_args(argv)

    record, refusals = build_record(
        args.as_of or review_date(), withheld_sources=tuple(args.withhold_source)
    )
    if refusals:
        for reason in refusals:
            print(f"REFUSED {reason}", file=sys.stderr)
        print(
            "A canonical record requires a complete, collision-free reading of "
            "pinned sources. Select source snapshots and rerun.",
            file=sys.stderr,
        )
        sys.exit(1)

    rendered = json.dumps(record, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    if args.check:
        if not args.out.exists():
            print(f"FAIL no record at {args.out}", file=sys.stderr)
            sys.exit(1)
        held_bytes = args.out.read_bytes()
        if not record_bytes_match(held_bytes, record):
            print(
                f"FAIL {args.out} disagrees with a live reading; rerun without "
                "--check to refresh it",
                file=sys.stderr,
            )
            sys.exit(1)
        held = json.loads(held_bytes)
        print(
            f"OK {args.out} measurement agrees with a live reading taken now; "
            f"retained producer={held['package_version']}, checker={__version__}"
        )
        return

    _write_record(args.out, rendered.encode("utf-8"))
    census = record["vocabulary_census"]
    assert isinstance(census, dict)
    digest = record["reading_digest"]
    assert isinstance(digest, str)
    print(f"wrote {args.out}")
    print(f"  recorded_on={record['recorded_on']} reading_digest={digest[:16]}")
    print(
        f"  {census['enum_classes']} enum classes, "
        f"{census['declared_members']} declared members, "
        f"{census['line_and_name_pairs']} line-and-name pairs, "
        f"{census['distinct_names']} distinct names"
    )
