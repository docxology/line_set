"""Publication metadata: consistent versions, canonical URLs, edition boundaries.

These local contracts bind package/config/citation versions and repository
identities. They do not independently verify an external archive or deposit.
"""

from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path

from line_set import SET_VERSION, __version__
from line_set import version as version_module

ROOT = Path(__file__).resolve().parents[1]
CITATION = ROOT / "CITATION.cff"
CODEMETA = ROOT / "codemeta.json"
ZENODO = ROOT / ".zenodo.json"
CONFIG = ROOT / "docs" / "manuscript" / "config.yaml"
PUBLICATION = ROOT / "docs" / "publication.md"
ARCHITECTURE = ROOT / "docs" / "assets" / "architecture-overview.svg"
LICENSE = ROOT / "LICENSE"
PYPROJECT = ROOT / "pyproject.toml"
README = ROOT / "README.md"

SELF = "line_set"

#: Canonical public repository URL for every declared work and the companion.
SIBLING_URLS = {
    "red_line": "https://github.com/docxology/red_line",
    "black_line": "https://github.com/docxology/black_line",
    "golden_line": "https://github.com/docxology/golden_line",
    "white_line": "https://github.com/docxology/white_line",
    "witness_register": "https://github.com/docxology/witness_register",
    "silver_line": "https://github.com/docxology/silver_line",
    "violet_line": "https://github.com/docxology/violet_line",
    "blue_line": "https://github.com/docxology/blue_line",
    "green_line": "https://github.com/docxology/green_line",
    "copper_line": "https://github.com/docxology/copper_line",
    "iron_line": "https://github.com/docxology/iron_line",
}

#: Verified earlier or archive DOI asserted for each sibling across all three
#: metadata files. These identify the edition named, not a later checkout.
SIBLING_DOIS = {
    "red_line": "10.5281/zenodo.21754240",
    "black_line": "10.5281/zenodo.22833503",
    "golden_line": "10.5281/zenodo.22833506",
    "white_line": "10.5281/zenodo.21754242",
    "witness_register": "10.5281/zenodo.22833511",
    "silver_line": "10.5281/zenodo.24124425",
    "violet_line": "10.5281/zenodo.25069476",
    "blue_line": "10.5281/zenodo.24124418",
    "green_line": "10.5281/zenodo.24124419",
    "copper_line": "10.5281/zenodo.25069691",
    "iron_line": "10.5281/zenodo.25069693",
}

#: Earlier sibling editions retained only as clearly historical references.
HISTORICAL_SIBLING_DOIS = {
    "black_line": ("10.5281/zenodo.21754236",),
    "golden_line": ("10.5281/zenodo.21754238",),
    "witness_register": ("10.5281/zenodo.21754246",),
    "silver_line": (
        "10.5281/zenodo.24069439",
        "10.5281/zenodo.22833486",
    ),
    "blue_line": (
        "10.5281/zenodo.24069451",
        "10.5281/zenodo.22833490",
    ),
    "green_line": (
        "10.5281/zenodo.24069457",
        "10.5281/zenodo.22833492",
    ),
}

#: line_set's own retained source-archive references in CITATION.cff.
LINE_SET_ARCHIVE_DOIS = {
    "10.5281/zenodo.25071244",
    "10.5281/zenodo.24124421",
    "10.5281/zenodo.24069475",
    "10.5281/zenodo.22833507",
}


#: A DOI as the registries publish them.
DOI_PATTERN = re.compile(r"10\.\d{4,9}/[-._;()/:A-Za-z0-9]+")


def _config_paper_version() -> str:
    text = CONFIG.read_text(encoding="utf-8")
    in_paper = False
    for line in text.splitlines():
        if line.strip() and not line.startswith((" ", "#")):
            in_paper = line.strip() == "paper:"
            continue
        if in_paper:
            match = re.match(r'\s+version:\s*"([^"]+)"\s*$', line)
            if match:
                return match.group(1)
    raise AssertionError("paper.version not found in docs/manuscript/config.yaml")


def _cff_field(name: str) -> str:
    for line in CITATION.read_text(encoding="utf-8").splitlines():
        match = re.match(rf'{name}:\s*"([^"]+)"\s*$', line)
        if match:
            return match.group(1)
    raise AssertionError(f"{name} not found in CITATION.cff")


def _citation_references() -> list[str]:
    """Each reference block in CITATION.cff, in file order."""
    _, references = CITATION.read_text(encoding="utf-8").split("references:\n", 1)
    return [block for block in references.split("  - type:") if block.strip()]


def _zenodo_dois() -> set[str]:
    zenodo = json.loads(ZENODO.read_text(encoding="utf-8"))
    return {
        item["identifier"]
        for item in zenodo["related_identifiers"]
        if item.get("scheme") == "doi"
    }


def _publication_rows() -> dict[str, str]:
    """Map each sibling row in the publication table to its full line."""
    rows: dict[str, str] = {}
    for line in PUBLICATION.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^\| `([^`]+)` \|", line)
        if match:
            rows[match.group(1)] = line
    return rows


def _pyproject() -> dict:
    return tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))


def _citation_licenses() -> set[str]:
    """The SPDX licenses declared in CITATION.cff, after its license key."""
    licenses: set[str] = set()
    in_license = False
    for line in CITATION.read_text(encoding="utf-8").splitlines():
        if line.startswith("license:"):
            in_license = True
            continue
        if in_license:
            match = re.match(r"\s+-\s+(\S+)\s*$", line)
            if not match:
                break
            licenses.add(match.group(1))
    return licenses


def test_the_four_version_statements_agree() -> None:
    """Package, manuscript, CITATION.cff, and .zenodo.json state one version."""

    zenodo = json.loads(ZENODO.read_text(encoding="utf-8"))
    assert _cff_field("version") == __version__
    assert zenodo["version"] == __version__
    assert _config_paper_version() == __version__


def test_the_version_module_re_exports_the_package_version() -> None:
    assert version_module.__version__ == __version__


def test_the_architecture_overview_names_the_current_edition() -> None:
    text = ARCHITECTURE.read_text(encoding="utf-8")
    assert f"v{__version__} · set {SET_VERSION}" in text


def test_the_citation_names_this_repository_exactly() -> None:
    expected = f"https://github.com/docxology/{SELF}"
    assert _cff_field("repository-code") == expected
    zenodo = json.loads(ZENODO.read_text(encoding="utf-8"))
    supplements = [
        item["identifier"]
        for item in zenodo["related_identifiers"]
        if item["relation"] == "isSupplementTo"
    ]
    assert supplements == [expected]


def test_the_archived_doi_cannot_identify_the_current_candidate() -> None:
    config = CONFIG.read_text(encoding="utf-8")
    publication = config.split("publication:\n", 1)[1].split("\n\n", 1)[0]
    current_doi = re.search(r'^  doi: "([^"]*)"$', publication, re.MULTILINE)
    archive_doi = re.search(r'archived_version_doi: "([^"]+)"', publication).group(1)
    archive_version = re.search(r'archived_version: "([^"]+)"', publication).group(1)
    assert current_doi is None or current_doi.group(1) != archive_doi
    assert archive_version != __version__
    citation, references = CITATION.read_text(encoding="utf-8").split(
        "references:\n", 1
    )
    assert archive_doi not in DOI_PATTERN.findall(citation)
    archives = references.split("  - type: software")[1:]
    assert any(
        f'version: "{archive_version}"' in archive
        and f'doi: "{archive_doi}"' in archive
        for archive in archives
    )


def test_retained_citation_cohort_uses_canonical_urls() -> None:
    """Every retained citation reference uses its canonical public URL."""

    citation = CITATION.read_text(encoding="utf-8")
    zenodo = json.loads(ZENODO.read_text(encoding="utf-8"))
    identifiers = {item["identifier"] for item in zenodo["related_identifiers"]}
    rows = _publication_rows()
    for sibling, url in SIBLING_URLS.items():
        assert f'repository-code: "{url}"' in citation, sibling
        assert url in identifiers, sibling
        assert url in rows[sibling], sibling


def test_sibling_dois_agree_across_citation_zenodo_and_publication() -> None:
    """One verified DOI per sibling, consistent across all three metadata files."""

    citation_dois = set(DOI_PATTERN.findall("\n".join(_citation_references())))
    expected = set(SIBLING_DOIS.values())
    historical = {doi for dois in HISTORICAL_SIBLING_DOIS.values() for doi in dois}
    assert _zenodo_dois() == expected
    for sibling, doi in SIBLING_DOIS.items():
        assert doi in citation_dois, sibling
        row_dois = set(DOI_PATTERN.findall(_publication_rows()[sibling]))
        assert row_dois == {doi}, (sibling, sorted(row_dois))
    assert citation_dois == expected | historical | LINE_SET_ARCHIVE_DOIS


def test_historical_sibling_dois_are_labeled_historical() -> None:
    """Older sibling identifiers remain as clearly historical references."""

    references = _citation_references()
    publication = PUBLICATION.read_text(encoding="utf-8")
    for sibling, dois in HISTORICAL_SIBLING_DOIS.items():
        for doi in dois:
            matching = [block for block in references if doi in block]
            assert matching, (sibling, doi)
            labeled = any("historical" in block.lower() for block in matching)
            assert labeled, (sibling, doi)
            assert doi in publication, (sibling, doi)
            assert doi not in _zenodo_dois(), (sibling, doi)


def _codemeta() -> dict:
    return json.loads(CODEMETA.read_text(encoding="utf-8"))


def test_codemeta_matches_pyproject_citation_and_the_dual_license() -> None:
    """CodeMeta carries the real package description, version, URL, and licenses."""
    codemeta = _codemeta()
    project = _pyproject()["project"]
    repository = f"https://github.com/docxology/{SELF}"
    assert codemeta["@context"] == "https://doi.org/10.5063/schema/codemeta-2.0"
    assert codemeta["@type"] == "SoftwareSourceCode"
    assert codemeta["name"] == project["name"] == SELF
    assert codemeta["description"] == project["description"]
    assert "Source edition" not in codemeta["description"]
    assert codemeta["version"] == project["version"] == __version__
    assert codemeta["version"] == _cff_field("version")
    assert codemeta["codeRepository"] == repository
    license_value = codemeta["license"]
    licenses = license_value if isinstance(license_value, list) else [license_value]
    assert sorted(licenses) == sorted(
        f"https://spdx.org/licenses/{name}" for name in _citation_licenses()
    )
    assert set(licenses) == {
        "https://spdx.org/licenses/MIT",
        "https://spdx.org/licenses/CC-BY-4.0",
    }
    current, references = CITATION.read_text(encoding="utf-8").split("references:\n", 1)
    assert "date-released:" not in current
    assert "datePublished" not in codemeta
    date = "-".join(__version__.split(".")[:3])
    assert codemeta["dateModified"] == date
    config = CONFIG.read_text(encoding="utf-8")
    assert f'  date: "{date}"' in config
    assert '  release_status: "unreleased"' in config
    tagged = next(
        entry
        for entry in references.split("  - type: software")
        if 'version: "0.9.1"' in entry and f'url: "{repository}/tree/v0.9.1"' in entry
    )
    assert 'date-released: "2026-12-11"' in tagged
    assert "dateCreated" not in codemeta


def test_no_compliance_prefixed_identity_or_placeholder_is_shipped() -> None:
    """Compliance scaffolding must not leak into active public surfaces."""
    skip_dirs = {
        ".git",
        ".venv",
        "output",
        "htmlcov",
        "__pycache__",
        ".pytest_cache",
        ".ruff_cache",
        "node_modules",
        "graft",
    }
    text_suffixes = {
        ".py",
        ".md",
        ".toml",
        ".cff",
        ".json",
        ".yaml",
        ".yml",
        ".bib",
        ".txt",
        ".sh",
        ".cfg",
    }
    offenders = []
    for path in ROOT.rglob("*"):
        if not path.is_file() or path.suffix not in text_suffixes:
            continue
        if any(part in skip_dirs for part in path.parts):
            continue
        if path == Path(__file__):
            continue
        relative = path.relative_to(ROOT)
        if relative.parts[:3] == ("docs", "releases", "evidence"):
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if "compliance-" in content or "Generated-by-hand" in content:
            offenders.append(str(relative))
    assert not offenders, f"compliance scaffold or placeholder in: {offenders}"


def test_the_license_declares_both_halves() -> None:
    text = LICENSE.read_text(encoding="utf-8")
    assert "MIT License" in text
    assert "CC BY 4.0" in text or "CC-BY-4.0" in text
    assert "creativecommons.org/licenses/by/4.0" in text
    assert "Permission is hereby granted, free of charge" in text


def test_pyproject_license_matches_license_and_citation() -> None:
    """The packaged license expression names both SPDX halves."""

    project = _pyproject()["project"]
    expression = project["license"]
    assert expression == "MIT AND CC-BY-4.0"
    assert project["license-files"] == ["LICENSE"]
    assert (ROOT / "LICENSE").is_file()
    assert _citation_licenses() == {"MIT", "CC-BY-4.0"}
    zenodo = json.loads(ZENODO.read_text(encoding="utf-8"))
    assert zenodo["license"].upper() == "CC-BY-4.0"
    assert "MIT" in expression and "CC-BY-4.0" in expression


def test_pyproject_urls_match_citation_zenodo_and_readme() -> None:
    """Package URLs point at the repository, docs, issues, and verified archive."""

    urls = _pyproject()["project"]["urls"]
    repository = f"https://github.com/docxology/{SELF}"
    assert urls["Repository"] == repository
    assert urls["Homepage"] == repository
    assert urls["Issues"] == f"{repository}/issues"
    assert urls["Documentation"] == f"{repository}/blob/main/docs/README.md"
    assert urls["Archive"] == "https://doi.org/10.5281/zenodo.25071244"

    assert _cff_field("repository-code") == repository
    assert _cff_field("url") == repository
    zenodo = json.loads(ZENODO.read_text(encoding="utf-8"))
    supplements = [
        item["identifier"]
        for item in zenodo["related_identifiers"]
        if item["relation"] == "isSupplementTo"
    ]
    assert supplements == [repository]
    assert "10.5281/zenodo.25071244" in LINE_SET_ARCHIVE_DOIS
    readme = README.read_text(encoding="utf-8")
    assert urls["Documentation"] in readme or "docs/README.md" in readme
    assert "https://doi.org/10.5281/zenodo.25071244" in readme


def test_pyproject_classifiers_cover_the_declared_python_floor() -> None:
    """Classifiers agree with the CI interpreter matrix and OS independence."""

    classifiers = set(_pyproject()["project"]["classifiers"])
    assert "Operating System :: OS Independent" in classifiers
    assert "Programming Language :: Python :: 3" in classifiers
    for minor in range(11, 16):
        assert f"Programming Language :: Python :: 3.{minor}" in classifiers
    assert "Development Status :: 4 - Beta" in classifiers
    assert "Intended Audience :: Science/Research" in classifiers


def test_no_absolute_local_path_is_shipped() -> None:
    """A path from the author's machine is both noise and a small leak."""

    skip_dirs = {
        ".git",
        ".venv",
        "output",
        "htmlcov",
        "__pycache__",
        ".pytest_cache",
        ".ruff_cache",
        "node_modules",
        "graft",
    }
    text_suffixes = {
        ".py",
        ".md",
        ".toml",
        ".cff",
        ".json",
        ".yaml",
        ".yml",
        ".bib",
        ".txt",
        ".sh",
        ".cfg",
    }
    offenders = []
    for path in ROOT.rglob("*"):
        if not path.is_file() or path.suffix not in text_suffixes:
            continue
        if any(part in skip_dirs for part in path.parts):
            continue
        if path.name == "test_publication_metadata.py":
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        # Derive the machine-local home prefix at runtime and also refuse
        # common fleet-mounted or Linux home prefixes. The test file itself is
        # excluded above so these literals cannot trip its own guard.
        local_prefixes = (
            str(Path.home().parent) + "/",
            "/Volumes/",
            "/home/",
        )
        if any(prefix in content for prefix in local_prefixes):
            offenders.append(str(path.relative_to(ROOT)))
    assert not offenders, f"absolute local paths in: {offenders}"
