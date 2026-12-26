"""The rendered-legibility gate: does the smallest label survive the page?

``canvas.MIN_TEXT_UNITS`` stops a label being authored too small in canvas
units. That is not the same question as whether the label is readable, because a
canvas unit is not a unit the page has: the same 18-unit label is comfortable on
a plate embedded at full text width and unreadable on one the renderer has
squeezed into half a column. Until this module existed, nothing in the tree
measured the second question, and the plates were landing at 4.27pt — below the
6.0pt floor the sibling line projects hold their figures to.

Three things are checked here.

**The derivation is right.** The identity that converts canvas units to page
points is exercised on inputs whose answer can be computed by hand, including
the case where the height cap binds before the declared width and shrinks the
whole plate.

**The shipped plates clear the floor.** Measured from the SVGs in
``output/figures`` and the widths the manuscript actually declares, not from a
number typed into prose.

**The gate can fail.** The load-bearing test is the planted one: an SVG whose
smallest label is below the floor must be reported illegible. A gate that has
only ever seen good input is compatible with one that returns ``True``
unconditionally, and this project's own documentation calls that out as the
most common way a check stops being a check.

The measurement reads files. No patching library is used anywhere: the planted
cases are real SVG and real config text written to a real temporary directory.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from line_set.figures import canvas, legibility
from line_set.figures.legibility import (
    MIN_LEGIBLE_PT,
    EmbedOccurrence,
    PageGeometry,
    illegible,
    measure_plate,
    measure_project,
    measure_surface,
    parse_cover_image,
    parse_embeds,
    parse_frontmatter_names,
    parse_height_fraction,
    parse_height_fractions,
    parse_page_geometry,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]

#: A plate whose smallest label sits exactly at the shipped canvas floor.
_SVG_TEMPLATE = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
    'viewBox="0 0 {width} {height}">'
    '<text x="10" y="10" font-family="Arial, sans-serif" font-size="{small}px" '
    'font-weight="400" fill="#000" text-anchor="start">small</text>'
    '<text x="10" y="40" font-family="Arial, sans-serif" font-size="40px" '
    'font-weight="700" fill="#000" text-anchor="start">large</text>'
    "</svg>"
)

_CONFIG = """paper:
  title: "Planted"

rendering:
  figure_height_fraction: {fraction}

metadata:
  geometry: "left=0.42in,right=0.42in,top=0.55in,bottom=0.55in"
"""


def _plant(
    root: Path,
    *,
    small: int,
    width: int,
    height: int,
    fraction: float,
    embed_width: str,
) -> Path:
    """Write a whole minimal project: config, one embed, one SVG."""
    manuscript = root / "manuscript"
    manuscript.mkdir(parents=True, exist_ok=True)
    (manuscript / "config.yaml").write_text(
        _CONFIG.format(fraction=fraction), encoding="utf-8"
    )
    (manuscript / "01_body.md").write_text(
        f"![A planted plate.](../output/figures/planted.png)"
        f"{{#fig:planted{embed_width}}}\n",
        encoding="utf-8",
    )
    figures = root / "output" / "figures"
    figures.mkdir(parents=True, exist_ok=True)
    (figures / "planted.svg").write_text(
        _SVG_TEMPLATE.format(width=width, height=height, small=small),
        encoding="utf-8",
    )
    return root


# ------------------------------------------------------- the derivation


def test_the_page_geometry_is_derived_from_the_declared_margins() -> None:
    geometry = parse_page_geometry(_CONFIG.format(fraction=0.92))
    # 8.5in - 0.84in of margin, and 11in - 1.10in, both in TeX points.
    assert geometry.text_width_pt == pytest.approx(7.66 * 72.27)
    assert geometry.text_height_pt == pytest.approx(9.90 * 72.27)


def test_a_config_with_no_geometry_is_refused_rather_than_defaulted() -> None:
    """Guessing the margins would produce a number that looks derived."""
    with pytest.raises(ValueError) as error:
        parse_page_geometry('paper:\n  title: "no geometry here"\n')
    assert "geometry" in str(error.value)


def test_a_geometry_missing_a_margin_is_refused() -> None:
    with pytest.raises(ValueError) as error:
        parse_page_geometry('metadata:\n  geometry: "left=0.5in,top=0.5in"\n')
    assert "right" in str(error.value)


def test_an_undeclared_height_fraction_falls_back_to_the_template_default() -> None:
    """The cap is injected into the generated LaTeX, so its default matters."""
    assert parse_height_fraction("rendering:\n  formats:\n    pdf: true\n") == (
        legibility.DEFAULT_FIGURE_HEIGHT_FRACTION
    )
    assert parse_height_fraction(_CONFIG.format(fraction=0.92)) == 0.92


def test_all_three_height_fractions_are_parsed_with_template_defaults() -> None:
    configured = _CONFIG.format(fraction=0.92).replace(
        "metadata:",
        "  front_matter_figure_height_fraction: 0.25\n"
        "  cover_height_fraction: 0.30\nmetadata:",
    )
    fractions = parse_height_fractions(configured)
    assert (fractions.figure, fractions.front_matter, fractions.cover) == (
        0.92,
        0.25,
        0.30,
    )
    defaults = parse_height_fractions("rendering:\n  formats:\n    pdf: true\n")
    assert (defaults.figure, defaults.front_matter, defaults.cover) == (
        legibility.DEFAULT_FIGURE_HEIGHT_FRACTION,
        legibility.DEFAULT_FRONT_MATTER_FIGURE_HEIGHT_FRACTION,
        legibility.DEFAULT_COVER_HEIGHT_FRACTION,
    )


def test_frontmatter_names_and_cover_image_are_read_from_the_paper_block() -> None:
    config = _CONFIG.format(fraction=0.92).replace(
        '  title: "Planted"\n',
        '  title: "Planted"\n'
        '  frontmatter: ["00_front.md"]\n'
        "  cover:\n"
        '    image: "../output/figures/cover.svg"\n',
    )
    assert parse_frontmatter_names(config) == frozenset({"00_front.md"})
    assert parse_cover_image(config) == "../output/figures/cover.svg"


def test_parse_embeds_skips_operational_markdown_files(tmp_path: Path) -> None:
    """Operational pages are never treated as manuscript placements."""
    manuscript = tmp_path / "manuscript"
    manuscript.mkdir()
    embed = "![Operational](../output/figures/plate.png){#fig:op}\n"
    for name in (
        "AGENTS.md",
        "MANUSCRIPT_STATUS.md",
        "README.md",
        "SYNTAX.md",
        "preamble.md",
    ):
        (manuscript / name).write_text(embed, encoding="utf-8")
    (manuscript / "01_body.md").write_text(
        "![Body](../output/figures/plate.png){#fig:body}\n", encoding="utf-8"
    )
    items = parse_embeds(manuscript)
    assert [(item.label, Path(item.source).name) for item in items] == [
        ("fig:body", "01_body.md")
    ]


def test_configured_cover_scalar_uses_shared_yaml_quote_decoding() -> None:
    """Quoted YAML escapes decode the same way the omnibus reader decodes them."""
    cases = [
        (
            '"../output/figures/cover \\"quoted\\".svg"',
            '../output/figures/cover "quoted".svg',
        ),
        ("'../output/figures/it''s.svg'", "../output/figures/it's.svg"),
        (
            r'"../output/figures/\u0063over.svg"',
            "../output/figures/cover.svg",
        ),
    ]
    for raw, expected in cases:
        config = _CONFIG.format(fraction=0.92).replace(
            '  title: "Planted"\n',
            f'  title: "Planted"\n  cover:\n    image: {raw}\n',
        )
        assert parse_cover_image(config) == expected


def test_configured_cover_scalar_refuses_unsupported_yaml_nodes() -> None:
    config = _CONFIG.format(fraction=0.92).replace(
        '  title: "Planted"\n',
        '  title: "Planted"\n  cover:\n    image: |\n',
    )
    with pytest.raises(ValueError, match="unsupported"):
        parse_cover_image(config)


def test_measure_project_prefers_config_first_manuscript_selection(
    tmp_path: Path,
) -> None:
    """A config-less docs tree cannot shadow the configured root manuscript."""
    root = _plant(
        tmp_path, small=18, width=1600, height=1000, fraction=0.92, embed_width=""
    )
    stray = root / "docs" / "manuscript"
    stray.mkdir(parents=True)
    (stray / "01_stray.md").write_text(
        "![Stray](../../output/figures/missing.png){#fig:stray}\n", encoding="utf-8"
    )
    (measured,) = measure_project(root)
    assert measured.label == "fig:planted"


def test_measure_project_prefers_docs_config_when_both_configs_exist(
    tmp_path: Path,
) -> None:
    root = _plant(
        tmp_path, small=18, width=1600, height=1000, fraction=0.92, embed_width=""
    )
    docs = root / "docs" / "manuscript"
    docs.mkdir(parents=True)
    (docs / "config.yaml").write_text(_CONFIG.format(fraction=0.92), encoding="utf-8")
    (docs / "01_docs.md").write_text(
        "![Docs](../../output/figures/planted.png){#fig:docs}\n", encoding="utf-8"
    )
    (measured,) = measure_project(root)
    assert measured.label == "fig:docs"


def test_an_embed_with_no_width_attribute_takes_the_full_text_width(
    tmp_path: Path,
) -> None:
    _plant(tmp_path, small=18, width=1600, height=1000, fraction=0.92, embed_width="")
    (item,) = parse_embeds(tmp_path / "manuscript")
    assert (item.filename, item.label, item.width_fraction) == (
        "planted.png",
        "fig:planted",
        1.0,
    )


def test_a_width_attribute_is_read_as_a_fraction(tmp_path: Path) -> None:
    _plant(
        tmp_path,
        small=18,
        width=1600,
        height=1000,
        fraction=0.92,
        embed_width=" width=95%",
    )
    (item,) = parse_embeds(tmp_path / "manuscript")
    assert (item.filename, item.label, item.width_fraction) == (
        "planted.png",
        "fig:planted",
        0.95,
    )


def test_the_rendered_point_size_is_the_declared_width_ratio(tmp_path: Path) -> None:
    """The whole identity, on numbers that can be checked by hand."""
    root = _plant(
        tmp_path, small=18, width=1600, height=1000, fraction=0.92, embed_width=""
    )
    (measured,) = measure_project(root)
    text_width = 7.66 * 72.27
    assert measured.rendered_width_pt == pytest.approx(text_width)
    assert measured.height_bound is False
    assert measured.rendered_min_pt == pytest.approx(18 * text_width / 1600)
    assert measured.legible


def test_a_tall_plate_is_bound_by_the_height_cap_and_shrinks(tmp_path: Path) -> None:
    """The failure this module exists to catch: nothing in the SVG shows it."""
    root = _plant(
        tmp_path, small=18, width=1600, height=4000, fraction=0.92, embed_width=""
    )
    (measured,) = measure_project(root)
    text_height = 9.90 * 72.27
    assert measured.height_bound is True
    assert measured.rendered_width_pt == pytest.approx(0.92 * text_height * 1600 / 4000)
    assert measured.rendered_min_pt < MIN_LEGIBLE_PT
    assert not measured.legible


# ------------------------------------------------------- proof of detection


def test_a_plate_below_the_floor_is_reported_illegible(tmp_path: Path) -> None:
    """The load-bearing direction. A gate that cannot fail is not a gate.

    Twelve canvas units at full text width lands at about 4.15pt, which is the
    order of size the shipped plates were at before the floor was raised.
    """
    root = _plant(
        tmp_path, small=12, width=1600, height=1000, fraction=0.92, embed_width=""
    )
    measured = measure_project(root)
    failing = illegible(measured)
    assert [item.label for item in failing] == ["fig:planted"]
    assert failing[0].rendered_min_pt < MIN_LEGIBLE_PT
    assert failing[0].rendered_min_pt == pytest.approx(12 * 7.66 * 72.27 / 1600)


def test_the_same_plate_one_unit_larger_passes(tmp_path: Path) -> None:
    """Bracketing the floor, so the check is not simply always failing."""
    root = _plant(
        tmp_path, small=18, width=1600, height=1000, fraction=0.92, embed_width=""
    )
    assert illegible(measure_project(root)) == ()


def test_a_planted_frontmatter_fraction_flags_a_frontmatter_plate_but_not_body(
    tmp_path: Path,
) -> None:
    """Frontmatter pages use their own cap, and 0.25 really shrinks them."""
    root = _plant(
        tmp_path, small=18, width=1600, height=1900, fraction=0.92, embed_width=""
    )
    manuscript = root / "manuscript"
    (manuscript / "00_front.md").write_text(
        "![Front](../output/figures/planted.png){#fig:front}\n", encoding="utf-8"
    )
    config = (
        _CONFIG.format(fraction=0.92)
        .replace(
            '  title: "Planted"\n',
            '  title: "Planted"\n  frontmatter: ["00_front.md"]\n',
        )
        .replace(
            "metadata:",
            "  front_matter_figure_height_fraction: 0.25\nmetadata:",
        )
    )
    (manuscript / "config.yaml").write_text(config, encoding="utf-8")
    by_label = {item.label: item for item in measure_project(root)}
    assert by_label["fig:front"].height_bound
    assert not by_label["fig:front"].legible
    assert not by_label["fig:planted"].height_bound
    assert by_label["fig:planted"].legible


def test_a_planted_cover_fraction_measures_and_flags_the_configured_cover(
    tmp_path: Path,
) -> None:
    """The cover is a real placement and uses cover_height_fraction."""
    root = _plant(
        tmp_path, small=18, width=1600, height=1900, fraction=0.92, embed_width=""
    )
    manuscript = root / "manuscript"
    cover = root / "output" / "figures" / "cover.svg"
    cover.write_text(
        _SVG_TEMPLATE.format(width=1600, height=1900, small=18), encoding="utf-8"
    )
    config = (
        _CONFIG.format(fraction=0.92)
        .replace(
            '  title: "Planted"\n',
            '  title: "Planted"\n  cover:\n    image: "../output/figures/cover.svg"\n',
        )
        .replace(
            "metadata:",
            "  cover_height_fraction: 0.25\nmetadata:",
        )
    )
    (manuscript / "config.yaml").write_text(config, encoding="utf-8")
    measured = measure_project(root)
    by_label = {item.label: item for item in measured}
    assert by_label["fig:cover-plate"].filename == "cover.svg"
    assert by_label["fig:cover-plate"].width_fraction == 0.98
    assert by_label["fig:cover-plate"].height_bound
    assert not by_label["fig:cover-plate"].legible
    assert by_label["fig:planted"].legible
    assert len(measured) == 2


def test_a_narrow_embed_of_a_legible_plate_becomes_illegible(tmp_path: Path) -> None:
    """The embed width is part of the measurement, not a constant."""
    root = _plant(
        tmp_path,
        small=18,
        width=1600,
        height=1000,
        fraction=0.92,
        embed_width=" width=50%",
    )
    (measured,) = measure_project(root)
    assert measured.width_fraction == 0.5
    assert not measured.legible


# ------------------------------------------------------- empty and missing


def test_a_project_with_no_embed_fails_rather_than_passing_vacuously(
    tmp_path: Path,
) -> None:
    """A floor over zero plates is green for the uninteresting reason."""
    manuscript = tmp_path / "manuscript"
    manuscript.mkdir(parents=True)
    (manuscript / "config.yaml").write_text(
        _CONFIG.format(fraction=0.92), encoding="utf-8"
    )
    (manuscript / "01_body.md").write_text("No figure here.\n", encoding="utf-8")
    with pytest.raises(ValueError) as error:
        measure_project(tmp_path)
    assert "no figure embed" in str(error.value)


def test_an_embed_whose_plate_is_missing_is_an_error_not_a_skip(
    tmp_path: Path,
) -> None:
    root = _plant(
        tmp_path, small=18, width=1600, height=1000, fraction=0.92, embed_width=""
    )
    (root / "output" / "figures" / "planted.svg").unlink()
    with pytest.raises(FileNotFoundError) as error:
        measure_project(root)
    assert "fig:planted" in str(error.value)


def test_a_plate_with_no_text_cannot_report_a_legible_minimum(tmp_path: Path) -> None:
    svg = tmp_path / "blank.svg"
    svg.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100" '
        'viewBox="0 0 100 100"><rect x="0" y="0" width="10" height="10"/></svg>',
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        measure_plate(
            svg,
            "fig:blank",
            "blank.png",
            1.0,
            PageGeometry(text_width_pt=553.6, text_height_pt=715.5),
            0.92,
        )


def test_an_svg_with_no_declared_canvas_size_is_refused(tmp_path: Path) -> None:
    svg = tmp_path / "sizeless.svg"
    svg.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg"><text>x</text></svg>', encoding="utf-8"
    )
    with pytest.raises(ValueError) as error:
        measure_plate(
            svg,
            "fig:sizeless",
            "sizeless.png",
            1.0,
            PageGeometry(text_width_pt=553.6, text_height_pt=715.5),
            0.92,
        )
    assert "canvas width" in str(error.value)


# ------------------------------------------------------- the shipped plates


@pytest.mark.skipif(
    shutil.which("rsvg-convert") is None
    and not (PROJECT_ROOT / "output" / "figures").exists(),
    reason="no built figures and no rasterizer to build them with",
)
def test_every_shipped_plate_clears_the_rendered_floor() -> None:
    """The measurement that matters, over the plates this paper embeds."""
    measured = measure_project(PROJECT_ROOT)
    assert measured, "the scan found no plate; the floor check would be vacuous"
    failing = [
        f"{item.label} {item.rendered_min_pt:.4f}pt" for item in illegible(measured)
    ]
    assert not failing, failing
    assert len(measured) == len(parse_embeds(PROJECT_ROOT / "docs" / "manuscript")) + 1
    assert any(item.label == "fig:cover-plate" for item in measured)


def test_the_canvas_floor_is_chosen_so_a_full_width_embed_clears_the_page_floor() -> (
    None
):
    """The two floors are related, and the relation is arithmetic, not hope."""
    geometry = parse_page_geometry(
        (PROJECT_ROOT / "docs" / "manuscript" / "config.yaml").read_text(
            encoding="utf-8"
        )
    )
    at_full_width = canvas.MIN_TEXT_UNITS * geometry.text_width_pt / canvas.WIDTH
    assert at_full_width >= MIN_LEGIBLE_PT, at_full_width
    # And one unit lower would not clear it, so the canvas floor is not simply
    # set far above what the page needs.
    assert (canvas.MIN_TEXT_UNITS - 1) * geometry.text_width_pt / canvas.WIDTH < (
        MIN_LEGIBLE_PT
    )


@pytest.mark.parametrize("widths", [(10, 100), (100, 10), (100, 100)])
def test_repeated_image_placements_are_measured_independently(
    tmp_path: Path,
    widths: tuple[int, int],
) -> None:
    _plant(tmp_path, small=18, width=1600, height=1000, fraction=0.92, embed_width="")
    source = tmp_path / "manuscript" / "01_body.md"
    source.write_text(
        "\n".join(
            f"![Placement](../output/figures/planted.png){{#fig:placement-{index} width={width}%}}"
            for index, width in enumerate(widths)
        ),
        encoding="utf-8",
    )
    measured = measure_project(tmp_path)
    assert [item.width_fraction for item in measured] == [
        width / 100 for width in widths
    ]
    assert [item.source_line for item in measured] == [1, 2]
    assert all(
        item.source == str(source) and item.surface == "standalone" for item in measured
    )
    assert [item.label for item in illegible(measured)] == [
        f"fig:placement-{index}" for index, width in enumerate(widths) if width == 10
    ]


def test_compiled_measurement_uses_explicit_carrier_geometry_and_exact_svg_mapping(
    tmp_path: Path,
) -> None:
    _plant(tmp_path, small=18, width=1600, height=1000, fraction=0.92, embed_width="")
    svg = tmp_path / "output" / "figures" / "planted.svg"
    occurrences = (
        EmbedOccurrence("volume/part.md", 8, "figures/native.png", "fig:native", 1.0),
        EmbedOccurrence("volume/cover.md", 3, "figures/cover.png", "fig:cover", 0.7),
    )
    wide = _CONFIG.format(fraction=0.92)
    narrow = wide.replace("left=0.42in,right=0.42in", "left=2.0in,right=2.0in")
    mapping = {item.image_path: svg for item in occurrences}
    wider = measure_surface(
        occurrences, config_text=wide, svg_sources=mapping, surface="compiled"
    )
    narrower = measure_surface(
        occurrences, config_text=narrow, svg_sources=mapping, surface="compiled"
    )
    assert all(item.surface == "compiled" for item in wider)
    assert all(a.rendered_min_pt > b.rendered_min_pt for a, b in zip(wider, narrower))
    assert narrower[0].rendered_min_pt < MIN_LEGIBLE_PT <= wider[0].rendered_min_pt
    assert measure_project(tmp_path)[0].surface == "standalone"
    with pytest.raises(FileNotFoundError):
        measure_surface(
            occurrences,
            config_text=wide,
            svg_sources={occurrences[0].image_path: svg},
            surface="compiled",
        )


def test_legibility_ignores_literal_image_examples_but_keeps_original_offsets(
    tmp_path: Path,
) -> None:
    manuscript = tmp_path / "manuscript"
    manuscript.mkdir()
    literal = "![Example](plate.png){#fig:example width=1%}"
    body = (
        f"```markdown\n{literal}\n```\n\n"
        f"`{literal}`\n\n    {literal}\n\n"
        "![Real](plate.png){#fig:real width=100%}\n"
    )
    (manuscript / "part.md").write_text(body, encoding="utf-8")
    (item,) = parse_embeds(manuscript)
    assert item.label == "fig:real"
    assert item.line == body[: body.index("![Real]")].count("\n") + 1


def test_actual_alt_text_code_and_distinct_paths_with_one_basename_are_measured(
    tmp_path: Path,
) -> None:
    _plant(tmp_path, small=18, width=1600, height=1000, fraction=0.92, embed_width="")
    second = tmp_path / "other" / "planted.svg"
    second.parent.mkdir()
    second.write_text(
        _SVG_TEMPLATE.format(width=1600, height=1000, small=36), encoding="utf-8"
    )
    source = tmp_path / "manuscript" / "01_body.md"
    source.write_text(
        "![A `code` label](../output/figures/planted.png){#fig:First_label width=100%}\n"
        "![A second image](../other/planted.png){width=100%}\n",
        encoding="utf-8",
    )
    first, other = measure_project(tmp_path)
    assert first.filename == other.filename == "planted.png"
    assert first.label == "fig:First_label"
    assert other.label == ""
    assert other.min_font_units == 2 * first.min_font_units


def test_literal_bracket_caption_cannot_hide_an_illegible_repeated_placement(
    tmp_path: Path,
) -> None:
    _plant(tmp_path, small=18, width=1600, height=1000, fraction=0.92, embed_width="")
    (tmp_path / "manuscript" / "01_body.md").write_text(
        "![Wide](../output/figures/planted.png){#fig:wide width=100%}\n"
        "![Use `a[b]`](../output/figures/planted.png){#fig:narrow width=10%}\n",
        encoding="utf-8",
    )
    measured = measure_project(tmp_path)
    assert [(item.label, item.source_line) for item in measured] == [
        ("fig:wide", 1),
        ("fig:narrow", 2),
    ]
    assert [item.label for item in illegible(measured)] == ["fig:narrow"]


def test_commented_height_cap_cannot_turn_a_floor_failure_into_a_pass(
    tmp_path: Path,
) -> None:
    _plant(tmp_path, small=18, width=1600, height=1000, fraction=0.25, embed_width="")
    config = tmp_path / "manuscript" / "config.yaml"
    config.write_text(
        _CONFIG.format(fraction=0.25).replace(
            "figure_height_fraction: 0.25",
            "figure_height_fraction: 0.25 # deliberate cap",
        ),
        encoding="utf-8",
    )
    (measured,) = measure_project(tmp_path)
    assert measured.height_bound
    assert measured.rendered_min_pt < MIN_LEGIBLE_PT
    assert not measured.legible


def test_commented_geometry_is_not_a_declared_margin() -> None:
    config = (
        '# geometry: "left=0in,right=0in,top=0in,bottom=0in"\n'
        'metadata:\n  geometry: "left=1in,right=1in,top=1in,bottom=1in"\n'
    )
    geometry = parse_page_geometry(config)
    assert geometry.text_width_pt == pytest.approx(6.5 * 72.27)
    assert geometry.text_height_pt == pytest.approx(9.0 * 72.27)


@pytest.mark.parametrize(
    "extra",
    [
        '<!-- font-size="1px" -->',
        '<text data-font-size="1px">font-size: 1px example</text>',
        "<style>/* font-size: 1px; */ text { font-size: 18px; }</style>",
        "<text style='content: \";font-size: 1px;\";font-size: 18px;'>Text</text>",
    ],
)
def test_only_actual_svg_font_declarations_enter_the_inventory(
    tmp_path: Path, extra: str
) -> None:
    path = tmp_path / "plate.svg"
    path.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="1000">'
        + extra
        + '<text font-size="18px">Readable</text></svg>',
        encoding="utf-8",
    )
    measured = measure_plate(
        path, "fig:p", "p.png", 1.0, PageGeometry(560.0, 720.0), 0.92
    )
    assert measured.min_font_units == 18
    assert measured.legible


def test_comment_only_font_mentions_are_missing_measurement_not_a_pass(
    tmp_path: Path,
) -> None:
    path = tmp_path / "plate.svg"
    path.write_text(
        '<svg width="1600" height="1000"><!-- font-size="18px" -->'
        "<text>No declared size</text></svg>",
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        measure_plate(path, "fig:p", "p.png", 1.0, PageGeometry(560.0, 720.0), 0.92)


def test_malformed_svg_is_not_a_supported_measurement(tmp_path: Path) -> None:
    path = tmp_path / "plate.svg"
    path.write_text(
        '<svg width="1600" height="1000"><text font-size="18px"></svg>',
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        measure_plate(path, "fig:p", "p.png", 1.0, PageGeometry(560.0, 720.0), 0.92)
