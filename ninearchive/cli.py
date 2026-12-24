"""Command-line entry point for packing and extracting 9archive files."""

from __future__ import annotations

import argparse

from ninearchive.core import MAX_FILES, archive_level, extract, pack


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="9archive",
        description="Pack and extract S5 sources in rotationally stacked .9ar archives.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_pack = sub.add_parser("pack", help="pack 1 to 4 source files into a 9archive")
    p_pack.add_argument(
        "-o", "--output", required=True, help="archive path (extension gains a 9 per level)"
    )
    p_pack.add_argument("files", nargs="+", help="1 to 4 S5 source files")

    p_extract = sub.add_parser("extract", help="extract 1 to 4 members from a 9archive")
    p_extract.add_argument("archive", help="9archive to read")
    p_extract.add_argument("files", nargs="+", help="1 to 4 output filenames")

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not 1 <= len(args.files) <= MAX_FILES:
        raise SystemExit(f"9archive: expected 1 to {MAX_FILES} filenames")

    if args.command == "pack":
        out = pack(args.files, args.output)
        level = archive_level(out)
        print(f"9archive level {level}: {out}")
        for k, name in enumerate(args.files):
            print(f"  member {k} <- {name}")
        return 0

    written = extract(args.archive, args.files)
    print(f"9archive level {archive_level(args.archive)}: {args.archive}")
    for k, name in enumerate(written):
        print(f"  member {k} -> {name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
