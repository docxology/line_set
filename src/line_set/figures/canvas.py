"""SVG primitives for the Line Set plates. No plate meaning lives here.

Every primitive is deterministic by construction. Coordinates are formatted to
one decimal place, so the small floating-point differences a trigonometric
polygon can carry never reach the file; no primitive consults a clock, a
random source, or the environment; and nothing here measures rendered text, so
the same call always emits the same bytes.

:func:`text` refuses to draw below :data:`MIN_TEXT_UNITS`. Raising rather than
quietly clamping keeps the floor structural: a label cannot be added at an
unreadable size and then pass because the primitive rewrote it.

The floor is stated in canvas units relative to :data:`WIDTH`, which is not the
unit a reader cares about. What a canvas unit becomes in printed points depends
on the width the manuscript declares for the embed and on the page geometry, and
:mod:`line_set.figures.legibility` derives that number rather than assuming it.
:data:`MIN_TEXT_UNITS` is chosen so that the smallest label clears
:data:`line_set.figures.legibility.MIN_LEGIBLE_PT` at the widths this
manuscript actually embeds; a canvas floor alone would be a unit the page never
sees, so both gates run and the rendered one is the binding one.
"""

from __future__ import annotations

import math

from .palette import CARD, INK, MUTED, PAPER, RULE

#: The design width, in canvas units, shared by every Line Set plate.
WIDTH = 1600

#: The left and right margin, in canvas units.
MARGIN = 110

#: The right edge available to plate content.
CONTENT_RIGHT = WIDTH - MARGIN

#: The smallest font size, in canvas units, any label may use.
#:
#: Kept at the minimal integer that clears the rendered-point floor when the
#: plate is embedded at full text width, so it is a floor rather than a
#: gratuitous margin. Re-derived against the manuscript's declared geometry
#: (``0.33in`` side margins -> a 566.6pt text block): ``17 * 566.597 / 1600
#: = 6.02pt`` against a floor of 6.0, and one unit lower would not clear it.
#: Lowering the floor, widening the canvas, or changing the page geometry all
#: move this number, so re-derive it (and the tightness check in
#: ``tests/test_figure_legibility.py``) in the same patch rather than editing
#: one in isolation.
MIN_TEXT_UNITS = 17

#: Header baselines, so every plate opens the same way.
KICKER_Y = 88
TITLE_Y = 137
SUBTITLE_Y = 176
NOTE_Y = 208
CONTENT_TOP = 250

_POLYGON_SIDES: dict[str, int] = {
    "triangle": 3,
    "diamond": 4,
    "pentagon": 5,
    "hexagon": 6,
}

#: Normalized outlines supplement the regular polygons without color-only cues.
_MARKER_POINTS: dict[str, tuple[tuple[float, float], ...]] = {
    "star": (
        (0, -1),
        (0.23, -0.31),
        (0.95, -0.31),
        (0.38, 0.12),
        (0.59, 0.81),
        (0, 0.39),
        (-0.59, 0.81),
        (-0.38, 0.12),
        (-0.95, -0.31),
        (-0.23, -0.31),
    ),
    "cross": (
        (-0.3, -1),
        (0.3, -1),
        (0.3, -0.3),
        (1, -0.3),
        (1, 0.3),
        (0.3, 0.3),
        (0.3, 1),
        (-0.3, 1),
        (-0.3, 0.3),
        (-1, 0.3),
        (-1, -0.3),
        (-0.3, -0.3),
    ),
    "bar": ((-1, -0.3), (1, -0.3), (1, 0.3), (-1, 0.3)),
    "chevron": (
        (-1, -0.75),
        (0, -0.15),
        (1, -0.75),
        (1, 0.15),
        (0, 0.75),
        (-1, 0.15),
    ),
    "shield": ((-0.85, -1), (0.85, -1), (0.85, 0.2), (0, 1), (-0.85, 0.2)),
    "hourglass": (
        (-1, -1),
        (1, -1),
        (0.35, 0),
        (1, 1),
        (-1, 1),
        (-0.35, 0),
    ),
}


def _n(value: float) -> str:
    """Format one coordinate; fixed precision keeps output byte-stable."""
    return f"{float(value):.1f}"


def escape_text(value: str) -> str:
    """Escape text placed between SVG tags."""
    return (
        str(value)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def text(
    x: float,
    y: float,
    value: str,
    size: int,
    fill: str = INK,
    weight: str = "400",
    anchor: str = "start",
    *,
    family: str = "Arial, sans-serif",
) -> str:
    """Return one text run, refusing any size below the legibility floor."""
    if size < MIN_TEXT_UNITS:
        raise ValueError(
            f"figure text size {size} is below the legibility floor "
            f"MIN_TEXT_UNITS={MIN_TEXT_UNITS} (value: {value!r})"
        )
    return (
        f'<text x="{_n(x)}" y="{_n(y)}" font-family="{escape_text(family)}" '
        f'font-size="{size}px" font-weight="{weight}" fill="{fill}" '
        f'text-anchor="{anchor}">{escape_text(value)}</text>'
    )


def rect(
    x: float,
    y: float,
    width: float,
    height: float,
    fill: str = CARD,
    stroke: str = RULE,
    stroke_width: float = 1.5,
    rx: float = 0,
    dash: str = "",
) -> str:
    """Return one rectangle."""
    dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
    return (
        f'<rect x="{_n(x)}" y="{_n(y)}" width="{_n(width)}" height="{_n(height)}" '
        f'rx="{_n(rx)}" fill="{fill}" stroke="{stroke}" '
        f'stroke-width="{_n(stroke_width)}"{dash_attr}/>'
    )


def line(
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    stroke: str = RULE,
    stroke_width: float = 1.5,
    dash: str = "",
) -> str:
    """Return one straight segment."""
    dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
    return (
        f'<line x1="{_n(x1)}" y1="{_n(y1)}" x2="{_n(x2)}" y2="{_n(y2)}" '
        f'stroke="{stroke}" stroke-width="{_n(stroke_width)}"{dash_attr}/>'
    )


def path(
    d: str,
    stroke: str,
    stroke_width: float = 2,
    fill: str = "none",
    dash: str = "",
) -> str:
    """Return one path."""
    dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
    return (
        f'<path d="{d}" fill="{fill}" stroke="{stroke}" '
        f'stroke-width="{_n(stroke_width)}" stroke-linecap="round" '
        f'stroke-linejoin="round"{dash_attr}/>'
    )


def glyph(
    shape: str,
    cx: float,
    cy: float,
    r: float,
    fill: str,
    stroke: str,
    stroke_width: float = 2,
) -> str:
    """Return one marker of the named shape.

    An unknown shape raises. The shapes are how a plate stays readable without
    color, so a silent fallback to a circle would quietly merge two things the
    figure claims to distinguish.
    """
    if shape == "circle":
        return (
            f'<circle cx="{_n(cx)}" cy="{_n(cy)}" r="{_n(r)}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{_n(stroke_width)}"/>'
        )
    if shape == "square":
        side = r * 1.72
        return rect(
            cx - side / 2,
            cy - side / 2,
            side,
            side,
            fill=fill,
            stroke=stroke,
            stroke_width=stroke_width,
        )
    outline = _MARKER_POINTS.get(shape)
    if outline is not None:
        points = " ".join(f"{_n(cx + r * x)},{_n(cy + r * y)}" for x, y in outline)
    else:
        sides = _POLYGON_SIDES.get(shape)
        if sides is None:
            raise ValueError(f"unknown marker shape {shape!r}")
        points = " ".join(
            f"{_n(cx + r * math.cos(math.radians(-90 + 360 * index / sides)))},"
            f"{_n(cy + r * math.sin(math.radians(-90 + 360 * index / sides)))}"
            for index in range(sides)
        )
    return (
        f'<polygon points="{points}" fill="{fill}" stroke="{stroke}" '
        f'stroke-width="{_n(stroke_width)}"/>'
    )


def hatch_defs(pattern_id: str, stroke: str) -> str:
    """Return a diagonal hatch pattern, used to mark a row that was not read."""
    return (
        f'<defs><pattern id="{pattern_id}" width="10" height="10" '
        'patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
        f'<line x1="0" y1="0" x2="0" y2="10" stroke="{stroke}" '
        'stroke-width="3" opacity="0.35"/></pattern></defs>'
    )


def open_canvas(width: int, height: int, *, background: str = PAPER) -> list[str]:
    """Open a plate canvas on the chosen paper ground."""
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" '
        f'height="{height}" viewBox="0 0 {width} {height}">',
        f'<rect width="{width}" height="{height}" fill="{background}"/>',
    ]


def header(
    kicker: str,
    title: str,
    subtitle: str,
    note: str = "",
    accent: str = MUTED,
) -> list[str]:
    """Return the shared plate header."""
    parts = [
        text(MARGIN, KICKER_Y, kicker, 28, accent, "700"),
        text(MARGIN, TITLE_Y, title, 40, INK, "700"),
    ]
    subtitle_lines = wrap_to_width(subtitle, CONTENT_RIGHT - MARGIN, 29)
    for index, value in enumerate(subtitle_lines):
        parts.append(text(MARGIN, SUBTITLE_Y + index * 32, value, 29, MUTED))
    if note:
        note_top = max(NOTE_Y, SUBTITLE_Y + 32 * len(subtitle_lines))
        for index, value in enumerate(wrap_to_width(note, CONTENT_RIGHT - MARGIN, 28)):
            parts.append(text(MARGIN, note_top + index * 32, value, 28, accent, "700"))
    return parts


def close_canvas() -> str:
    """Close a plate canvas."""
    return "</svg>"


def wrap(value: str, width: int) -> list[str]:
    """Greedy character-count wrap; returns at least one line."""
    words = str(value).split()
    if not words:
        return [""]
    lines: list[str] = []
    current = ""
    for word in words:
        if current and len(current) + 1 + len(word) > width:
            lines.append(current)
            current = ""
        while len(word) > width:
            lines.append(word[:width])
            word = word[width:]
        if word:
            current = f"{current} {word}".strip()
    if current:
        lines.append(current)
    return lines


def _estimated_em(value: str) -> float:
    """Conservative Arial/sans-serif budgeting, not native glyph measurement."""
    return sum(
        1.2
        if not char.isascii()
        else 1.0
        if char in "WMwm@%&"
        else 0.8
        if char.isupper()
        else 0.65
        if char.isalnum()
        else 0.4
        if char.isspace()
        else 0.6
        for char in value
    )


def wrap_to_width(value: str, width: float, size: int) -> list[str]:
    """Width-budget prose, breaking even an unspaced word without shrinking."""
    budget = width / size
    lines: list[str] = []
    current = ""
    for word in str(value).split():
        candidate = f"{current} {word}" if current else word
        if current and _estimated_em(candidate) > budget:
            lines.append(current)
            current = ""
        fragment = ""
        for char in word:
            if fragment and _estimated_em(fragment + char) > budget:
                lines.append(fragment)
                fragment = ""
            fragment += char
        if current:
            current += " " + fragment
        else:
            current = fragment
    if current:
        lines.append(current)
    return lines or [""]


def exact_lines(value: str, width: float, size: int) -> list[str]:
    """Lossless fragments using the prose's conservative glyph-width budget.

    Concatenation recovers the exact value, including authored whitespace.
    An overlong unspaced value still splits without shrinking or abbreviation.
    Native font/layout qualification is still required.
    """
    budget = max(1.0, width / size)
    rows: list[str] = []
    start = 0
    while start < len(value):
        end = start
        used = 0.0
        while end < len(value):
            advance = _estimated_em(value[end])
            if end > start and used + advance > budget:
                break
            used += advance
            end += 1
        if end < len(value) and not value[end].isspace():
            boundary = next(
                (
                    index + 1
                    for index in range(end - 1, start, -1)
                    if value[index].isspace()
                ),
                None,
            )
            if boundary is not None:
                end = boundary
        rows.append(value[start:end])
        start = end
    return rows or [""]


def text_block(
    x: float,
    y: float,
    value: str,
    width: float,
    size: int,
    fill: str = INK,
    weight: str = "400",
) -> tuple[list[str], float]:
    """Draw full exact text at fixed size; return parts and next baseline."""
    rows = exact_lines(value, width, size)
    parts = [
        f'<g aria-label="{escape_text(value)}" data-full-text="{escape_text(value)}">'
    ]
    for index, row in enumerate(rows):
        parts.append(text(x, y + index * (size + 4), row, size, fill, weight))
    parts.append("</g>")
    return parts, y + len(rows) * (size + 4)


#: Endings that take ``-es`` rather than ``-s``.
_SIBILANT_ENDINGS = ("s", "x", "z", "ch", "sh")


def plural(count: int, noun: str) -> str:
    """Count phrase whose plural form follows the live count.

    Appending a bare ``s`` is wrong for two of the nouns the plates actually
    count. ``status`` became ``statuss`` and ``entry`` became ``entrys``, and
    both reached a shipped figure caption and its alt text, which is the copy a
    screen reader speaks. The rule below is the ordinary English one for the
    regular cases, which is all a count phrase over these nouns needs; a noun
    with an irregular plural does not belong in a generated caption, because
    nothing here can know it.
    """
    if count == 1:
        return f"{count} {noun}"
    head, separator, last = noun.rpartition(" ")
    if last.endswith(_SIBILANT_ENDINGS):
        inflected = f"{last}es"
    elif len(last) > 1 and last.endswith("y") and last[-2] not in "aeiou":
        inflected = f"{last[:-1]}ies"
    else:
        inflected = f"{last}s"
    return f"{count} {head}{separator}{inflected}"


__all__ = [
    "CONTENT_RIGHT",
    "CONTENT_TOP",
    "KICKER_Y",
    "MARGIN",
    "MIN_TEXT_UNITS",
    "NOTE_Y",
    "SUBTITLE_Y",
    "TITLE_Y",
    "WIDTH",
    "close_canvas",
    "escape_text",
    "exact_lines",
    "glyph",
    "hatch_defs",
    "header",
    "line",
    "open_canvas",
    "path",
    "plural",
    "rect",
    "text",
    "text_block",
    "wrap",
    "wrap_to_width",
]
