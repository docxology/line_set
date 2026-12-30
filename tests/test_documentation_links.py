"""Maintained relative links resolve within this standalone repository.

A link like ``../../docs/line-set.md`` resolves cheerfully inside a working tree
that happens to have the right thing two levels up, and resolves to nothing for
anyone holding only this repository. This project is its own repository, so a
link that walks above the repository root is a dead link for most readers, and
three of them shipped inside the rendered manuscript before this gate existed.

The gate is therefore about *containment* first: the resolved target of every
relative markdown link must sit at or below the project root. It checks
existence as a second, separate question, because those are two different
failures — one is a link that cannot resolve for anyone, the other is a link
that names a file this repository does not have.

External references are not forbidden. They are required to be addressed as
external: an absolute URL, which travels, rather than a relative path out of the
tree, which does not. So an ``https://`` target is passed over here on purpose,
and the list of them is reported by
:func:`test_the_external_urls_are_a_short_and_deliberate_list` rather than
silently ignored.

Nothing here reads the network. A URL is checked for its shape, never fetched.

Verbatim manuscript payloads under ``docs/releases/evidence/`` retain links
from their original tree. Their current README navigation is checked; archived
payloads are evidence, not maintained pages whose bytes may be rewritten.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

from line_set._markdown_spans import fence_mask

PROJECT_ROOT = Path(__file__).resolve().parents[1]

#: Directories a documentation scan must not descend into.
#:
#: ``output/`` is disposable and holds a compiled copy of every work's prose,
#: which would be scanned twice and would make the corpus figure meaningless.
#: The rest are tool state, not documents.
SKIPPED_DIRS: frozenset[str] = frozenset(
    {
        ".git",
        ".venv",
        "output",
        "htmlcov",
        ".pytest_cache",
        ".ruff_cache",
        "__pycache__",
    }
)

#: An inline markdown link or image target, with any title string dropped.
LINK_RE = re.compile(r"!?\[[^\]]*\]\(\s*(<[^>]*>|[^)\s]+)(?:\s+\"[^\"]*\")?\s*\)")

#: A CommonMark angle-bracket autolink.
AUTOLINK_RE = re.compile(r"<(https?://[^>\s]+)>")

#: The ten declared LINE_SET repository URLs plus the companion.
REPOSITORY_URLS = (
    "https://github.com/docxology/red_line",
    "https://github.com/docxology/black_line",
    "https://github.com/docxology/golden_line",
    "https://github.com/docxology/white_line",
    "https://github.com/docxology/silver_line",
    "https://github.com/docxology/violet_line",
    "https://github.com/docxology/blue_line",
    "https://github.com/docxology/green_line",
    "https://github.com/docxology/copper_line",
    "https://github.com/docxology/iron_line",
    "https://github.com/docxology/witness_register",
)

#: Targets that are not paths at all.
NON_PATH_PREFIXES: tuple[str, ...] = ("http://", "https://", "mailto:", "#")


def markdown_files() -> tuple[Path, ...]:
    """Maintained Markdown, including archive navigation but not raw payloads."""
    found = []
    for path in sorted(PROJECT_ROOT.rglob("*.md")):
        relative = path.relative_to(PROJECT_ROOT)
        if any(part in SKIPPED_DIRS for part in relative.parts):
            continue
        if (
            relative.parts[:3] == ("docs", "releases", "evidence")
            and path.name != "README.md"
        ):
            continue
        found.append(path)
    return tuple(found)


def link_targets(text: str) -> tuple[str, ...]:
    """Every inline link and autolink target outside a fenced block, in order.

    Fenced blocks are excluded because a path inside one is being shown, not
    followed — the render recipes in ``docs/development.md`` name directories
    that deliberately do not exist here.
    """
    marks = fence_mask(text)
    targets = []
    for line, fenced in zip(text.splitlines(), marks, strict=True):
        if fenced:
            continue
        links = list(LINK_RE.finditer(line))
        inline_spans = [(match.start(), match.end()) for match in links]
        found = [(match.start(), match.group(1).strip("<>")) for match in links]
        for match in AUTOLINK_RE.finditer(line):
            if not any(left <= match.start() < right for left, right in inline_spans):
                found.append((match.start(), match.group(1)))
        targets.extend(target for _, target in sorted(found))
    return tuple(targets)


def relative_links() -> tuple[tuple[Path, str], ...]:
    """Every link that is meant to resolve as a path, with the file it is in."""
    found = []
    for path in markdown_files():
        for target in link_targets(path.read_text(encoding="utf-8")):
            if target.startswith(NON_PATH_PREFIXES):
                continue
            found.append((path, target))
    return tuple(found)


def escaping(links: tuple[tuple[Path, str], ...]) -> tuple[str, ...]:
    """The links whose resolved target is not inside the project root."""
    escaped = []
    for path, target in links:
        resolved = (path.parent / target.partition("#")[0]).resolve()
        if resolved != PROJECT_ROOT and PROJECT_ROOT not in resolved.parents:
            escaped.append(f"{path.relative_to(PROJECT_ROOT)} -> {target}")
    return tuple(escaped)


# ------------------------------------------------------------- the scan set


def test_preserved_manuscript_links_match_their_original_editions() -> None:
    """Only the seven known figure links may be missing from these exact bytes."""
    plates = ("vocabulary_matrix.png", "installation_surface.png")
    fragments = {
        "manuscript-20260729/00_abstract.md": (
            "a48e7527a462cd5c520bf617598f89cbad0c64091aeeebf429e8ccb7bfa788ab",
            ("../output/figures/set_compass.png",),
        ),
        "manuscript-20260729/04_examples.md": (
            "e43d1a4efd4a32752327467cc46267f72ef5d70990a617c28016a8dc6ca53330",
            tuple(f"../output/figures/{name}" for name in plates),
        ),
        "manuscript-v0.6.1-eight-line/04_examples.md": (
            "72de0613ba41f058b68b0afa6157dc339118e81046958899450392750d4094b1",
            tuple(f"../../output/figures/{name}" for name in plates),
        ),
        "manuscript-v0.7.0-ten-line/04_examples.md": (
            "ae6faa79115b4e14417bf7afb4f32e595819f8668631e284631debef8513ec87",
            tuple(f"../../output/figures/{name}" for name in plates),
        ),
    }
    prefix = "docs/releases/evidence"
    # Read the simple block list without adding a YAML dependency.
    profile = (PROJECT_ROOT / "compliance_profile.yaml").read_text(encoding="utf-8")
    lines = [line.partition("#")[0].rstrip() for line in profile.splitlines()]
    starts = [i for i, line in enumerate(lines) if line.startswith("links:")]
    assert len(starts) == 1 and lines[starts[0]] == "links:"
    block = []
    for line in lines[starts[0] + 1 :]:
        if not line:
            continue
        if not line.startswith(" "):
            break
        block.append(line.strip())
    expected_files = sorted(f"{prefix}/{name}" for name in fragments)
    assert block[:1] == ["exclude:"]
    assert sorted(block[1:]) == [f"- {path}" for path in expected_files]

    for name, (digest, expected) in fragments.items():
        path = PROJECT_ROOT / prefix / name
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest, name
        missing = []
        for target in link_targets(path.read_text(encoding="utf-8")):
            if target.startswith("https://github.com/docxology/line_set/blob/main/"):
                original = PROJECT_ROOT / target.split("/blob/main/", 1)[1]
            else:
                original = path.parent / target
            assert PROJECT_ROOT in original.resolve().parents, target
            if not original.is_file():
                missing.append(target)
        assert tuple(missing) == expected, name


def test_the_scan_found_documents_and_links_to_check() -> None:
    """An empty scan set would make every gate below vacuous."""
    files = markdown_files()
    assert len(files) > 20, [path.name for path in files]
    assert (PROJECT_ROOT / "README.md") in files
    assert (PROJECT_ROOT / "docs" / "manuscript" / "06_conclusion.md") in files
    links = relative_links()
    assert len(links) > 20, links


def test_documentation_index_links_every_maintained_page_once() -> None:
    """A complete index must cover maintained docs and avoid duplicate links."""
    docs = PROJECT_ROOT / "docs"
    index = docs / "documentation-index.md"
    targets = [
        target.partition("#")[0]
        for target in link_targets(index.read_text(encoding="utf-8"))
        if not target.startswith(NON_PATH_PREFIXES)
    ]
    assert len(targets) == len(set(targets)), "duplicate link in documentation index"
    linked = {(index.parent / target).resolve() for target in targets}
    maintained = []
    for path in sorted(docs.rglob("*.md")):
        relative = path.relative_to(PROJECT_ROOT)
        if (
            relative.parts[:3] == ("docs", "releases", "evidence")
            and len(relative.parts) > 4
        ):
            continue
        maintained.append(path.resolve())
    missing = [
        path.relative_to(PROJECT_ROOT).as_posix()
        for path in maintained
        if path not in linked
    ]
    assert not missing, f"maintained docs missing from index: {missing}"


def test_api_readme_links_the_generated_index_and_checks() -> None:
    text = (PROJECT_ROOT / "docs" / "api" / "README.md").read_text(encoding="utf-8")
    assert "[API index](index.md)" in text
    assert "scripts/build_api_docs.py" in text
    assert "tests/test_api_docs.py" in text


# ------------------------------------------------------------- containment


def test_no_relative_link_resolves_outside_the_repository() -> None:
    """The gate this module exists for.

    A separated copy of this project is the ordinary case, not the exception.
    A relative target that climbs above the project root is dead for every
    reader who has only this repository, whatever it happens to find here.
    """
    assert escaping(relative_links()) == ()


def test_the_containment_check_catches_a_link_that_climbs_out(tmp_path: Path) -> None:
    """The positive control: a check that cannot fail is not a check.

    The escaping path is exercised against a real file with a real ``../../``
    target, so the gate above is known to be measuring something.
    """
    document = PROJECT_ROOT / "docs" / "planted.md"
    escaped = escaping(((document, "../../docs/line-set.md"),))
    assert escaped == ("docs/planted.md -> ../../docs/line-set.md",)
    assert escaping(((document, "../README.md"),)) == ()
    assert escaping(((document, "architecture.md#digests"),)) == ()


def test_the_link_scan_reads_targets_and_leaves_fenced_paths_alone() -> None:
    """The extraction the two gates stand on, shown working and shown bounded."""
    text = (
        "See [a doc](docs/a.md) and [an anchor](#sec:x).\n"
        "![Plate.](../output/figures/p.png){#fig:p width=100%}\n"
        "<https://example.org/autolink> and [wrapped](<https://example.org/wrapped>).\n"
        "```bash\n"
        "cd /wherever/you/cloned/template\n"
        "see [shown, not followed](docs/inside_a_fence.md)\n"
        "<https://example.org/fenced>\n"
        "```\n"
        '[titled](docs/b.md "A title")\n'
    )
    assert link_targets(text) == (
        "docs/a.md",
        "#sec:x",
        "../output/figures/p.png",
        "https://example.org/autolink",
        "https://example.org/wrapped",
        "docs/b.md",
    )


# --------------------------------------------------------------- existence


def test_every_in_repository_link_names_a_file_that_is_here() -> None:
    """Containment is not enough; a contained link can still name nothing.

    ``output/`` is excluded because it is disposable by design and is rebuilt
    by the figure and volume builders. The manuscript's embeds are checked
    against the built plates by ``tests/test_figures.py``, which builds them
    first; duplicating that here would only make this module depend on a
    rasterizer it does not need.
    """
    dangling = []
    for path, target in relative_links():
        resolved = (path.parent / target.partition("#")[0]).resolve()
        if PROJECT_ROOT not in resolved.parents:
            continue  # an escaping link; the containment gate owns that failure
        parts = resolved.relative_to(PROJECT_ROOT).parts
        if "output" in parts:
            continue
        if parts[:2] == ("docs", "manuscript") and "../output/" in target:
            # The manuscript embeds its plates across the docs-first layout
            # boundary with an ``../output/`` prefix; the built plates are
            # gated by ``tests/test_figures.py``, not here.
            continue
        if not resolved.exists():
            dangling.append(f"{path.relative_to(PROJECT_ROOT)} -> {target}")
    assert dangling == []


# ---------------------------------------------------------- external links


def test_the_external_urls_are_a_short_and_deliberate_list() -> None:
    """External references are allowed, and are held to being enumerable.

    They are the correct way to address something outside this repository, and
    the reason the links above can be required to stay inside it. This gate
    keeps that list visible and refuses a target that only looks like a URL.
    """
    urls = sorted(
        {
            target
            for path in markdown_files()
            for target in link_targets(path.read_text(encoding="utf-8"))
            if target.startswith(("http://", "https://"))
        }
    )
    assert urls, "the sibling works are cited by URL; an empty list means they are not"
    assert all(url.startswith("https://") for url in urls), urls
    for repository in REPOSITORY_URLS:
        assert repository in urls, repository


def test_a_target_that_is_not_a_path_is_not_treated_as_one() -> None:
    """Anchors, URLs, and mail addresses are not files and are not resolved."""
    for target in ("#sec:x", "https://example.org/a", "mailto:someone@example.org"):
        assert target.startswith(NON_PATH_PREFIXES), target
    assert not "docs/a.md".startswith(NON_PATH_PREFIXES)
