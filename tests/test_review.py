"""Check that solving can suggest OCR corrections but cannot replace a clue."""

import unittest
import numpy as np

from backend_fastAPI.vision.v2.review import review
from benchmarks.sudoku_cases import PUZZLES


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.grid = np.array(list(map(int, PUZZLES[0])))
        self.scores = np.eye(10)[self.grid]

    def misread(self, position, digit):
        self.scores[position] *= .08
        self.scores[position, digit] = .92

    def test_clean_grid_is_not_filled_in(self):
        result = review(self.scores, 0)
        self.assertTrue(result["consistent"])
        self.assertEqual(result["grid"], self.grid.reshape(9, 9).tolist())
        self.assertFalse(result["suggestions"])

    def test_single_and_double_edits_are_only_suggestions(self):
        for i, wrong in [(0, 3), (4, 3)]:
            self.misread(i, wrong)
            result = review(self.scores, 90)
            self.assertFalse(result["consistent"])
            self.assertIn([0, i], result["lowConfidenceCells"])
            self.assertEqual(result["grid"][0][i], 3)
            self.assertEqual(result["rotation"], 90)
            corrected = np.array(result["grid"])
            for hint in result["suggestions"]:
                self.assertEqual(corrected[hint["row"], hint["col"]], hint["previous"])
                corrected[hint["row"], hint["col"]] = hint["digit"]
            np.testing.assert_array_equal(corrected.ravel(), self.grid)

    def test_ambiguous_correction_is_not_suggested(self):
        scores = np.eye(10)[np.zeros(81, int)]
        scores[:2] = 0
        scores[:2, 5] = .8
        scores[:2, 2] = .2
        result = review(scores, 0)
        self.assertFalse(result["consistent"])
        self.assertFalse(result["suggestions"])
        self.assertEqual(result["lowConfidenceCells"], [[0, 0], [0, 1]])
