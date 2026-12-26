"""Scan rendered manuscript outputs for unresolved tokens and cross-references.

This is a post-render smoke gate, not a renderer and not a validation of the
manuscript's claims. It reads artifacts under ``output/`` written by the
external docxology/template engine, fails closed when no rendered text is
present, and reports any surviving ``{{...}}`` token or ``??``
cross-reference. PDF text is checked through ``pdftotext`` when available.
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

PROJECT_ROOT = Path(__file__).resolve().parents[2]

TOKEN_PATTERN = re.compile(r"\{\{[^{}\n]+\}\}")
CROSSREF_PATTERN = re.compile(r"\?\?")
EXCERPT_LIMIT = 140


@dataclass(frozen=True)
class SmokeFinding:
    """One unresolved token, cross-reference, or failed extraction."""

    source: str
    line: int
    kind: str
    excerpt: str

    def describe(self) -> str:
        location = f"{self.source}:{self.line}" if self.line else self.source
        return f"{location}: {self.kind}: {self.excerpt}"


@dataclass(frozen=True)
class RenderSmokeReport:
    """The rendered texts examined and every defect found in them."""

    scanned: tuple[str, ...]
    findings: tuple[SmokeFinding, ...]
    notes: tuple[str, ...]

    @property
    def passed(self) -> bool:
        return bool(self.scanned) and not self.findings


def _excerpt(text: str) -> str:
    compact = " ".join(text.split())
    if len(compact) <= EXCERPT_LIMIT:
        return compact
    return compact[: EXCERPT_LIMIT - 1] + "…"


def scan_text(source: str, text: str) -> tuple[SmokeFinding, ...]:
    """Report every unresolved template token and cross-reference in one text."""
    findings: list[SmokeFinding] = []
    for number, line in enumerate(text.splitlines(), start=1):
        for token in sorted(set(TOKEN_PATTERN.findall(line))):
            findings.append(
                SmokeFinding(
                    source,
                    number,
                    f"unresolved template token {token}",
                    _excerpt(line),
                )
            )
        if CROSSREF_PATTERN.search(line):
            findings.append(
                SmokeFinding(
                    source,
                    number,
                    "unresolved cross-reference ??",
                    _excerpt(line),
                )
            )
    return tuple(findings)


def _label(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def _extract_pdf_text(pdf: Path, pdftotext: str) -> tuple[str | None, str | None]:
    """Return extracted PDF text or a diagnostic when extraction fails."""
    try:
        completed = subprocess.run(
            [pdftotext, "-q", str(pdf), "-"],
            capture_output=True,
            text=True,
            check=False,
            timeout=120,
        )
    except (OSError, subprocess.SubprocessError) as error:
        return None, f"could not extract text from {pdf.name}: {error}"
    if completed.returncode != 0:
        detail = completed.stderr.strip() or f"exit status {completed.returncode}"
        return None, f"could not extract text from {pdf.name}: {detail}"
    return completed.stdout, None


def render_smoke(root: Path, *, pdftotext: str | None = None) -> RenderSmokeReport:
    """Scan rendered markdown, HTML, and PDF text under ``root/output``."""
    root = Path(root)
    output = root / "output"
    scanned: list[str] = []
    findings: list[SmokeFinding] = []
    notes: list[str] = []

    markdown_paths = (
        output / "pdf" / "_combined_manuscript.md",
        output / "web" / "_combined_manuscript.md",
    )
    for path in markdown_paths:
        if path.is_file():
            label = _label(path, root)
            scanned.append(label)
            findings.extend(scan_text(label, path.read_text(encoding="utf-8")))

    web = output / "web"
    if web.is_dir():
        for path in sorted(web.rglob("*.html")):
            label = _label(path, root)
            scanned.append(label)
            findings.extend(
                scan_text(label, path.read_text(encoding="utf-8", errors="replace"))
            )

    pdf_dir = output / "pdf"
    pdfs = sorted(pdf_dir.glob("*.pdf")) if pdf_dir.is_dir() else []
    if pdfs:
        tool = pdftotext if pdftotext is not None else shutil.which("pdftotext")
        if tool is None:
            notes.append(
                f"pdftotext not on PATH; skipped text scan for {len(pdfs)} PDF file(s)"
            )
        else:
            for pdf in pdfs:
                label = _label(pdf, root)
                text, error = _extract_pdf_text(pdf, tool)
                if error is not None:
                    findings.append(
                        SmokeFinding(label, 0, "PDF text extraction failed", error)
                    )
                    continue
                assert text is not None
                scanned.append(label)
                findings.extend(scan_text(label, text))

    return RenderSmokeReport(tuple(scanned), tuple(findings), tuple(notes))


def main(argv: Sequence[str] | None = None) -> int:
    """Run the render smoke gate and exit non-zero on missing output or defects."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=PROJECT_ROOT,
        help="project root containing rendered output under output/ (default: this project)",
    )
    args = parser.parse_args(argv)
    report = render_smoke(args.root)
    for source in report.scanned:
        print(f"scanned {source}")
    for note in report.notes:
        print(f"NOTE {note}")
    for finding in report.findings:
        print(f"FAIL {finding.describe()}")
    if not report.scanned:
        print(
            f"FAIL render smoke: no rendered outputs found under {args.root / 'output'}",
            file=sys.stderr,
        )
    print(
        f"render smoke: {'PASS' if report.passed else 'FAIL'} "
        f"scanned={len(report.scanned)} findings={len(report.findings)}"
    )
    return 0 if report.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
