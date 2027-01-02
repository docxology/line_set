"""Recorder controls use real package sources and files, without siblings."""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from line_set import (
    LINE_SET,
    SetStatus,
    check_pinned_sources,
    reading_digest,
    reading_from_canonical,
)
from line_set.recording import _write_record, build_record, main, review_date
from tests.support import environment, import_sandbox, write_line_package


def test_review_date_refuses_missing_or_dateless_configuration(tmp_path: Path) -> None:
    path = tmp_path / "config.yaml"
    with pytest.raises(SystemExit):
        review_date(path)
    path.write_text("paper:\n  title: Example\n")
    with pytest.raises(SystemExit):
        review_date(path)
    path.write_text('paper:\n  date: "2026-10-21"\n')
    assert review_date(path) == "2026-10-21"


@pytest.mark.parametrize("scalar", ["2026-10-21", "'2026-10-21' # published"])
def test_review_date_reads_only_the_direct_paper_date(
    tmp_path: Path, scalar: str
) -> None:
    path = tmp_path / "config.yaml"
    path.write_text(
        "archive:\n  date: 2001-01-01\n"
        "paper:\n  metadata:\n    date: 2002-02-02\n"
        f"  date: {scalar}\n",
        encoding="utf-8",
    )
    assert review_date(path) == "2026-10-21"


@pytest.mark.parametrize(
    "contents",
    [
        "archive:\n  date: 2026-10-21\n",
        "paper:\n  metadata:\n    date: 2026-10-21\n",
        "paper:\n  date: 2026-10-21 extra\n",
        "paper:\n  date: 2026-02-30\n",
        "paper:\n  date: 20261021\n",
        "paper:\n  date: '2026-10-21\n",
    ],
)
def test_review_date_rejects_ambiguous_or_invalid_dates(
    tmp_path: Path, contents: str
) -> None:
    path = tmp_path / "config.yaml"
    path.write_text(contents, encoding="utf-8")
    with pytest.raises(SystemExit, match="--as-of"):
        review_date(path)


def test_recorder_refuses_absence_without_writing(tmp_path: Path) -> None:
    with import_sandbox(), environment("LINE_SET_SIBLINGS", str(tmp_path)):
        target = tmp_path / "absent.json"
        with pytest.raises(SystemExit) as exc:
            main(["--as-of", "2026-10-21", "--out", str(target)])
        assert exc.value.code == 1
        assert not target.exists()


def test_recorder_refuses_readable_but_unpinned_sources(tmp_path: Path) -> None:
    for index, entry in enumerate(LINE_SET):
        write_line_package(
            tmp_path / entry.package_name / "src",
            entry.package_name,
            (f"NAME_{index}",),
            registry_sizes={"PRIMARY": index + 1},
        )
    target = tmp_path / "unpinned.json"
    with import_sandbox(), environment("LINE_SET_SIBLINGS", str(tmp_path)):
        record, _ = build_record("2026-11-06")
        assert record["reading"]["status"] == SetStatus.SET_LEGIBLE.value
        with pytest.raises(SystemExit) as exc:
            main(["--as-of", "2026-11-06", "--out", str(target)])
        assert exc.value.code == 1
        assert not target.exists()


def test_recorder_writes_rechecks_and_rejects_changed_or_missing_records(
    tmp_path: Path,
) -> None:
    for index, entry in enumerate(LINE_SET):
        write_line_package(
            tmp_path / entry.package_name / "src",
            entry.package_name,
            (f"NAME_{index}",),
            registry_sizes={"PRIMARY": index + 1},
            source_revision=f"{index + 1:040x}",
        )
    target = tmp_path / "record.json"
    args = ["--as-of", "2026-10-21", "--out", str(target)]
    with import_sandbox(), environment("LINE_SET_SIBLINGS", str(tmp_path)):
        with pytest.raises(SystemExit) as exc:
            main([*args, "--check"])
        assert exc.value.code == 1
        main(args)
        original = target.read_bytes()
        main([*args, "--check"])
        assert target.read_bytes() == original
        record = json.loads(original)
        record["vocabulary_census"]["distinct_names"] += 1
        target.write_text(json.dumps(record))
        with pytest.raises(SystemExit) as exc:
            main([*args, "--check"])
        assert exc.value.code == 1


@pytest.mark.skipif(
    os.name != "posix" or os.geteuid() == 0,
    reason="requires POSIX file-permission enforcement for the current user",
)
def test_recorder_respects_existing_file_write_permissions(tmp_path: Path) -> None:
    target = tmp_path / "record.json"
    original = b'{"previous": true}\n'
    target.write_bytes(original)
    target.chmod(0o444)
    try:
        with pytest.raises(PermissionError):
            _write_record(target, b'{"replacement": true}\n')
        assert target.read_bytes() == original
        assert list(tmp_path.iterdir()) == [target]
    finally:
        target.chmod(0o644)


def test_partial_record_write_preserves_previous_file(tmp_path: Path) -> None:
    pytest.importorskip("resource")
    target = tmp_path / "record.json"
    original = b'{"previous": true}\n'
    target.write_bytes(original)
    child = """
import errno
from pathlib import Path
import resource
import signal
import sys

from line_set.recording import _write_record

signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
resource.setrlimit(resource.RLIMIT_FSIZE, (32, 32))
try:
    _write_record(Path(sys.argv[1]), b"x" * 1024)
except OSError as error:
    if error.errno != errno.EFBIG:
        raise
else:
    raise AssertionError("the file-size limit should interrupt the write")
"""
    subprocess.run([sys.executable, "-c", child, str(target)], check=True)
    assert target.read_bytes() == original
    assert list(tmp_path.iterdir()) == [target]


def test_public_view_withholds_identity_without_erasing_private_record(
    tmp_path: Path,
) -> None:
    hidden = "violet_line"
    for index, entry in enumerate(LINE_SET):
        write_line_package(
            tmp_path / entry.package_name / "src",
            entry.package_name,
            (f"NAME_{index}",),
            registry_sizes={"PRIMARY": index + 1},
            source_revision="a" * 40 if entry.id == hidden else f"{index + 1:040x}",
        )
    private_path = tmp_path / "private.json"
    public_path = tmp_path / "public.json"
    args = ["--as-of", "2026-11-06"]
    with import_sandbox(), environment("LINE_SET_SIBLINGS", str(tmp_path)):
        main([*args, "--out", str(private_path)])
        private_bytes = private_path.read_bytes()
        private = json.loads(private_bytes)
        private_reading = reading_from_canonical(json.dumps(private["reading"]))
        assert check_pinned_sources(private_reading).passed
        source = next(
            item for item in private_reading.observations if item.line_id == hidden
        )
        public_args = [
            *args,
            "--out",
            str(public_path),
            "--withhold-source",
            hidden,
        ]
        main(public_args)
        public_bytes = public_path.read_bytes()
        public = json.loads(public_bytes)
        assert public["schema_version"] == "2.0-public"
        assert public["withheld_sources"] == [hidden]
        assert public["source_revisions"][hidden] is None
        reading = reading_from_canonical(json.dumps(public["reading"]))
        observation = next(
            item for item in reading.observations if item.line_id == hidden
        )
        assert observation.provenance.source_revision is None
        assert observation.provenance.module_origin is None
        assert source.provenance.source_revision.encode() not in public_bytes
        assert source.provenance.module_origin.encode() not in public_bytes
        assert reading.status is SetStatus.SET_LEGIBLE
        assert reading_digest(reading) == public["reading_digest"]
        assert not check_pinned_sources(reading).passed
        main([*public_args, "--check"])
        assert public_path.read_bytes() == public_bytes
        assert private_path.read_bytes() == private_bytes
        with pytest.raises(SystemExit) as exc:
            main([*args, "--out", str(public_path), "--check"])
        assert exc.value.code == 1


@pytest.mark.parametrize("hidden", ["violet_line", "copper_line", "iron_line"])
@pytest.mark.parametrize("defect", ["absent", "unpinned", "collision"])
def test_public_view_does_not_bypass_withheld_source_admission(
    tmp_path: Path, defect: str, hidden: str
) -> None:
    for index, entry in enumerate(LINE_SET):
        if entry.id == hidden and defect == "absent":
            continue
        token = (
            "NAME_0"
            if entry.id == hidden and defect == "collision"
            else f"NAME_{index}"
        )
        revision = (
            None if entry.id == hidden and defect == "unpinned" else f"{index + 1:040x}"
        )
        write_line_package(
            tmp_path / entry.package_name / "src",
            entry.package_name,
            (token,),
            registry_sizes={"PRIMARY": index + 1},
            source_revision=revision,
        )
    target = tmp_path / "public.json"
    with import_sandbox(), environment("LINE_SET_SIBLINGS", str(tmp_path)):
        with pytest.raises(SystemExit) as exc:
            main(
                [
                    "--as-of",
                    "2026-11-06",
                    "--out",
                    str(target),
                    "--withhold-source",
                    hidden,
                ]
            )
        assert exc.value.code == 1
        assert not target.exists()


def test_public_view_check_rejects_changed_withheld_vocabulary(tmp_path: Path) -> None:
    for index, entry in enumerate(LINE_SET):
        write_line_package(
            tmp_path / entry.package_name / "src",
            entry.package_name,
            (f"NAME_{index}",),
            registry_sizes={"PRIMARY": index + 1},
            source_revision=f"{index + 1:040x}",
        )
    target = tmp_path / "public.json"
    args = [
        "--as-of",
        "2026-11-06",
        "--out",
        str(target),
        "--withhold-source",
        "violet_line",
    ]
    with import_sandbox(), environment("LINE_SET_SIBLINGS", str(tmp_path)):
        main(args)
    before = target.read_bytes()
    write_line_package(
        tmp_path / "violet_line" / "src",
        "violet_line",
        ("CHANGED_NAMESPACE",),
        registry_sizes={"PRIMARY": 7},
        source_revision="b" * 40,
    )
    with import_sandbox(), environment("LINE_SET_SIBLINGS", str(tmp_path)):
        with pytest.raises(SystemExit) as exc:
            main([*args, "--check"])
        assert exc.value.code == 1
    assert target.read_bytes() == before


def test_unknown_source_withholding_refuses_before_writing(tmp_path: Path) -> None:
    target = tmp_path / "public.json"
    with pytest.raises(ValueError):
        build_record("2026-11-06", withheld_sources=("undeclared_line",))
    with pytest.raises(SystemExit) as exc:
        main(["--out", str(target), "--withhold-source", "undeclared_line"])
    assert exc.value.code == 2
    assert not target.exists()


def test_only_private_record_detects_withheld_revision_only_change(
    tmp_path: Path,
) -> None:
    hidden_index = next(
        index for index, entry in enumerate(LINE_SET) if entry.id == "violet_line"
    )
    for index, entry in enumerate(LINE_SET):
        write_line_package(
            tmp_path / entry.package_name / "src",
            entry.package_name,
            (f"NAME_{index}",),
            registry_sizes={"PRIMARY": index + 1},
            source_revision=f"{index + 1:040x}",
        )
    private = tmp_path / "private.json"
    public = tmp_path / "public.json"
    args = ["--as-of", "2026-11-06"]
    public_args = [
        *args,
        "--out",
        str(public),
        "--withhold-source",
        "violet_line",
    ]
    with import_sandbox(), environment("LINE_SET_SIBLINGS", str(tmp_path)):
        main([*args, "--out", str(private)])
        main(public_args)
    public_before = public.read_bytes()
    private_before = private.read_bytes()
    write_line_package(
        tmp_path / "violet_line" / "src",
        "violet_line",
        (f"NAME_{hidden_index}",),
        registry_sizes={"PRIMARY": hidden_index + 1},
        source_revision="c" * 40,
    )
    with import_sandbox(), environment("LINE_SET_SIBLINGS", str(tmp_path)):
        main([*public_args, "--check"])
        with pytest.raises(SystemExit) as exc:
            main([*args, "--out", str(private), "--check"])
        assert exc.value.code == 1
    assert public.read_bytes() == public_before
    assert private.read_bytes() == private_before


def test_public_view_withholds_multiple_sources_only_after_complete_admission(
    tmp_path: Path,
) -> None:
    hidden = ("violet_line", "copper_line", "iron_line")
    for index, entry in enumerate(LINE_SET):
        write_line_package(
            tmp_path / entry.package_name / "src",
            entry.package_name,
            (f"NAME_{index}",),
            registry_sizes={"PRIMARY": index + 1},
            source_revision=f"{index + 1:040x}",
        )
    private_path = tmp_path / "private.json"
    public_path = tmp_path / "public.json"
    args = ["--as-of", "2026-11-08"]
    public_args = [
        *args,
        "--out",
        str(public_path),
        *(
            argument
            for line_id in hidden
            for argument in ("--withhold-source", line_id)
        ),
    ]
    with import_sandbox(), environment("LINE_SET_SIBLINGS", str(tmp_path)):
        main([*args, "--out", str(private_path)])
        private_bytes = private_path.read_bytes()
        private = json.loads(private_bytes)
        full = reading_from_canonical(json.dumps(private["reading"]))
        assert check_pinned_sources(full).passed
        main(public_args)
        public_bytes = public_path.read_bytes()
        public = json.loads(public_bytes)
        projected = reading_from_canonical(json.dumps(public["reading"]))
        assert set(public["withheld_sources"]) == set(hidden)
        assert projected.status is SetStatus.SET_LEGIBLE
        assert projected.set_digest == full.set_digest
        assert projected.observations
        full_by_id = {item.line_id: item for item in full.observations}
        for item in projected.observations:
            source = full_by_id[item.line_id]
            assert item.tokens == source.tokens
            if item.line_id in hidden:
                assert item.provenance.source_revision is None
                assert item.provenance.module_origin is None
                assert public["source_revisions"][item.line_id] is None
                assert source.provenance.source_revision.encode() not in public_bytes
                assert source.provenance.module_origin.encode() not in public_bytes
            else:
                assert item.provenance == source.provenance
        assert public["vocabulary_census"] == private["vocabulary_census"]
        assert not check_pinned_sources(projected).passed
        main([*public_args, "--check"])
        for wrong_view in (
            [*args, "--out", str(public_path), "--check"],
            [*public_args, "--out", str(private_path), "--check"],
        ):
            with pytest.raises(SystemExit) as exc:
                main(wrong_view)
            assert exc.value.code == 1
        assert public_path.read_bytes() == public_bytes
        assert private_path.read_bytes() == private_bytes
