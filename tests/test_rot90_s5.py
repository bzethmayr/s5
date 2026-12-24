import subprocess
import sys
from pathlib import Path

import pytest

from rot90 import (
    embed_fourway,
    embed_program,
    embedded_turns,
    equivalent,
    fourway_grid,
    rotate_text,
    stack_fourway,
)
from s5 import WORD_MAP, Parser, tokenize

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "rot90" / "rot90.s5"
CAT_SOURCE = ROOT / "rot90" / "cat.s5"
FOURWAY_SOURCE = ROOT / "rot90" / "fourway.s5"
PROGRAM = "Set sets Set's sets Set's sets set set's'"
FOURWAY_PROGRAM = [WORD_MAP["Sets'"]] * 3


def run_s5(text, tmp_path, name="rotated.s5"):
    path = tmp_path / name
    path.write_text(text, encoding="utf-8", newline="\n")
    return subprocess.run(
        [sys.executable, "-m", "s5", str(path)],
        capture_output=True,
        text=True,
        cwd=str(ROOT),
    )


def assert_runs_clean(result):
    assert result.returncode == 0, result.stderr
    out = result.stdout.decode("utf-8", "replace") if isinstance(result.stdout, bytes) else result.stdout
    err = result.stderr.decode("utf-8", "replace") if isinstance(result.stderr, bytes) else result.stderr
    assert "error" not in out.lower()
    assert "error" not in err.lower()


def assert_nonempty_source(text):
    """Exclude the trivial blank-file solution: real content and at least one token."""
    assert text.strip(), "source must not be blank"
    assert any(
        word in WORD_MAP
        for k in range(4)
        for word in embedded_turns(text, k)
    ), "source must carry at least one S5 token in some orientation"


class TestEmbeddedProgram:
    def test_nonempty_constraint(self):
        assert_nonempty_source(SOURCE.read_text(encoding="utf-8"))
        assert_nonempty_source(CAT_SOURCE.read_text(encoding="utf-8"))
        assert_nonempty_source(FOURWAY_SOURCE.read_text(encoding="utf-8"))
        for blank in ("", "   \n\t  "):
            with pytest.raises(ValueError, match="at least one token"):
                embed_program(blank)

    def test_existing_examples_do_not_meet_nonempty_every_turn(self):
        for path in (SOURCE, CAT_SOURCE):
            counts = [
                len([w for w in embedded_turns(path.read_text(encoding="utf-8"), k) if w in WORD_MAP])
                for k in range(4)
            ]
            assert sorted(counts) == [0, 0, 0, max(counts)]
            assert max(counts) > 0

    def test_rot90_s5_file_runs_under_all_four_rotations(self, tmp_path):
        source = SOURCE.read_text(encoding="utf-8")
        assert_nonempty_source(source)
        turns_at_90 = None
        for k in range(4):
            rotated = rotate_text(source, turns=k)
            result = run_s5(rotated, tmp_path, name=f"rot_{k}.s5")
            assert_runs_clean(result)
            if k == 1:
                turns_at_90 = result.stdout.strip()
        assert turns_at_90 == "2"

    def test_embed_program_recovers_tokens_at_90_cw(self):
        grid = embed_program(PROGRAM)
        assert embedded_turns(grid, 1) == PROGRAM.split()
        # other orientations contain no valid S5 token sequence to execute
        for k in (0, 2, 3):
            tokens = embedded_turns(grid, k)
            assert all(word not in WORD_MAP for word in tokens)
            assert Parser(tokenize("\n".join(tokens))).parse_program() == []

    def test_four_rotations_return_padded_source(self):
        source = SOURCE.read_text(encoding="utf-8")
        turned = source
        for _ in range(4):
            turned = rotate_text(turned)
        assert equivalent(turned, source)

    def test_other_programs_can_be_embedded(self, tmp_path):
        for program in ["Sets' Sets' Sets'", "Set set Set's sets Set's sets set Set's sets"]:
            grid = embed_program(program)
            assert_nonempty_source(grid)
            assert embedded_turns(grid, 1) == program.split()
            for k in range(4):
                assert_runs_clean(run_s5(rotate_text(grid, turns=k), tmp_path))

    def test_embedded_cat_copies_bytes_after_90_cw_and_is_safe_in_all_turns(self, tmp_path):
        grid = CAT_SOURCE.read_text(encoding="utf-8")
        assert_nonempty_source(grid)
        assert embedded_turns(grid, 1) == (ROOT / "cat.s5").read_text(encoding="utf-8").split()
        sample = b"Hello, cat!\x00\xff\n"
        for k in range(4):
            path = tmp_path / f"cat_{k}.s5"
            path.write_text(rotate_text(grid, turns=k), encoding="utf-8", newline="\n")
            result = subprocess.run(
                [sys.executable, "-m", "s5", str(path)],
                input=sample,
                capture_output=True,
                cwd=str(ROOT),
            )
            assert_runs_clean(result)
            assert result.stdout == (sample if k == 1 else b"")

    def test_piped_orientations_are_not_mistaken_for_binary(self):
        source = SOURCE.read_text(encoding="utf-8")
        for k in range(4):
            result = subprocess.run(
                [sys.executable, "-m", "s5", "--repl"],
                input=rotate_text(source, turns=k),
                capture_output=True,
                text=True,
                cwd=str(ROOT),
            )
            assert_runs_clean(result)


class TestFourwayNonemptyEveryTurn:
    def test_fourway_source_matches_generator(self):
        source = FOURWAY_SOURCE.read_text(encoding="utf-8")
        assert source == fourway_grid()
        assert_nonempty_source(source)

    def test_every_rotation_runs_a_nonempty_program(self, tmp_path):
        source = FOURWAY_SOURCE.read_text(encoding="utf-8")
        for k in range(4):
            rotated = rotate_text(source, turns=k)
            words = embedded_turns(source, k)
            tokens = [WORD_MAP[w] for w in words if w in WORD_MAP]
            assert tokens == FOURWAY_PROGRAM
            instructions = Parser(tokens).parse_program()
            assert len(instructions) == 1

            result = run_s5(rotated, tmp_path, name=f"fourway_{k}.s5")
            assert_runs_clean(result)
            assert result.stdout.strip() == ""

            piped = subprocess.run(
                [sys.executable, "-m", "s5", "--repl"],
                input=rotated,
                capture_output=True,
                text=True,
                cwd=str(ROOT),
            )
            assert_runs_clean(piped)
            assert piped.stdout.strip() == "finished"

    def test_four_rotations_return_padded_source(self):
        source = FOURWAY_SOURCE.read_text(encoding="utf-8")
        turned = source
        for _ in range(4):
            turned = rotate_text(turned)
        assert equivalent(turned, source)


class TestRotationalStacking:
    LAYERS = [
        (
            "Sets' Sets' Sets'",
            PROGRAM,
            "Set set Set's sets Set's sets set Set's sets",
            "Sets' Sets' Sets' Sets' Sets' Sets'",
        ),
        (
            "Sets' Sets' Sets' Sets' Sets' Sets'",
            "Sets' Sets' Sets'",
            "Sets' Sets' Sets'",
            "Sets' Sets' Sets'",
        ),
    ]

    def test_four_blocks_embed_distinct_programs_per_rotation(self, tmp_path):
        grid = embed_fourway(self.LAYERS[0])
        for k in range(4):
            assert_nonempty_source(grid)
            assert [w for w in embedded_turns(grid, k) if w in WORD_MAP] == self.LAYERS[0][k].split()
            result = run_s5(rotate_text(grid, turns=k), tmp_path, name=f"stack4_{k}.s5")
            assert_runs_clean(result)
        assert equivalent(rotate_text(grid, turns=4), grid)

    def test_eight_blocks_stack_by_induction(self, tmp_path):
        grid = stack_fourway(self.LAYERS)
        for k in range(4):
            layers = self.LAYERS if k in (0, 1) else list(reversed(self.LAYERS))
            assert [w for w in embedded_turns(grid, k) if w in WORD_MAP] == [
                w for layer in layers for w in layer[k].split()
            ]
            result = run_s5(rotate_text(grid, turns=k), tmp_path, name=f"stack8_{k}.s5")
            assert_runs_clean(result)
        assert equivalent(rotate_text(grid, turns=4), grid)

    def test_one_shot_block_expresses_only_at_90_cw(self):
        block = embed_program("Sets' Sets' Sets'")
        assert len(block.splitlines()) == 5
        assert [w for w in embedded_turns(block, 1) if w in WORD_MAP] == ["Sets'"] * 3
        for k in (0, 2, 3):
            assert [w for w in embedded_turns(block, k) if w in WORD_MAP] == []
