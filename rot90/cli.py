"""Command-line entry point for rotating a text file 90 degrees."""

from __future__ import annotations

import argparse
import sys

from rot90.rotate import (
    canonical_text,
    read_text_file,
    rotate_file,
    rotate_text,
    write_text_file,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="rot90",
        description="Rotate a text file by quarter-turns of character position.",
    )
    parser.add_argument(
        "input",
        nargs="?",
        default="-",
        help="input file, or '-' for stdin (default: '-')",
    )
    parser.add_argument(
        "output",
        nargs="?",
        default="-",
        help="output file (default: stdout)",
    )
    direction = parser.add_mutually_exclusive_group()
    direction.add_argument(
        "--turns",
        type=int,
        default=1,
        help="quarter-turns clockwise (default: 1; negative rotates counter-clockwise)",
    )
    direction.add_argument(
        "--ccw",
        action="store_true",
        help="rotate one quarter-turn counter-clockwise (equivalent to --turns -1)",
    )
    parser.add_argument(
        "--in-place",
        action="store_true",
        help="overwrite the input file (instead of writing to stdout or output)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    turns = -1 if args.ccw else args.turns

    if args.in_place:
        if args.input == "-":
            raise SystemExit("rot90: --in-place requires a file path as input")
        if args.output != "-":
            raise SystemExit("rot90: --in-place cannot be combined with an output path")
        rotate_file(args.input, turns=turns)
        return 0

    if args.input == "-":
        result = rotate_text(sys.stdin.read(), turns=turns)
    else:
        result = rotate_text(read_text_file(args.input), turns=turns)
        if args.output != "-":
            write_text_file(args.output, result)

    if args.output == "-":
        sys.stdout.write(canonical_text(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
