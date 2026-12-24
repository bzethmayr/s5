"""Rotate text 90 degrees by character position (glyphs themselves are unchanged).

Lines are right-padded with spaces to a common width before rotating, forming a
rectangle whose four quarter-turns return every source character to its original
position. Leading and trailing whitespace in the source is never stripped; the
only characters added are the right-hand padding spaces needed to make the
rectangle.

Line delimiters are normalized to ``"\\n"`` internally. File I/O translates them
to the platform standard delimiter (``os.linesep``).
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Iterable, Sequence

NEWLINE = "\n"


def normalize_newlines(text: str) -> str:
    """Convert CRLF and CR line delimiters to the canonical LF delimiter."""
    return text.replace("\r\n", NEWLINE).replace("\r", NEWLINE)


def split_lines(text: str) -> list[str]:
    """Split normalized text into lines, preserving all leading/trailing spaces.

    A single final line terminator is a delimiter rather than an extra empty
    line; all other empty lines are kept.
    """
    lines = normalize_newlines(text).split(NEWLINE)
    if lines and lines[-1] == "":
        lines.pop()
    return lines


def join_lines(lines: Iterable[str]) -> str:
    """Join lines with canonical delimiters and a final line terminator."""
    rows = list(lines)
    if not rows:
        return ""
    return NEWLINE.join(rows) + NEWLINE


def canonical_text(text: str) -> str:
    """Return ``text`` with normalized delimiters and one final terminator."""
    return join_lines(split_lines(text))


def equivalent(a: str, b: str) -> bool:
    """Compare two texts, treating line-delimiter styles as equivalent."""
    return canonical_text(a) == canonical_text(b)


def pad_to_rectangle(lines: Sequence[str]) -> list[str]:
    """Right-pad lines with spaces to a common width of at least one column."""
    if not lines:
        return []
    width = max(1, max(len(line) for line in lines))
    return [line.ljust(width) for line in lines]


def rotate_grid(rows: Sequence[str], turns: int = 1) -> list[str]:
    """Rotate a rectangular character grid clockwise by ``turns`` quarter-turns.

    Negative ``turns`` rotate counter-clockwise. The grid must be rectangular;
    call :func:`pad_to_rectangle` first for ragged lines.
    """
    grid = [list(row) for row in rows]
    for _ in range(turns % 4):
        height = len(grid)
        if height == 0:
            return []
        width = len(grid[0])
        # 90 degrees clockwise: (row, col) -> (col, height - 1 - row)
        grid = [
            [grid[height - 1 - col][row] for col in range(height)]
            for row in range(width)
        ]
    return ["".join(row) for row in grid]


def rotate_text(text: str, turns: int = 1) -> str:
    """Rotate ``text`` clockwise by ``turns`` quarter-turns.

    Four quarter-turns restore the padded rectangle derived from ``text``.
    """
    lines = split_lines(text)
    if not lines:
        return ""
    return join_lines(rotate_grid(pad_to_rectangle(lines), turns))


def read_text_file(path: str | Path, encoding: str = "utf-8") -> str:
    """Read a text file, normalizing its line delimiters to LF."""
    return Path(path).read_text(encoding=encoding)


def write_text_file(path: str | Path, text: str, encoding: str = "utf-8") -> None:
    """Write canonical LF text using the platform line delimiter."""
    with open(path, "w", encoding=encoding, newline=os.linesep) as handle:
        handle.write(canonical_text(text))


def rotate_file(
    source: str | Path,
    target: str | Path | None = None,
    turns: int = 1,
    encoding: str = "utf-8",
) -> str:
    """Rotate the file at ``source`` and write the result to ``target``.

    If ``target`` is ``None``, ``source`` is overwritten. Returns the rotated
    canonical text.
    """
    result = rotate_text(read_text_file(source, encoding=encoding), turns=turns)
    write_text_file(source if target is None else target, result, encoding=encoding)
    return result
