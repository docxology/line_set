"""Frontmatter plates drawn from the declaration, reader contract, and held reading."""

from __future__ import annotations

from dataclasses import dataclass

from ...models import LineEntry, SetReading, SetStatus
from ..canvas import (
    WIDTH,
    close_canvas,
    escape_text,
    glyph,
    line,
    open_canvas,
    rect,
    text,
    text_block,
)
from ..palette import (
    SET_STATUS_CONDITION,
    SET_STATUS_INK,
    SET_STATUS_SHAPE,
    STAGE_GLOSS,
    line_fill,
    line_ink,
    shape_for,
)

ATLAS_PAPER = "#F7F4EC"
ATLAS_INK = "#14202A"
ATLAS_MUTED = "#46566A"
ATLAS_RULE = "#A9A69D"
ATLAS_SERIF = "Georgia, Liberation Serif, serif"

_LEFT = 90
_RIGHT = WIDTH - _LEFT
_GUTTER = 72
_COLUMN = (_RIGHT - _LEFT - _GUTTER) / 2
_SECOND = _LEFT + _COLUMN + _GUTTER
_LEAD = 232


@dataclass(frozen=True)
class PinnedEvidence:
    """The admitted held reading and the two extra totals from its enum census."""

    reading: SetReading
    enum_classes: int
    declared_members: int


def _heading(kicker: str, title: str, description: str) -> list[str]:
    return [
        line(_LEFT, 66, _RIGHT, 66, ATLAS_INK, 2),
        text(_LEFT, 113, kicker, 24, ATLAS_MUTED, "700"),
        text(_LEFT, 173, title, 54, ATLAS_INK, family=ATLAS_SERIF),
        text(_LEFT, 217, description, 26, ATLAS_MUTED),
    ]


def _document(parts: list[str], end: float) -> str:
    return "".join(
        (
            *open_canvas(WIDTH, int(end) + 70, background=ATLAS_PAPER),
            *parts,
            close_canvas(),
        )
    )


def _mark(entry: LineEntry, x: float, y: float, size: int = 11) -> str:
    return glyph(
        shape_for(entry.working_position),
        x,
        y,
        size,
        line_fill(entry.color),
        line_ink(entry.color),
        2,
    )


def atlas_roster(lines: tuple[LineEntry, ...], wrapper: LineEntry) -> str:
    """Show each declared job in working order and the wrapper role separately."""

    ordered = sorted(lines, key=lambda entry: entry.working_position)
    parts = _heading(
        "THE DECLARATION",
        "What each line does",
        "Working order of independent instruments",
    )
    y: float = _LEAD + 20
    for row in range(0, len(ordered), 2):
        bottoms = []
        for x, entry in zip((_LEFT, _SECOND), ordered[row : row + 2]):
            parts.append(f'<g data-line-id="{escape_text(entry.id)}">')
            parts.append(line(x, y, x + _COLUMN, y, ATLAS_RULE, 1.5))
            parts.append(_mark(entry, x + 15, y + 43))
            label, label_bottom = text_block(
                x + 43,
                y + 54,
                f"{entry.working_position:02d}  {entry.color.title()}",
                _COLUMN - 49,
                34,
                ATLAS_INK,
                "700",
            )
            job, bottom = text_block(
                x + 43,
                label_bottom + 7,
                entry.job,
                _COLUMN - 49,
                26,
                ATLAS_INK,
            )
            parts.extend((*label, *job, "</g>"))
            bottoms.append(bottom)
        y = max(bottoms) + 32
    if not ordered:
        parts.append(text(_LEFT, y + 45, "No instruments are declared.", 30, ATLAS_INK))
        y += 95
    parts.append(line(_LEFT, y, _RIGHT, y, ATLAS_INK, 2))
    parts.append(text(_LEFT, y + 46, "LINE SET READER", 24, ATLAS_MUTED, "700"))
    footer, bottom = text_block(
        _LEFT,
        y + 85,
        wrapper.job,
        _RIGHT - _LEFT,
        27,
        ATLAS_INK,
    )
    return _document(parts + footer, bottom)


def _contract_row(
    x: float,
    y: float,
    number: int,
    title: str,
    explanation: str,
    marker: str,
    ink: str,
) -> tuple[list[str], float]:
    parts = [
        line(x, y, x + _COLUMN, y, ATLAS_RULE, 1.5),
        glyph(marker, x + 20, y + 40, 12, ATLAS_PAPER, ink, 2.5),
        text(x + 48, y + 49, str(number), 25, ATLAS_MUTED, "700"),
        text(x + 86, y + 49, title, 31, ATLAS_INK, "700"),
    ]
    details, bottom = text_block(
        x + 86,
        y + 85,
        explanation,
        _COLUMN - 96,
        26,
        ATLAS_INK,
    )
    return parts + details, bottom + 24


def atlas_reader(stages: tuple[str, ...], precedence: tuple[SetStatus, ...]) -> str:
    """Show the execution sequence and the order in which statuses are chosen."""

    parts = _heading(
        "THE READER",
        "How a reading is made",
        "Stages run in order. The first matching exit condition determines the status.",
    )
    parts.append(text(_LEFT, _LEAD + 51, "STAGES", 24, ATLAS_MUTED, "700"))
    parts.append(text(_SECOND, _LEAD + 51, "EXIT PRECEDENCE", 24, ATLAS_MUTED, "700"))
    stage_y: float = _LEAD + 75
    status_y: float = stage_y
    for number, stage in enumerate(stages, 1):
        rows, stage_y = _contract_row(
            _LEFT,
            stage_y,
            number,
            stage.title(),
            STAGE_GLOSS[stage],
            "circle",
            ATLAS_INK,
        )
        parts.extend(rows)
    for number, status in enumerate(precedence, 1):
        rows, status_y = _contract_row(
            _SECOND,
            status_y,
            number,
            status.name,
            SET_STATUS_CONDITION[status],
            SET_STATUS_SHAPE[status],
            SET_STATUS_INK[status],
        )
        parts.extend(rows)
    y = max(stage_y, status_y)
    parts.append(line(_LEFT, y, _RIGHT, y, ATLAS_INK, 2))
    parts.append(text(_LEFT, y + 48, "SCOPE", 24, ATLAS_MUTED, "700"))
    boundary, bottom = text_block(
        _LEFT,
        y + 87,
        "The binding reads published vocabulary and package metadata. "
        "Each instrument retains its own evaluator.",
        _RIGHT - _LEFT,
        27,
        ATLAS_INK,
    )
    return _document(parts + boundary, bottom)


def atlas_evidence(
    lines: tuple[LineEntry, ...], evidence: PinnedEvidence | None
) -> str:
    """Show the held public reading with the same working order as the roster."""

    parts = _heading(
        "THE PINNED PUBLIC READING",
        "Names read at the package roots",
        "Counts describe the exported enum vocabulary.",
    )
    y = _LEAD + 34
    if evidence is None:
        parts.append(line(_LEFT, y, _RIGHT, y, ATLAS_RULE, 1.5))
        parts.append(
            text(
                _LEFT,
                y + 58,
                "No matching pinned public reading is available.",
                32,
                ATLAS_INK,
            )
        )
        return _document(parts, y + 125)

    readings = {
        observation.line_id: observation
        for observation in evidence.reading.observations
    }
    counts = {name: len(row.tokens) for name, row in readings.items()}
    distinct = len({token for row in readings.values() for token in row.tokens})
    metrics = (
        (evidence.enum_classes, "ROOT ENUM CLASSES"),
        (evidence.declared_members, "DECLARED MEMBERS"),
        (sum(counts.values()), "LINE–NAME PAIRS"),
        (distinct, "DISTINCT SPELLINGS"),
    )
    metric_width = (_RIGHT - _LEFT) / len(metrics)
    parts.append(line(_LEFT, y, _RIGHT, y, ATLAS_INK, 2))
    for index, (value, label) in enumerate(metrics):
        x = _LEFT + index * metric_width
        parts.append(
            text(x + 20, y + 90, str(value), 66, ATLAS_INK, family=ATLAS_SERIF)
        )
        parts.append(text(x + 20, y + 135, label, 23, ATLAS_MUTED, "700"))
        if index:
            parts.append(line(x, y + 24, x, y + 140, ATLAS_RULE, 1.5))

    y += 190
    parts.append(text(_LEFT, y, "DISTINCT NAMES PER LINE", 24, ATLAS_MUTED, "700"))
    y += 24
    maximum = max(counts.values(), default=1) or 1
    ordered = sorted(lines, key=lambda entry: entry.working_position)
    for row in range(0, len(ordered), 2):
        for x, entry in zip((_LEFT, _SECOND), ordered[row : row + 2]):
            observation = readings[entry.id]
            count = counts[entry.id]
            parts.append(f'<g data-line-id="{escape_text(entry.id)}">')
            parts.append(line(x, y, x + _COLUMN, y, ATLAS_RULE, 1.5))
            parts.append(_mark(entry, x + 17, y + 36))
            parts.append(
                text(
                    x + 46,
                    y + 45,
                    f"{entry.color.title()}  /  {observation.version}",
                    29,
                    ATLAS_INK,
                    "700",
                )
            )
            parts.append(
                text(x + _COLUMN - 4, y + 45, str(count), 29, ATLAS_INK, "700", "end")
            )
            rail = _COLUMN - 48
            parts.append(rect(x + 45, y + 62, rail, 8, "#DFDBD0", "none", 0))
            parts.append(
                rect(
                    x + 45,
                    y + 62,
                    rail * count / maximum,
                    8,
                    line_ink(entry.color),
                    "none",
                    0,
                )
            )
            parts.append("</g>")
        y += 94

    parts.append(line(_LEFT, y, _RIGHT, y, ATLAS_INK, 2))
    parts.append(
        text(_LEFT, y + 53, evidence.reading.status.name, 34, ATLAS_INK, "700")
    )
    parts.append(
        text(
            _LEFT,
            y + 95,
            f"{len(evidence.reading.exempted_collisions)} exact exemptions   /   "
            f"{len(evidence.reading.collisions)} unexempted collisions",
            29,
            ATLAS_INK,
        )
    )
    return _document(parts, y + 128)
