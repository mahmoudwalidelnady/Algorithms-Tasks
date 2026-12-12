"""Unit tests for the Word Ladder BFS solver."""

from __future__ import annotations

import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from word_ladder import (
    DEFAULT_DICT_PATH,
    WordLadderSolver,
    generate_fallback_dictionary,
    main,
)


def _is_valid_ladder(path: list[str], dictionary: set[str]) -> bool:
    """Verify every word is in the dictionary and adjacent words differ by 1 letter."""
    if not path:
        return False
    for word in path:
        if word not in dictionary:
            return False
    for a, b in zip(path, path[1:]):
        if len(a) != len(b):
            return False
        diffs = sum(1 for ca, cb in zip(a, b) if ca != cb)
        if diffs != 1:
            return False
    return True


class TestWordLadderSolver(unittest.TestCase):
    """Tests covering shortest-path optimality, edge cases, and dictionary loading."""

    def setUp(self) -> None:
        self.small_words = [
            "hit",
            "hot",
            "dot",
            "dog",
            "lot",
            "log",
            "cog",
            "cat",
            "cot",
            "bat",
            "bar",
            "zzz",
            "word",
            "cold",
            "wold",
            "ward",
            "warm",
        ]
        self.solver = WordLadderSolver(self.small_words)

    def test_valid_shortest_path_prefers_shorter_route(self) -> None:
        # Both hit->hot->cot->cog (3 steps) and hit->hot->dot->dog->cog (4 steps) exist.
        # BFS must return the 3-step (4-word) shortest path.
        result = self.solver.solve("hit", "cog")
        self.assertTrue(result.found)
        self.assertEqual(result.path, ["hit", "hot", "cot", "cog"])
        self.assertEqual(result.steps, 3)
        self.assertTrue(_is_valid_ladder(result.path, set(self.small_words)))

    def test_valid_shortest_path_without_shortcut(self) -> None:
        words = ["hit", "hot", "dot", "dog", "lot", "log", "cog"]
        solver = WordLadderSolver(words)
        path = solver.find_shortest_ladder("hit", "cog")
        self.assertIsNotNone(path)
        assert path is not None
        self.assertEqual(len(path), 5)
        self.assertEqual(path[0], "hit")
        self.assertEqual(path[-1], "cog")
        self.assertTrue(_is_valid_ladder(path, set(words)))

    def test_case_insensitivity_and_whitespace(self) -> None:
        path = self.solver.find_shortest_ladder("  COLD ", "WaRm\n")
        self.assertEqual(path, ["cold", "wold", "word", "ward", "warm"])

    def test_identical_start_and_end_words(self) -> None:
        result = self.solver.solve("hit", "hit")
        self.assertTrue(result.found)
        self.assertEqual(result.path, ["hit"])
        self.assertEqual(result.steps, 0)

    def test_unreachable_words_returns_none(self) -> None:
        # "zzz" is in the dictionary and has length 3, but shares no 1-letter neighbors.
        result = self.solver.solve("hit", "zzz")
        self.assertFalse(result.found)
        self.assertIsNone(result.path)
        self.assertIsNone(result.steps)

    def test_mismatched_word_lengths_raises_value_error(self) -> None:
        with self.assertRaises(ValueError) as ctx:
            self.solver.find_shortest_ladder("hit", "warm")
        self.assertIn("lengths", str(ctx.exception).lower())

    def test_start_or_end_word_not_in_dictionary_raises_value_error(self) -> None:
        with self.assertRaises(ValueError) as start_ctx:
            self.solver.find_shortest_ladder("xyz", "cog")
        self.assertIn("start word", str(start_ctx.exception).lower())

        with self.assertRaises(ValueError) as end_ctx:
            self.solver.find_shortest_ladder("hit", "xyz")
        self.assertIn("end word", str(end_ctx.exception).lower())

    def test_invalid_empty_or_non_alpha_inputs_raise_value_error(self) -> None:
        for bad in ("", "   ", "h1t", "hi-t"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    self.solver.find_shortest_ladder(bad, "cog")

    def test_wildcard_neighbor_lookup(self) -> None:
        neighbors = set(self.solver.neighbors("hot"))
        self.assertEqual(neighbors, {"hit", "dot", "lot", "cot"})
        self.assertNotIn("hot", neighbors)

    def test_project_dictionary_classic_ladders(self) -> None:
        self.assertTrue(DEFAULT_DICT_PATH.is_file(), "words.txt should exist in task4_word_ladder")
        solver = WordLadderSolver.from_file(DEFAULT_DICT_PATH, allow_fallback=False)
        self.assertGreaterEqual(solver.word_count, 5000)
        dict_set = set(DEFAULT_DICT_PATH.read_text(encoding="utf-8").splitlines())

        for start, end in [("hit", "cog"), ("cold", "warm"), ("lead", "gold"), ("stone", "money")]:
            with self.subTest(start=start, end=end):
                path = solver.find_shortest_ladder(start, end)
                self.assertIsNotNone(path)
                assert path is not None
                self.assertEqual(path[0], start)
                self.assertEqual(path[-1], end)
                self.assertTrue(_is_valid_ladder(path, dict_set))

    def test_offline_fallback_creates_and_loads_dictionary(self) -> None:
        fallback_words = generate_fallback_dictionary()
        self.assertGreater(len(fallback_words), 1000)

        with tempfile.TemporaryDirectory() as tmpdir:
            missing_path = Path(tmpdir) / "words.txt"
            solver = WordLadderSolver.from_file(missing_path, allow_fallback=True)
            self.assertTrue(missing_path.is_file())
            self.assertEqual(solver.find_shortest_ladder("lead", "gold"), ["lead", "load", "goad", "gold"])

    def test_missing_custom_dictionary_raises_file_not_found(self) -> None:
        with self.assertRaises(FileNotFoundError):
            WordLadderSolver.from_file(Path("nonexistent_dict_12345.txt"), allow_fallback=False)

    def test_cli_single_query_and_error_handling(self) -> None:
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            exit_code = main(["--start", "lead", "--end", "gold"])
        self.assertEqual(exit_code, 0)
        self.assertIn("lead -> load -> goad -> gold", stdout.getvalue())

        stderr = io.StringIO()
        with redirect_stderr(stderr):
            bad_code = main(["--start", "lead", "--end", "stone"])
        self.assertEqual(bad_code, 1)
        self.assertIn("lengths", stderr.getvalue().lower())


if __name__ == "__main__":
    unittest.main(verbosity=2)
