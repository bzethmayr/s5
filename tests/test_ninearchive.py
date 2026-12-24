import subprocess
import sys
from pathlib import Path

import pytest

from ninearchive import (
    archive_extension,
    archive_level,
    extract,
    output_archive_path,
    pack,
)
from rot90 import equivalent, rotate_text
from s5 import SyntaxError_, TOKEN_DISPLAY, tokenize

ROOT = Path(__file__).resolve().parent.parent
PROGRAMS = [
    "Set sets Set's sets Set's sets set set's'",
    "Sets' Sets' Sets'",
    "Set set Set's sets Set's sets set Set's sets",
    "Set sets Set's sets Set's sets set set's' Sets' Sets' Sets'",
]
FILLER = "Sets' Sets' Sets'"


def canonical(path):
    return " ".join(TOKEN_DISPLAY[t] for t in tokenize(Path(path).read_text(encoding="utf-8")))


def run_s5(path, tmp_path, name):
    target = tmp_path / name
    target.write_text(path.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
    return subprocess.run(
        [sys.executable, "-m", "s5", "--repl", str(target)],
        capture_output=True,
        text=True,
        cwd=str(ROOT),
    )


def assert_runs_clean(result):
    assert result.returncode == 0
    assert result.stderr == ""
    assert "error" not in result.stdout.lower()


def write_sources(tmp_path, programs, prefix="src"):
    paths = []
    for i, program in enumerate(programs):
        path = tmp_path / f"{prefix}{i}.s5"
        path.write_text(program + "\n", encoding="utf-8", newline="\n")
        paths.append(path)
    return paths


class TestLevels:
    @pytest.mark.parametrize("level", [1, 2, 3, 4])
    def test_extension_roundtrip(self, level):
        assert archive_extension(level) == "." + "9" * level + "ar"
        assert archive_level("dir/bundle" + archive_extension(level)) == level

    def test_archive_level_zero_for_plain_files(self):
        assert archive_level("cat.s5") == 0
        assert archive_level("9ar.txt") == 0

    def test_add_a_9_for_archive_inputs(self):
        assert output_archive_path("out", ["a.s5"]) == ("out.9ar", 1)
        assert output_archive_path("out", ["a.s5", "b.9ar"]) == ("out.99ar", 2)
        assert output_archive_path("out.9ar", ["a.99ar"]) == ("out.999ar", 3)
        assert output_archive_path("out.9ar", ["a.s5"]) == ("out.9ar", 1)


class TestPackExtract:
    @pytest.mark.parametrize("count", [1, 2, 3, 4])
    def test_roundtrip_for_one_to_four_sources(self, tmp_path, count):
        sources = write_sources(tmp_path, PROGRAMS[:count])
        out = Path(pack(sources, tmp_path / "bundle"))
        assert archive_level(out) == 1
        outputs = [tmp_path / f"got{i}.s5" for i in range(count)]
        assert extract(out, outputs) == [str(p) for p in outputs]
        for i, output in enumerate(outputs):
            assert canonical(output) == PROGRAMS[i]

    def test_every_rotation_is_nonempty_and_runs_clean(self, tmp_path):
        sources = write_sources(tmp_path, PROGRAMS)
        out = Path(pack(sources, tmp_path / "bundle"))
        text = out.read_text(encoding="utf-8")
        assert equivalent(rotate_text(text, 4), text)
        for k in range(4):
            rotated = rotate_text(text, turns=k)
            assert tokenize(rotated)
            assert_runs_clean(run_s5(out, tmp_path, f"rot{k}.s5"))
            piped = subprocess.run(
                [sys.executable, "-m", "s5", "--repl"],
                input=rotated,
                capture_output=True,
                text=True,
                cwd=str(ROOT),
            )
            assert_runs_clean(piped)

    def test_cli_lists_filenames_on_pack_and_extract(self, tmp_path):
        sources = write_sources(tmp_path, PROGRAMS)
        packed = subprocess.run(
            [sys.executable, "-m", "ninearchive", "pack", "-o", str(tmp_path / "bundle"),
             *[str(p) for p in sources]],
            capture_output=True,
            text=True,
            cwd=str(ROOT),
        )
        assert packed.returncode == 0
        assert "9archive level 1" in packed.stdout
        for source in sources:
            assert str(source) in packed.stdout
        archive = tmp_path / "bundle.9ar"
        assert archive.exists()

        outs = [tmp_path / f"cli{i}.s5" for i in range(4)]
        extracted = subprocess.run(
            [sys.executable, "-m", "ninearchive", "extract", str(archive),
             *[str(p) for p in outs]],
            capture_output=True,
            text=True,
            cwd=str(ROOT),
        )
        assert extracted.returncode == 0
        for out in outs:
            assert str(out) in extracted.stdout
        for i, out in enumerate(outs):
            assert canonical(out) == PROGRAMS[i]

    def test_rejects_more_than_four_files(self, tmp_path):
        sources = write_sources(tmp_path, PROGRAMS + [FILLER], prefix="extra")
        with pytest.raises(ValueError, match="1 to 4"):
            pack(sources, tmp_path / "bundle")
        with pytest.raises(SystemExit, match="1 to 4"):
            from ninearchive.cli import main
            main(["pack", "-o", str(tmp_path / "bundle"), *[str(p) for p in sources]])

    def test_rejects_empty_and_invalid_sources(self, tmp_path):
        empty = tmp_path / "empty.s5"
        empty.write_text("   \n", encoding="utf-8", newline="\n")
        with pytest.raises(ValueError, match="at least one token"):
            pack([empty], tmp_path / "bundle")

        bad = tmp_path / "bad.s5"
        bad.write_text("Set Set\n", encoding="utf-8", newline="\n")
        with pytest.raises(SyntaxError_):
            pack([bad], tmp_path / "bundle")


class TestLosslessNesting:
    def test_nested_archives_are_preserved_byte_for_byte(self, tmp_path):
        level1 = Path(pack(write_sources(tmp_path, PROGRAMS), tmp_path / "a"))
        assert archive_level(level1) == 1

        plain = write_sources(tmp_path, [FILLER] * 3, prefix="q")
        level2 = Path(pack([level1, *plain], tmp_path / "b"))
        assert archive_level(level2) == 2

        back1 = tmp_path / "back_a.9ar"
        extract(level2, [back1])
        assert back1.read_text(encoding="utf-8") == level1.read_text(encoding="utf-8")

        recovered = [tmp_path / f"rec{i}.s5" for i in range(4)]
        extract(back1, recovered)
        assert [canonical(p) for p in recovered] == PROGRAMS

        level3 = Path(pack([level2, *plain], tmp_path / "c"))
        assert archive_level(level3) == 3
        back2 = tmp_path / "back_b.99ar"
        back1_again = tmp_path / "back_a2.9ar"
        extract(level3, [back2])
        assert back2.read_text(encoding="utf-8") == level2.read_text(encoding="utf-8")
        extract(back2, [back1_again])
        assert back1_again.read_text(encoding="utf-8") == level1.read_text(encoding="utf-8")

        for archive in (level1, level2, level3):
            assert equivalent(rotate_text(archive.read_text(encoding="utf-8"), 4),
                              archive.read_text(encoding="utf-8"))
            for k in range(4):
                assert_runs_clean(run_s5(archive, tmp_path, f"nest_{archive.name}_{k}.s5"))
