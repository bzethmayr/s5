"""9archive: S5's standard rotationally stacked source archive format.

An archive is a plain S5 source file: a diagonal stack of up to four layer
grids separated by blank rows and columns. Each layer is a four-way source in
which rotation ``k * 90`` expresses one error-free program, so every rotation
of the whole archive runs a nonempty program. No metadata is stored: the member
filenames are supplied on both ``pack`` and ``extract``, and their extensions
carry the nesting level (``.9ar``, ``.99ar``, ...).

A member whose filename ends in ``.9*ar`` is embedded verbatim as its own layer,
so nesting is lossless; other members are canonicalized to their S5 token
stream and embedded as a one-shot layer. ``extract`` reverses this using only
the layer geometry and the output filenames.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

from rot90 import (
    canonical_text,
    embed_fourway,
    embedded_turns,
    split_grids,
    stack_grids,
)
from s5 import TOKEN_DISPLAY, Parser, tokenize

ARCHIVE_EXT_RE = re.compile(r"\.(9+)ar$")
MAX_FILES = 4
FILLER_PROGRAM = "Sets' Sets' Sets'"


def archive_level(path) -> int:
    """Return the nesting level of ``path`` (0 if it is not a 9archive path)."""
    match = ARCHIVE_EXT_RE.search(os.path.basename(str(path)))
    return len(match.group(1)) if match else 0


def archive_extension(level: int) -> str:
    """Return the extension for a 9archive of the given level."""
    if level < 1:
        raise ValueError("archive level must be at least 1")
    return "." + "9" * level + "ar"


def output_archive_path(target, sources) -> tuple[str, int]:
    """Compute the archive path, adding a 9 when any source is an archive."""
    input_level = max((archive_level(p) for p in sources), default=0)
    level = max(1 + input_level, archive_level(target))
    base = ARCHIVE_EXT_RE.sub("", str(target))
    return base + archive_extension(level), level


def _read_text(path) -> str:
    return canonical_text(Path(path).read_text(encoding="utf-8-sig"))


def _program_words(source: str) -> str:
    """Canonicalize a source's recognized S5 tokens and check their syntax."""
    tokens = tokenize(source)
    Parser(tokens).parse_program()
    return " ".join(TOKEN_DISPLAY[t] for t in tokens)


def _layer_for_source(path) -> str:
    """Return the canonical four-way layer grid for one source file."""
    text = _read_text(path)
    if archive_level(path):
        for k in range(4):
            if not tokenize(" ".join(embedded_turns(text, k))):
                raise ValueError(f"{path}: rotation {k * 90} has no S5 tokens")
        return text
    program = _program_words(text)
    return embed_fourway((program, FILLER_PROGRAM, FILLER_PROGRAM, FILLER_PROGRAM))


def pack(sources, target) -> str:
    """Pack 1..4 S5 source or 9archive files into ``target`` and return its path.

    Source ``i`` becomes diagonal layer ``i``. Plain sources are reduced to their
    canonical token stream; 9archive sources are embedded verbatim, preserving
    all of their nested members.
    """
    sources = [str(p) for p in sources]
    if not 1 <= len(sources) <= MAX_FILES:
        raise ValueError(f"9archive accepts 1 to {MAX_FILES} input files")

    archive = stack_grids(_layer_for_source(p) for p in sources)
    out_path, _ = output_archive_path(target, sources)
    Path(out_path).write_text(archive, encoding="utf-8", newline="\n")
    return out_path


def extract(archive, outputs) -> list[str]:
    """Extract 1..4 members of ``archive`` into ``outputs`` and return their paths.

    Each output name is paired with its diagonal layer: ``.9*ar`` names receive
    the layer grid verbatim (nested archives), while other names receive the
    canonical token stream that the layer expresses at 0 degrees.
    """
    outputs = [str(p) for p in outputs]
    if not 1 <= len(outputs) <= MAX_FILES:
        raise ValueError(f"9archive accepts 1 to {MAX_FILES} output files")

    text = _read_text(archive)
    try:
        layers = split_grids(text, 2 * archive_level(archive) + 1)
    except ValueError:
        layers = split_grids(text)
    if len(outputs) > len(layers):
        raise ValueError(f"archive has only {len(layers)} members")

    written = []
    for out, layer in zip(outputs, layers):
        if archive_level(out):
            content = canonical_text(layer)
        else:
            words = [TOKEN_DISPLAY[t] for t in tokenize(" ".join(embedded_turns(layer, 0)))]
            content = " ".join(words) + "\n"
        Path(out).write_text(content, encoding="utf-8", newline="\n")
        written.append(out)
    return written
