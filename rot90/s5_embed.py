"""Embed an S5 program in text that survives all four 90-degree rotations.

Non-token words are ignored by the S5 tokenizer, so a file can carry harmless
filler alongside its real program. Here each program token is written vertically
as a reversed token in its own column, with a blank column between token columns
and a blank row between stacked tokens:

* 0 degrees: horizontal runs are single characters (ignored).
* 90 degrees clockwise: each column is read bottom-to-top, turning the reversed
  vertical tokens into the original program tokens, one chunk per row.
* 180 degrees: horizontal runs are still single characters (ignored).
* 270 degrees clockwise: each column is read top-to-bottom as reversed tokens
  (ignored).
"""

from __future__ import annotations

from rot90.rotate import pad_to_rectangle, rotate_grid, rotate_text, split_lines


def _chunk_tokens(tokens: list[str], columns: int) -> list[list[str]]:
    """Split ``tokens`` into ``columns`` contiguous, balanced chunks."""
    weights = [len(token) + 1 for token in tokens]
    total = sum(weights)
    chunks: list[list[str]] = []
    start = 0
    for col in range(columns):
        remaining_cols = columns - col
        target = total / remaining_cols
        acc = 0
        end = start
        while end < len(tokens) and (
            end == start or abs(acc - target) > abs(acc + weights[end] - target)
        ):
            acc += weights[end]
            end += 1
        chunks.append(tokens[start:end])
        total -= acc
        start = end
    return chunks


def embed_program(program: str, columns: int | None = None) -> str:
    """Return a canonical grid whose 90-degree clockwise rotation yields ``program``.

    ``program`` must be a nonempty, error-free S5 program; its whitespace layout
    is discarded and its tokens become reversed vertical tokens in left-to-right
    program order. ``columns`` chooses how many token columns to use; by default
    the grid is sized to be roughly square.

    An empty program is rejected: a blank file trivially survives all rotations,
    so the four-rotation source is required to carry at least one real token.
    """
    tokens = program.split()
    if not tokens:
        raise ValueError("program must contain at least one token")

    if columns is None:
        best = None
        for candidate in range(1, len(tokens) + 1):
            chunks = _chunk_tokens(tokens, candidate)
            height = max(sum(len(t) for t in c) + len(c) - 1 for c in chunks)
            width = 2 * candidate - 1
            score = (max(width, height), abs(width - height))
            if best is None or score < best[0]:
                best = (score, candidate, chunks)
        _, columns, chunks = best
    else:
        if columns < 1 or columns > len(tokens):
            raise ValueError("columns must be between 1 and the number of tokens")
        chunks = _chunk_tokens(tokens, columns)

    height = max(sum(len(t) for t in c) + len(c) - 1 for c in chunks)
    width = 2 * columns - 1
    grid = [[" "] * width for _ in range(height)]
    for index, chunk in enumerate(chunks):
        col = 2 * index
        # Bottom-to-top of this column must read as the chunk in program order,
        # so stack the reversed tokens top-to-bottom in reverse chunk order.
        row = 0
        for token in reversed(chunk):
            for char in reversed(token):
                grid[row][col] = char
                row += 1
            row += 1
    return "\n".join("".join(row) for row in grid) + "\n"


def embedded_turns(text: str, turns: int) -> list[str]:
    """Return the S5 tokens extracted from ``text`` after ``turns`` quarter-turns."""
    return [word for line in split_lines(rotate_text(text, turns=turns)) for word in line.split()]


def embedded_grid(text: str) -> list[str]:
    """Return the padded rectangular grid underlying ``text``."""
    return pad_to_rectangle(split_lines(text))


def fourway_grid() -> str:
    """Return the canonical 11x11 pinwheel whose every rotation runs ``Sets' Sets' Sets'``.

    This meets the *nonempty program every turn* constraint, unlike
    ``embed_program`` (which leaves three orientations as empty no-ops). It is
    four rotated copies of the 5x5 one-shot block for ``Sets' Sets' Sets'``,
    each expressing on exactly one rotation.
    """
    return embed_fourway(("Sets' Sets' Sets'",) * 4)


def _fourway_layer(programs) -> list[str]:
    """Build one 4-block layer: one one-shot block per rotation."""
    if len(programs) != 4:
        raise ValueError("programs must be a 4-tuple (p0, p90, p180, p270)")

    blocks = []
    for k, program in enumerate(programs):
        base = pad_to_rectangle(split_lines(embed_program(program)))
        blocks.append(rotate_grid(base, (1 - k) % 4))

    heights = [len(b) for b in blocks]
    widths = [len(b[0]) for b in blocks if b]
    top_h, bot_h = max(heights[0], heights[1]), max(heights[2], heights[3])
    left_w, right_w = max(widths[0], widths[2]), max(widths[1], widths[3])
    canvas = [[" "] * (left_w + 1 + right_w) for _ in range(top_h + 1 + bot_h)]

    origins = [
        (0, 0),
        (0, left_w + 1),
        (top_h + 1, 0),
        (top_h + 1, left_w + 1),
    ]
    for block, (r0, c0) in zip(blocks, origins):
        for r, line in enumerate(block):
            for c, char in enumerate(line):
                canvas[r0 + r][c0 + c] = char
    return ["".join(row) for row in canvas]


def _blank_runs(blank: list[bool]) -> list[tuple[int, int]]:
    """Return ``(start, length)`` for each run of True values."""
    runs: list[tuple[int, int]] = []
    start = 0
    while start < len(blank):
        if not blank[start]:
            start += 1
            continue
        run = start
        while run < len(blank) and blank[run]:
            run += 1
        runs.append((start, run - start))
        start = run
    return runs


def _blank_lines(grid: list[str], cols: bool = False) -> list[bool]:
    if cols:
        width = len(grid[0])
        return [all(row[c] == " " for row in grid) for c in range(width)]
    return [not row.strip() for row in grid]


def stack_grids(grids, sep: int | None = None) -> str:
    """Place rectangular ``grids`` diagonally with blank separator rows/columns.

    By default the separator is one wider than the longest all-blank row or
    column run inside any layer, so :func:`split_grids` can recover the layers
    unambiguously without metadata. Every layer keeps its runs intact under all
    four rotations.
    """
    grids = [
        pad_to_rectangle(split_lines(g)) if isinstance(g, str) else pad_to_rectangle(list(g))
        for g in grids
    ]
    if not grids:
        return ""
    if sep is None:
        sep = 2 + max(
            (length for g in grids for flag in (_blank_lines(g), _blank_lines(g, True))
             for _, length in _blank_runs(flag)),
            default=0,
        )
    height = sum(len(g) for g in grids) + sep * (len(grids) - 1)
    width = sum(len(g[0]) for g in grids) + sep * (len(grids) - 1)
    canvas = [[" "] * width for _ in range(height)]
    r0 = c0 = 0
    for g in grids:
        for r, line in enumerate(g):
            for c, char in enumerate(line):
                canvas[r0 + r][c0 + c] = char
        r0 += len(g) + sep
        c0 += len(g[0]) + sep
    return "\n".join("".join(row) for row in canvas) + "\n"


def _bands(blank: list[bool], sep: int) -> list[tuple[int, int]]:
    """Split a blank-line mask into bands around separator runs."""
    cuts = [start for start, length in _blank_runs(blank) if length >= sep]
    edges = [0] + cuts + [len(blank)]
    return [(edges[i], edges[i + 1]) for i in range(len(edges) - 1) if edges[i + 1] > edges[i]]


def split_grids(text: str, sep: int | None = None) -> list[str]:
    """Recover the diagonal layers placed by :func:`stack_grids`."""
    grid = pad_to_rectangle(split_lines(text))
    if not grid or not grid[0]:
        return []
    row_blank = _blank_lines(grid)
    col_blank = _blank_lines(grid, True)
    if sep is None:
        sep = max((length for runs in (_blank_runs(row_blank), _blank_runs(col_blank))
                   for _, length in runs), default=0)
        if sep < 2:
            return ["\n".join(grid) + "\n"]
    row_bands = _bands(row_blank, sep)
    col_bands = _bands(col_blank, sep)
    if len(row_bands) != len(col_bands):
        raise ValueError("grid is not a diagonal stack of layers")
    return [
        "\n".join("".join(grid[r][c0:c1]) for r in range(r0, r1)) + "\n"
        for (r0, r1), (c0, c1) in zip(row_bands, col_bands)
    ]


def stack_fourway(layers) -> str:
    """Stack ``n`` four-block layers (``4n`` one-shot blocks) into one source.

    ``layers`` is a sequence of 4-tuples ``(p0, p90, p180, p270)`` of
    self-contained, error-free programs. Layers are placed diagonally with blank
    separator rows and columns, so every rotation keeps each layer's runs intact
    and concatenates its ``p_k`` programs in row/column order (forward at 0°/90°,
    reversed at 180°/270°). This gives an inductive 4 -> 8 -> ... construction.
    """
    return stack_grids(_fourway_layer(programs) for programs in layers)


def embed_fourway(programs) -> str:
    """Embed one error-free S5 program per rotation into a single source file.

    ``programs`` is a 4-tuple ``(p0, p90, p180, p270)``. Each ``p_k`` is embedded
    by :func:`embed_program` as a one-shot block that expresses only at 90 degrees
    clockwise; rotating that block by ``(1 - k)`` quarter-turns moves its active
    orientation to ``k * 90`` degrees. Four such blocks occupy separate quadrants
    with blank separating rows and columns, so rotation ``k * 90`` yields exactly
    ``p_k``. Use :func:`stack_fourway` to stack 4, 8, ... such blocks.
    """
    return stack_fourway([programs])
