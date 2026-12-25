"""Derive the point size each plate's smallest label reaches on the page.

Every plate in this project repeats its color encoding in a shape and a word,
so the distinctions survive a grayscale print. That mitigation is worth nothing
if the repeated word is too small to read once the plate has been scaled down
into a column of text, and a floor stated in canvas units cannot tell you
whether it has been: a canvas unit is not a unit the page has.

:mod:`line_set.figures.canvas` holds the canvas-unit floor, which stops a label
being *authored* too small. This module holds the other half, and it is the
binding one — it derives, from files that already exist in the checkout, the
size at which each plate's smallest label lands in the rendered document:

``rendered_pt = min_font_units * rendered_width_pt / canvas_width_units``

The identity holds because the renderer scales the whole plate to one declared
width, so a canvas unit and a point are related by a single ratio across the
plate. ``rendered_width_pt`` is the smaller of two bounds, matching the
``\\includegraphics[width=...,height=...,keepaspectratio]`` the shared render
template emits:

* the ``width=NN%`` attribute on the figure's markdown embed, as a fraction of
  the text width; and
* the height cap ``rendering.figure_height_fraction`` times the text height,
  converted back into a width through the plate's own aspect ratio.

Frontmatter placements use ``rendering.front_matter_figure_height_fraction``
and the configured cover image uses ``rendering.cover_height_fraction``; an
absent declaration falls back to the shared template default. When the height
cap binds first the whole plate shrinks and every label shrinks with it, which
is the failure this module exists to catch and which no inspection of the SVG
alone would reveal.

Nothing here reads a rendered PDF. ``measure_project`` uses standalone source
config and placements only. ``measure_surface`` accepts explicit standalone or
compiled placements, their exact source-SVG mapping and the corresponding
config, including a not-yet-written assembly plan. It does not infer compiled
coverage from a carrier's source manuscript or authenticate PNG/SVG identity.
The supported geometry model is US Letter with explicit inch margins. Lengths
are TeX points (``1in = 72.27pt``); native render qualification remains separate.

What this establishes is that the smallest *authored* label clears the floor. It
does not establish that a person has read the plate, that the glyphs a
substituted font would produce are the ones measured, or that the plate is
informative. Those stay in ``docs/TODO.md``.
"""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from .._markdown_spans import mask_literals

#: TeX points per inch. The ``geometry`` package and LaTeX font sizes agree on
#: this unit, so no conversion is needed anywhere downstream.
TEX_PT_PER_INCH = 72.27

#: US Letter, the ``geometry`` default this manuscript inherits.
PAPER_WIDTH_IN = 8.5
PAPER_HEIGHT_IN = 11.0

#: Floor for the smallest in-plate label, in rendered TeX points.
#:
#: Below this the "shape and word repeat the meaning" mitigation stops working:
#: the word is in the raster but not readable at print scale. Six points is the
#: smallest size this figure set treats as readable body-adjacent text, and it
#: is the same floor the sibling line projects hold their plates to, so a
#: reader moving between the papers meets one standard rather than five.
MIN_LEGIBLE_PT = 6.0

#: Height cap the shared render template applies when a project declares no
#: ``rendering.figure_height_fraction``. Recorded because the cap is invisible
#: in this project's own sources — it is injected into the generated LaTeX —
#: and it is the single largest cause of a plate shrinking without anyone
#: editing it.
DEFAULT_FIGURE_HEIGHT_FRACTION = 0.50

#: Height cap the template applies to frontmatter-page figures when the project
#: declares no ``rendering.front_matter_figure_height_fraction``.
DEFAULT_FRONT_MATTER_FIGURE_HEIGHT_FRACTION = 0.50

#: Height cap the template applies to the title-page cover when the project
#: declares no ``rendering.cover_height_fraction``.
DEFAULT_COVER_HEIGHT_FRACTION = 0.60

#: Width fraction the template gives the title-page cover image.
COVER_WIDTH_FRACTION = 0.98

#: Label the shipped figure registry gives the title-page cover plate.
COVER_IMAGE_LABEL = "fig:cover-plate"

#: Valid placement classes for height-fraction routing.
FIGURE_PLACEMENTS = ("body", "front_matter", "cover")

_GEOMETRY_RE = re.compile(r'^[ \t]*geometry:\s*"([^"]+)"', re.MULTILINE)
_GEOMETRY_KEY_RE = re.compile(r"(left|right|top|bottom)\s*=\s*([0-9.]+)in")
_HEIGHT_FRACTION_RE = re.compile(
    r"^[ \t]{2,}figure_height_fraction:[ \t]*([0-9.]+)(?:[ \t]+#[^\r\n]*)?[ \t]*\r?$",
    re.MULTILINE,
)
_FRONT_MATTER_HEIGHT_FRACTION_RE = re.compile(
    r"^[ \t]{2,}front_matter_figure_height_fraction:[ \t]*([0-9.]+)(?:[ \t]+#[^\r\n]*)?[ \t]*\r?$",
    re.MULTILINE,
)
_COVER_HEIGHT_FRACTION_RE = re.compile(
    r"^[ \t]{2,}cover_height_fraction:[ \t]*([0-9.]+)(?:[ \t]+#[^\r\n]*)?[ \t]*\r?$",
    re.MULTILINE,
)
_EMBED_RE = re.compile(r"!\[[^\]]*\]\(([^)]+)\)(?:[ \t]*\{([^}]*)\})?", re.DOTALL)
_LABEL_ATTR_RE = re.compile(r"#(fig:[A-Za-z0-9][A-Za-z0-9_.-]*)")
_WIDTH_ATTR_RE = re.compile(r"width=([0-9.]+)%")
_FONT_SIZE_RE = re.compile(r"([0-9.]+)(?:px)?")
_CSS_FONT_SIZE_RE = re.compile(
    r"(?:^|[;{])\s*font-size\s*:\s*([0-9.]+)px(?=\s*(?:[;}]|$))"
)
_CSS_LITERALS_RE = re.compile(
    r"""/\*.*?\*/|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'""", re.DOTALL
)
_SVG_NUMBER_RE = re.compile(r"[0-9.]+")


@dataclass(frozen=True)
class PageGeometry:
    """The text block of the rendered page, in TeX points."""

    text_width_pt: float
    text_height_pt: float


@dataclass(frozen=True)
class HeightFractions:
    """The declared height caps for body, frontmatter, and cover placements."""

    figure: float = DEFAULT_FIGURE_HEIGHT_FRACTION
    front_matter: float = DEFAULT_FRONT_MATTER_FIGURE_HEIGHT_FRACTION
    cover: float = DEFAULT_COVER_HEIGHT_FRACTION


@dataclass(frozen=True)
class EmbedOccurrence:
    """One placement; image_path is the exact authored image destination."""

    source: str
    line: int
    image_path: str
    label: str
    width_fraction: float
    placement: str = "auto"

    @property
    def filename(self) -> str:
        return Path(self.image_path).name


@dataclass(frozen=True)
class FigureLegibility:
    """One occurrence's smallest authored label projected onto its page model.

    Attributes:
        label: The ``fig:`` cross-reference label on the embed.
        filename: The embedded raster's filename.
        canvas_width: SVG canvas width, in canvas units.
        canvas_height: SVG canvas height, in canvas units.
        min_font_units: Smallest ``font-size`` the plate emitted.
        width_fraction: The ``width=NN%`` attribute on the embed, as a fraction.
        rendered_width_pt: Width the plate occupies on the page.
        height_bound: True when the height cap, not the declared width,
            decided ``rendered_width_pt`` — the shrink-the-whole-plate case.
        rendered_min_pt: ``min_font_units`` as it lands on the page.
        source, source_line: Original placement location, when supplied.
        surface: Explicit standalone or compiled measurement scope.
    """

    label: str
    filename: str
    canvas_width: float
    canvas_height: float
    min_font_units: float
    width_fraction: float
    rendered_width_pt: float
    height_bound: bool
    rendered_min_pt: float
    source: str = ""
    source_line: int = 0
    surface: str = "standalone"

    @property
    def legible(self) -> bool:
        """True when the smallest label clears :data:`MIN_LEGIBLE_PT`."""
        return self.rendered_min_pt >= MIN_LEGIBLE_PT


def parse_page_geometry(config_text: str) -> PageGeometry:
    """Derive the text block from a manuscript ``config.yaml``.

    A config that declares no ``geometry`` string is refused rather than
    defaulted: guessing the margins would produce a number that looks derived
    and is not.
    """
    match = _GEOMETRY_RE.search(config_text)
    if match is None:
        raise ValueError(
            "the manuscript config declares no 'geometry:' string, so the text "
            "block cannot be derived; the rendered point size of every label "
            "depends on it and this module will not guess it"
        )
    margins = {
        key: float(value) for key, value in _GEOMETRY_KEY_RE.findall(match.group(1))
    }
    missing = sorted({"left", "right", "top", "bottom"} - set(margins))
    if missing:
        raise ValueError(
            f"the geometry string names no {missing} margin, so the text block "
            "cannot be derived"
        )
    return PageGeometry(
        text_width_pt=(PAPER_WIDTH_IN - margins["left"] - margins["right"])
        * TEX_PT_PER_INCH,
        text_height_pt=(PAPER_HEIGHT_IN - margins["top"] - margins["bottom"])
        * TEX_PT_PER_INCH,
    )


def parse_height_fractions(config_text: str) -> HeightFractions:
    """Return the declared figure, frontmatter, and cover height caps."""

    def declared(pattern: re.Pattern[str], default: float) -> float:
        match = pattern.search(config_text)
        return default if match is None else float(match.group(1))

    return HeightFractions(
        figure=declared(_HEIGHT_FRACTION_RE, DEFAULT_FIGURE_HEIGHT_FRACTION),
        front_matter=declared(
            _FRONT_MATTER_HEIGHT_FRACTION_RE,
            DEFAULT_FRONT_MATTER_FIGURE_HEIGHT_FRACTION,
        ),
        cover=declared(_COVER_HEIGHT_FRACTION_RE, DEFAULT_COVER_HEIGHT_FRACTION),
    )


def parse_height_fraction(config_text: str) -> float:
    """Return the declared body figure height cap, or the template's default."""
    return parse_height_fractions(config_text).figure


def _paper_lines(config_text: str) -> list[tuple[int, str]]:
    """Return lines inside the top-level ``paper:`` block with line numbers."""
    lines = config_text.splitlines()
    start: int | None = None
    for index, line in enumerate(lines):
        if line.rstrip() == "paper:":
            start = index + 1
            break
    if start is None:
        return []
    block: list[tuple[int, str]] = []
    for index in range(start, len(lines)):
        line = lines[index]
        if line.strip() and not line[0].isspace() and not line.lstrip().startswith("#"):
            break
        block.append((index + 1, line))
    return block


def parse_frontmatter_names(config_text: str) -> frozenset[str]:
    """Return the Markdown filenames declared in ``paper.frontmatter``."""
    for _, line in _paper_lines(config_text):
        match = re.match(r"^[ \t]{2,}frontmatter:[ \t]*(.*)$", line)
        if match is None:
            continue
        try:
            entries, _ = json.JSONDecoder().raw_decode(match.group(1).lstrip())
        except ValueError as error:
            raise ValueError(
                "the manuscript config paper.frontmatter must be an inline JSON list"
            ) from error
        if not isinstance(entries, list) or any(
            not isinstance(name, str) for name in entries
        ):
            raise ValueError(
                "the manuscript config paper.frontmatter must name Markdown files"
            )
        return frozenset(entries)
    return frozenset()


def _yaml_string(raw: str) -> str:
    """Decode one single-line YAML string scalar for a path-like value."""
    value = raw.strip()
    if not value or value.startswith("#"):
        return ""
    if value[0] in ("'", '"'):
        quote = value[0]
        end = value.find(quote, 1)
        if end == -1:
            raise ValueError("unterminated quoted cover image path")
        rest = value[end + 1 :]
        if rest.strip() and not rest.lstrip().startswith("#"):
            raise ValueError("unexpected text after quoted cover image path")
        return value[1:end]
    return re.split(r"[ \t]+#", value, maxsplit=1)[0].rstrip()


def _cover_image_declaration(config_text: str) -> tuple[str, int] | None:
    """Return the configured ``paper.cover.image`` path and its line number."""
    in_cover = False
    cover_indent: int | None = None
    for line_number, line in _paper_lines(config_text):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" "))
        if cover_indent is None:
            if stripped == "cover:":
                in_cover = True
                cover_indent = indent
            continue
        if indent <= cover_indent:
            break
        match = re.match(r"^[ \t]*image:[ \t]*(.*)$", line)
        if match is not None and in_cover:
            image = _yaml_string(match.group(1))
            if image:
                return image, line_number
    return None


def parse_cover_image(config_text: str) -> str | None:
    """Return the configured ``paper.cover.image`` path, if declared."""
    found = _cover_image_declaration(config_text)
    return None if found is None else found[0]


def _cover_svg_source(manuscript: Path, image_path: str) -> Path:
    """Resolve the source SVG for a configured cover image path.

    The template resolves a configured cover relative to the manuscript, its
    parent project, and the project output tree. Follow the same search order
    so a project-local or manuscript-local declaration measures the same plate.
    """
    raw = Path(image_path)
    roots = [manuscript, manuscript.parent, manuscript.parent.parent]
    for root in roots:
        candidate = (root / raw).with_suffix(".svg")
        if candidate.is_file():
            return candidate
        output_candidate = (root / "output" / raw).with_suffix(".svg")
        if output_candidate.is_file():
            return output_candidate
    return (manuscript / raw).with_suffix(".svg")


def parse_embeds(
    manuscript_dir: Path, *, frontmatter: frozenset[str] = frozenset()
) -> tuple[EmbedOccurrence, ...]:
    """Return every placement in source/offset order, including repeated images.

    Missing width means full text width. No basename or label deduplication is
    performed: two placements of one image can have different physical sizes.
    A source named in ``frontmatter`` is marked as a frontmatter placement.
    """
    embeds: list[EmbedOccurrence] = []
    for source in sorted(manuscript_dir.glob("*.md")):
        placement = "front_matter" if source.name in frontmatter else "auto"
        embeds.extend(
            parse_embed_text(
                source.read_text(encoding="utf-8"),
                source=str(source),
                placement=placement,
            )
        )
    return tuple(embeds)


def parse_embed_text(
    markdown: str, *, source: str, placement: str = "auto"
) -> tuple[EmbedOccurrence, ...]:
    """Parse active image placements with original source line diagnostics."""
    if placement != "auto" and placement not in FIGURE_PLACEMENTS:
        raise ValueError(f"unknown figure placement {placement!r}")
    embeds = []
    masked = mask_literals(markdown)
    for match in _EMBED_RE.finditer(masked):
        # Caption code is blanked before delimiter recognition; returned paths
        # and attributes still come from the exact authored source offsets.
        image_path = markdown[slice(*match.span(1))]
        attributes = "" if match.group(2) is None else markdown[slice(*match.span(2))]
        label_match = _LABEL_ATTR_RE.search(attributes)
        label = "" if label_match is None else label_match.group(1)
        width = _WIDTH_ATTR_RE.search(attributes)
        embeds.append(
            EmbedOccurrence(
                source,
                markdown.count("\n", 0, match.start()) + 1,
                image_path,
                label,
                1.0 if width is None else float(width.group(1)) / 100,
                placement,
            )
        )
    return tuple(embeds)


def _declared_font_sizes(root: ET.Element) -> list[float]:
    """Inventory real XML attributes and literal CSS declarations only."""
    sizes: list[float] = []
    for element in root.iter():
        attribute = element.get("font-size")
        if attribute is not None:
            match = _FONT_SIZE_RE.fullmatch(attribute.strip())
            if match is not None:
                sizes.append(float(match.group(1)))
        css_sources = []
        if element.get("style"):
            css_sources.append(element.get("style", ""))
        if element.tag.rsplit("}", 1)[-1] == "style":
            css_sources.append("".join(element.itertext()))
        for css in css_sources:
            active = _CSS_LITERALS_RE.sub(lambda match: " " * len(match.group()), css)
            sizes.extend(float(value) for value in _CSS_FONT_SIZE_RE.findall(active))
    return sizes


def measure_plate(
    svg_path: Path,
    label: str,
    filename: str,
    width_fraction: float,
    geometry: PageGeometry,
    height_fraction: float,
    *,
    source: str = "",
    source_line: int = 0,
    surface: str = "standalone",
) -> FigureLegibility:
    """Project the smallest explicit numeric font declaration onto the page.

    SVG attributes may use unitless user units or px; literal CSS sizes use px.
    This is a conservative declaration inventory, not computed-style or native
    font measurement. Actual SVG/raster ownership and visual review stay separate.
    """
    body = svg_path.read_text(encoding="utf-8")
    try:
        root = ET.fromstring(body)
    except ET.ParseError as error:
        raise ValueError(f"{svg_path} is not a well-formed SVG document") from error
    dimensions = (root.get("width", ""), root.get("height", ""))
    if root.tag.rsplit("}", 1)[-1] != "svg" or not all(
        _SVG_NUMBER_RE.fullmatch(value) for value in dimensions
    ):
        raise ValueError(f"{svg_path} declares no numeric canvas width and height")
    canvas_width, canvas_height = (float(value) for value in dimensions)
    sizes = _declared_font_sizes(root)
    if not sizes:
        raise ValueError(
            f"{svg_path} declares no supported explicit font size, so its "
            "legibility cannot be measured; a missing measurement is not a pass"
        )
    by_width = width_fraction * geometry.text_width_pt
    by_height = (
        height_fraction * geometry.text_height_pt * (canvas_width / canvas_height)
    )
    rendered_width_pt = min(by_width, by_height)
    return FigureLegibility(
        label=label,
        filename=filename,
        canvas_width=canvas_width,
        canvas_height=canvas_height,
        min_font_units=min(sizes),
        width_fraction=width_fraction,
        rendered_width_pt=rendered_width_pt,
        height_bound=by_height < by_width,
        rendered_min_pt=min(sizes) * rendered_width_pt / canvas_width,
        source=source,
        source_line=source_line,
        surface=surface,
    )


def _resolve_placement(occurrence: EmbedOccurrence, frontmatter: frozenset[str]) -> str:
    """Resolve an explicit or inferred placement class for one occurrence."""
    if occurrence.placement in FIGURE_PLACEMENTS:
        return occurrence.placement
    if occurrence.placement != "auto":
        raise ValueError(f"unknown figure placement {occurrence.placement!r}")
    if occurrence.label == COVER_IMAGE_LABEL or occurrence.label.endswith("-cover"):
        return "cover"
    if Path(occurrence.source).name in frontmatter:
        return "front_matter"
    return "body"


def measure_surface(
    occurrences: tuple[EmbedOccurrence, ...],
    *,
    config_text: str,
    svg_sources: Mapping[str, Path],
    surface: str,
) -> tuple[FigureLegibility, ...]:
    """Measure an explicit standalone or compiled placement surface.

    A compiled caller supplies its generated config, every planned placement
    (including covers), and exact image destination -> original SVG mappings.
    This works before assembly writes; a copied PNG alone cannot establish SVG
    correspondence. The caller owns that correspondence. No PDF is inspected.
    Frontmatter and cover placements use their own height caps.
    """
    if surface not in {"standalone", "compiled"}:
        raise ValueError("surface must be 'standalone' or 'compiled'")
    if not occurrences:
        raise ValueError(
            "no figure embed was found; an empty legibility scan is refused"
        )
    geometry = parse_page_geometry(config_text)
    fractions = parse_height_fractions(config_text)
    frontmatter = parse_frontmatter_names(config_text)
    by_placement = {
        "body": fractions.figure,
        "front_matter": fractions.front_matter,
        "cover": fractions.cover,
    }
    measured = []
    for item in occurrences:
        svg_path = svg_sources.get(item.image_path)
        if svg_path is None or not svg_path.is_file():
            raise FileNotFoundError(
                f"{item.source}:{item.line}: {item.label} embeds {item.image_path} "
                "but its source SVG is missing; rebuild or retain the source SVG"
            )
        placement = _resolve_placement(item, frontmatter)
        measured.append(
            measure_plate(
                svg_path,
                item.label,
                item.filename,
                item.width_fraction,
                geometry,
                by_placement[placement],
                source=item.source,
                source_line=item.line,
                surface=surface,
            )
        )
    return tuple(measured)


def measure_project(project_root: Path) -> tuple[FigureLegibility, ...]:
    """Measure standalone source placements only, never output/manuscript.

    This does not qualify a compiled volume. Use measure_surface with the
    assembly plan's placements, source SVGs and generated carrier config.
    """
    manuscript = project_root / "docs" / "manuscript"
    if not manuscript.is_dir():
        manuscript = project_root / "manuscript"
    config_path = manuscript / "config.yaml"
    config_text = config_path.read_text(encoding="utf-8")
    occurrences = list(
        parse_embeds(manuscript, frontmatter=parse_frontmatter_names(config_text))
    )
    cover = _cover_image_declaration(config_text)
    if cover is not None:
        image_path, line = cover
        occurrences.insert(
            0,
            EmbedOccurrence(
                str(config_path),
                line,
                image_path,
                COVER_IMAGE_LABEL,
                COVER_WIDTH_FRACTION,
                "cover",
            ),
        )
    svg_sources = {
        item.image_path: (Path(item.source).parent / item.image_path).with_suffix(
            ".svg"
        )
        for item in occurrences
    }
    if cover is not None:
        image_path, _ = cover
        svg_sources[image_path] = _cover_svg_source(manuscript, image_path)
    return measure_surface(
        tuple(occurrences),
        config_text=config_text,
        svg_sources=svg_sources,
        surface="standalone",
    )


def illegible(measured: tuple[FigureLegibility, ...]) -> tuple[FigureLegibility, ...]:
    """Return every plate whose smallest label lands below the floor."""
    return tuple(item for item in measured if not item.legible)


__all__ = [
    "COVER_IMAGE_LABEL",
    "COVER_WIDTH_FRACTION",
    "DEFAULT_COVER_HEIGHT_FRACTION",
    "DEFAULT_FIGURE_HEIGHT_FRACTION",
    "DEFAULT_FRONT_MATTER_FIGURE_HEIGHT_FRACTION",
    "MIN_LEGIBLE_PT",
    "PAPER_HEIGHT_IN",
    "PAPER_WIDTH_IN",
    "TEX_PT_PER_INCH",
    "EmbedOccurrence",
    "FigureLegibility",
    "HeightFractions",
    "PageGeometry",
    "illegible",
    "measure_plate",
    "measure_project",
    "measure_surface",
    "parse_cover_image",
    "parse_embeds",
    "parse_embed_text",
    "parse_frontmatter_names",
    "parse_height_fraction",
    "parse_height_fractions",
    "parse_page_geometry",
]
