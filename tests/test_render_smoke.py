"""The render smoke gate catches placeholders and unresolved cross-references."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from line_set.render_smoke import render_smoke, scan_text

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = PROJECT_ROOT / "scripts"


def _rendered_root(root: Path) -> Path:
    """Create a clean rendered output tree with markdown, HTML, and a PDF."""
    pdf_dir = root / "output" / "pdf"
    web_dir = root / "output" / "web"
    pdf_dir.mkdir(parents=True)
    web_dir.mkdir(parents=True)
    (pdf_dir / "_combined_manuscript.md").write_text(
        "See [Figure 1](#fig-one).\n\nFigure 1 resolves.\n", encoding="utf-8"
    )
    (web_dir / "index.html").write_text(
        "<html><body><p>Figure 1 resolves.</p></body></html>\n", encoding="utf-8"
    )
    (pdf_dir / "line_set_combined.pdf").write_bytes(b"%PDF-1.4\n")
    return root


def _pdftotext_program(directory: Path, text: str) -> Path:
    """Write a real executable that emits the supplied PDF text."""
    path = directory / "pdftotext"
    path.write_text(f"#!/bin/sh\nprintf '%s\\n' '{text}'\n", encoding="utf-8")
    path.chmod(0o755)
    return path


def test_clean_rendered_outputs_pass(tmp_path: Path) -> None:
    root = _rendered_root(tmp_path)
    tool = _pdftotext_program(tmp_path, "Figure 1 resolves.")
    report = render_smoke(root, pdftotext=str(tool))
    assert report.passed, [finding.describe() for finding in report.findings]
    assert report.scanned == (
        "output/pdf/_combined_manuscript.md",
        "output/web/index.html",
        "output/pdf/line_set_combined.pdf",
    )


def test_unresolved_template_token_fails(tmp_path: Path) -> None:
    root = _rendered_root(tmp_path)
    markdown = root / "output" / "pdf" / "_combined_manuscript.md"
    markdown.write_text("Author: {{ AUTHOR_NAME }}\n", encoding="utf-8")
    report = render_smoke(root, pdftotext=str(_pdftotext_program(tmp_path, "clean")))
    assert not report.passed
    kinds = [finding.kind for finding in report.findings]
    assert any("{{ AUTHOR_NAME }}" in kind for kind in kinds), kinds


def test_unresolved_cross_reference_fails(tmp_path: Path) -> None:
    root = _rendered_root(tmp_path)
    html = root / "output" / "web" / "index.html"
    html.write_text("<p>See Figure ?? for details.</p>\n", encoding="utf-8")
    report = render_smoke(root, pdftotext=str(_pdftotext_program(tmp_path, "clean")))
    assert not report.passed
    assert any("??" in finding.kind for finding in report.findings)


def test_pdf_text_with_unresolved_cross_reference_fails(tmp_path: Path) -> None:
    root = _rendered_root(tmp_path)
    tool = _pdftotext_program(tmp_path, "See Figure ?? in the PDF.")
    report = render_smoke(root, pdftotext=str(tool))
    assert not report.passed
    assert any(
        finding.source.endswith(".pdf") and "??" in finding.kind
        for finding in report.findings
    )


def test_the_gate_fails_closed_with_no_rendered_output(tmp_path: Path) -> None:
    report = render_smoke(tmp_path / "empty", pdftotext="pdftotext")
    assert not report.passed
    assert report.scanned == ()


def test_scan_text_is_line_oriented_and_deduplicates_tokens() -> None:
    findings = scan_text(
        "example.md",
        "clean line\n{{TOKEN}} and {{TOKEN}}\nFigure ??\n",
    )
    assert [(finding.line, finding.kind) for finding in findings] == [
        (2, "unresolved template token {{TOKEN}}"),
        (3, "unresolved cross-reference ??"),
    ]


def test_the_cli_reports_clean_and_broken_fixtures(tmp_path: Path) -> None:
    root = _rendered_root(tmp_path)
    tool = _pdftotext_program(tmp_path, "Figure 1 resolves.")
    env = {
        key: value for key, value in os.environ.items() if key != "LINE_SET_SIBLINGS"
    }
    env["PYTHONPATH"] = str(PROJECT_ROOT / "src")
    env["PATH"] = f"{tool.parent}{os.pathsep}{env.get('PATH', '')}"
    clean = subprocess.run(
        [sys.executable, str(SCRIPTS / "check_render_smoke.py"), "--root", str(root)],
        capture_output=True,
        text=True,
        cwd=str(PROJECT_ROOT),
        env=env,
    )
    assert clean.returncode == 0, clean.stdout + clean.stderr
    assert "render smoke: PASS" in clean.stdout

    (root / "output" / "web" / "index.html").write_text(
        "<p>See Figure ??</p>\n", encoding="utf-8"
    )
    broken = subprocess.run(
        [sys.executable, str(SCRIPTS / "check_render_smoke.py"), "--root", str(root)],
        capture_output=True,
        text=True,
        cwd=str(PROJECT_ROOT),
        env=env,
    )
    assert broken.returncode != 0
    assert "unresolved cross-reference" in broken.stdout
