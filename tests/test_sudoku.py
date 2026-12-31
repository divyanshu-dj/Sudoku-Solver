"""Run with python3 -m unittest tests.test_sudoku from the repository root."""

from copy import deepcopy
from random import Random
import unittest
from unittest.mock import patch

from benchmarks.benchmark_sudoku import solvers, validate
from benchmarks.sudoku_cases import PUZZLES, SUITES, count_solutions, to_grid, verify_cases
from backend_fastAPI.solver_algo import dlx, sudoku_solver_optimized as solver


def snapshot(matrix):
    return (matrix.left[:], matrix.right[:], matrix.up[:], matrix.down[:],
            matrix.count[:], matrix.solution[:])


class LinkTests(unittest.TestCase):
    def test_exact_cover_structure(self):
        matrix = dlx._Matrix()
        self.assertEqual(len(matrix.count), 325)
        self.assertEqual(len(matrix.down), 325 + 4 * 729)
        for h in range(1, 325):
            node = h
            for _ in range(9):
                self.assertEqual(matrix.up[matrix.down[node]], node)
                node = matrix.down[node]
                self.assertEqual(dlx._COLUMN[node], h)
            self.assertEqual(matrix.down[node], h)
        for choice in range(729):
            first = 325 + 4 * choice
            for node in range(first, first + 4):
                self.assertEqual(dlx._LEFT[dlx._RIGHT[node]], node)
                self.assertEqual(set(dlx._OTHERS[node]) | {node}, set(range(first, first + 4)))
            self.assertEqual(tuple(dlx._COLUMN[first:first + 4]), dlx._columns(choice))

    def test_nested_cover_uncover_restores_all_arrays(self):
        matrix = dlx._Matrix()
        initial = snapshot(matrix)
        chosen = []
        for cell, char in enumerate(PUZZLES[0]):
            if char != "0":
                choice = cell * 9 + int(char) - 1
                self.assertTrue(matrix.add_clue(choice))
                chosen.extend(dlx._columns(choice))
        self.assertEqual(len(chosen), 120)
        for h in reversed(chosen):
            matrix.uncover(h)
        self.assertEqual(snapshot(matrix), initial)

    def test_failed_search_restores_the_clue_state(self):
        # R1C7 = 3 in example 2 leads to a contradiction only after search.
        s = PUZZLES[1][:6] + "3" + PUZZLES[1][7:]
        self.assertEqual(count_solutions(to_grid(s)), 0)
        matrix = dlx._Matrix()
        for cell, char in enumerate(s):
            if char != "0":
                self.assertTrue(matrix.add_clue(cell * 9 + int(char) - 1))
        before = snapshot(matrix)
        self.assertNotIn(0, matrix.count)
        self.assertFalse(matrix.search())
        self.assertEqual(snapshot(matrix), before)
        grid = to_grid(s)
        self.assertIs(dlx.solve_sudoku(grid), False)
        self.assertEqual(grid, to_grid(s))


class SolverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.methods = solvers()

    def test_reproduce_fixtures_and_solution_counts(self):
        verify_cases()

    def test_all_benchmark_puzzles(self):
        for suite, cases in SUITES.items():
            for n, s in enumerate(cases, 1):
                original = to_grid(s)
                unique = count_solutions(original) == 1
                expected = None
                for name, solve in self.methods.items():
                    with self.subTest(suite=suite, puzzle=n, solver=name):
                        board = deepcopy(original)
                        self.assertIs(solve(board), True)
                        validate(board, original)
                        if unique and expected is not None:
                            self.assertEqual(board, expected)
                        expected = board

    def test_dispatch_and_python_fallback(self):
        self.assertEqual(solver.DEFAULT_ALGORITHM, "bitmask")
        for cases in SUITES.values():
            for s in cases:
                for algorithm in solver.ALGORITHMS:
                    board = to_grid(s)
                    expected = to_grid(s)
                    with patch.object(solver, "_native", None):
                        self.assertTrue(solver.solve_sudoku(expected, algorithm))
                    self.assertTrue(solver.solve_sudoku(board, algorithm))
                    self.assertEqual(board, expected)
                    if algorithm == "bitmask":
                        default = to_grid(s)
                        self.assertTrue(solver.solve_sudoku(default))
                        self.assertEqual(default, board)

    def test_invalid_values_do_not_wrap_or_mutate(self):
        with self.assertRaises(ValueError):
            solver.solve_sudoku(to_grid(PUZZLES[0]), "unknown")
        for name in solver.ALGORITHMS:
            for value in (-1, 256, 257, True, "1", None, 1):
                board = to_grid(PUZZLES[0])
                board[0][2] = value
                original = deepcopy(board)
                self.assertFalse(solver.solve_sudoku(board, name))
                self.assertEqual(original, board)

    def test_generated_boards(self):
        rng = Random(3438)
        solutions = [to_grid(s) for s in PUZZLES]
        for grid in solutions:
            self.assertTrue(self.methods["Row order"](grid))
        for i in range(240):
            digits = rng.sample(range(1, 10), 9)
            grid = solutions[i % len(solutions)]
            kept = set(rng.sample(range(81), rng.randint(24, 68)))
            puzzle = [[digits[grid[r][c] - 1] if 9 * r + c in kept else 0
                       for c in range(9)] for r in range(9)]
            for name, solve in self.methods.items():
                with self.subTest(puzzle=i, solver=name):
                    board = deepcopy(puzzle)
                    self.assertIs(solve(board), True)
                    validate(board, puzzle)

    def test_blank_and_completed(self):
        grid = [[0] * 9 for _ in range(9)]
        self.assertIs(dlx.solve_sudoku(grid), True)
        validate(grid, [[0] * 9 for _ in range(9)])
        solved = deepcopy(grid)
        self.assertIs(dlx.solve_sudoku(grid), True)
        self.assertEqual(grid, solved)

    def test_reject_invalid_or_impossible_grids_without_mutation(self):
        bad = [None, [], [[0] * 9] * 8, [[0] * 9] * 10,
               [[0] * 8] * 9, [[0] * 10] * 9, [None] * 9]
        for value in (None, -1, 10, 4.5, "2", True, 1):  # 1 is unsatisfiable
            grid = to_grid(PUZZLES[0])
            grid[0][2] = value
            bad.append(grid)
        for r, c in ((0, 4), (4, 0), (1, 1)):
            grid = [[0] * 9 for _ in range(9)]
            grid[0][0] = grid[r][c] = 4
            bad.append(grid)
        for grid in bad:
            before = deepcopy(grid)
            self.assertIs(dlx.solve_sudoku(grid), False)
            self.assertEqual(grid, before)


if __name__ == "__main__":
    unittest.main()
