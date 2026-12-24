import os
import subprocess
import sys
from pathlib import Path

import pytest

from rot90 import (
    canonical_text,
    equivalent,
    join_lines,
    normalize_newlines,
    pad_to_rectangle,
    rotate_file,
    rotate_grid,
    rotate_text,
    split_lines,
)

ROOT = Path(__file__).resolve().parent.parent


def four_turns(text):
    for _ in range(4):
        text = rotate_text(text)
    return text


def run_cli(*args, stdin=""):
    return subprocess.run(
        [sys.executable, "-m", "rot90", *args],
        input=stdin,
        capture_output=True,
        text=True,
        cwd=str(ROOT),
    )


class TestNewlineNormalization:
    def test_normalize_mixed_delimiters(self):
        assert normalize_newlines("a\r\nb\rc\nd") == "a\nb\nc\nd"

    def test_split_lines_keeps_whitespace_and_blank_lines(self):
        assert split_lines("  a  \r\n\r\n\tb\t\r\n") == ["  a  ", "", "\tb\t"]

    def test_split_lines_final_terminator_is_not_a_line(self):
        assert split_lines("ab\n") == ["ab"]
        assert split_lines("ab\n\n") == ["ab", ""]
        assert split_lines("") == []

    def test_canonical_text_and_equivalent(self):
        assert canonical_text("a\r\nb\r") == "a\nb\n"
        assert canonical_text("a\nb") == "a\nb\n"
        assert equivalent("a\r\nb\r\n", "a\nb")
        assert not equivalent("a \nb", "a\nb")


class TestRotationGeometry:
    def test_single_clockwise_turn(self):
        assert rotate_text("AB\nCD\n") == "CA\nDB\n"

    def test_two_turns(self):
        assert rotate_text("AB\nCD\n", turns=2) == "DC\nBA\n"

    def test_counter_clockwise(self):
        assert rotate_text("AB\nCD\n", turns=-1) == "BD\nAC\n"
        assert rotate_text("AB\nCD\n", turns=3) == "BD\nAC\n"

    def test_nonsquare_rectangle(self):
        source = "abc\ndef\nghi\njkl\n"
        assert rotate_text(source) == "jgda\nkheb\nlifc\n"
        assert four_turns(source) == source

    def test_glyphs_are_not_rotated(self):
        source = "&<@\n?!#\n"
        turned = rotate_text(source)
        assert "&" in turned and "<" in turned and "@" in turned
        assert "?" in turned and "!" in turned and "#" in turned
        assert sorted(turned.replace("\n", "")) == sorted(source.replace("\n", ""))
        assert four_turns(source) == source

    def test_leading_and_trailing_whitespace_preserved(self):
        source = "  A  \n  B  \n"
        assert rotate_text(source) == "  \n  \nBA\n  \n  \n"
        assert four_turns(source) == source

    def test_ragged_lines_padded_without_stripping_source(self):
        source = "AB\nC\n"
        assert pad_to_rectangle(split_lines(source)) == ["AB", "C "]
        assert rotate_text(source) == "CA\n B\n"
        assert four_turns(source) == "AB\nC \n"
        assert equivalent(four_turns(source), "AB\nC \r\n")

    def test_four_turns_restore_padded_rectangle(self):
        samples = [
            "A\n",
            "abcd\n",
            "  x  \ny    \n",
            "one\ntwo three\nfour\n",
            "\n\n",
            "  \t  \n\t\n",
        ]
        for source in samples:
            padded = join_lines(pad_to_rectangle(split_lines(source)))
            assert four_turns(source) == padded
            assert four_turns(rotate_text(source)) == rotate_text(source)

    def test_empty_input(self):
        assert rotate_text("") == ""
        assert rotate_grid([], turns=2) == []

    def test_delimiter_styles_produce_equivalent_results(self):
        assert equivalent(rotate_text("a\r\nb\r\n"), rotate_text("a\nb\n"))
        assert equivalent(rotate_text("a\rb\r"), rotate_text("a\nb"))

    def test_turns_modulo_four(self):
        source = "AB\nCD\n"
        assert rotate_text(source, turns=0) == canonical_text(source)
        assert rotate_text(source, turns=4) == canonical_text(source)
        assert rotate_text(source, turns=-5) == rotate_text(source, turns=-1)


class TestFileRotation:
    def test_rotate_file_uses_platform_delimiters(self, tmp_path):
        src = tmp_path / "in.txt"
        dst = tmp_path / "out.txt"
        src.write_bytes(b"AB\r\nCD\r\n")
        rotate_file(src, dst)
        assert dst.read_bytes() == "CA\nDB\n".replace("\n", os.linesep).encode("utf-8")

    def test_rotate_file_in_place(self, tmp_path):
        path = tmp_path / "in.txt"
        path.write_text("AB\nCD\n", encoding="utf-8")
        for _ in range(4):
            rotate_file(path)
        assert path.read_bytes() == "AB\nCD\n".replace("\n", os.linesep).encode("utf-8")

    def test_cli_file_to_file(self, tmp_path):
        src = tmp_path / "in.txt"
        dst = tmp_path / "out.txt"
        src.write_text("AB\nCD\n", encoding="utf-8")
        result = run_cli(str(src), str(dst))
        assert result.returncode == 0
        assert dst.read_bytes() == "CA\nDB\n".replace("\n", os.linesep).encode("utf-8")

    def test_cli_four_in_place_rotations_restore_source(self, tmp_path):
        path = tmp_path / "in.txt"
        original = "  ab  \n  cd  \n"
        path.write_text(original, encoding="utf-8")
        for _ in range(4):
            result = run_cli("--in-place", str(path))
            assert result.returncode == 0
        assert equivalent(path.read_text(encoding="utf-8"), original)

    def test_cli_stdin_to_stdout(self):
        result = run_cli(stdin="AB\nCD\n")
        assert result.returncode == 0
        assert equivalent(result.stdout, "CA\nDB\n")

    def test_cli_ccw_and_turns(self):
        assert equivalent(run_cli("--ccw", stdin="AB\nCD\n").stdout, "BD\nAC\n")
        assert equivalent(run_cli("--turns", "2", stdin="AB\nCD\n").stdout, "DC\nBA\n")
