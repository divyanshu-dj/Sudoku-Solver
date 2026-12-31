"""Exercise the two HTTP entry points with their in-process test clients."""

import json
from pathlib import Path
from unittest import TestCase

from fastapi.testclient import TestClient

from backend_fastAPI.main import app as fastapi_app
from backend_flask.app import app as flask_app
from benchmarks.benchmark_sudoku import validate
from benchmarks.sudoku_cases import PUZZLES, to_grid
from backend_fastAPI.solver_algo import bitmask, dlx


class ApiTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fast = TestClient(fastapi_app)
        cls.flask = flask_app.test_client()

    @classmethod
    def tearDownClass(cls):
        cls.fast.close()

    def post(self, data):
        fast = self.fast.post("/solve", json=data)
        flask = self.flask.post("/solve", json=data)
        self.assertEqual(fast.status_code, 200)
        self.assertEqual(flask.status_code, 200)
        self.assertEqual(fast.json(), flask.get_json())
        return fast.json()

    def test_verified_photo_clues(self):
        sample = Path(__file__).resolve().parents[1] / "images" / "5.json"
        data = json.loads(sample.read_text())
        result = self.post(data)
        self.assertTrue(result["solved"])
        validate(result["grid"], data["grid"])
        self.assertEqual(result["grid"][0], [2, 3, 5, 1, 4, 7, 9, 8, 6])
        for algorithm in ("bitmask", "mrv", "dlx"):
            self.assertEqual(self.post({**data, "algorithm": algorithm}), result)

    def test_selection_and_default(self):
        # Example 4 has multiple answers. Different searches can be distinguished.
        puzzle = to_grid(PUZZLES[3])
        for algorithm in ("bitmask", "mrv", "dlx"):
            expected = to_grid(PUZZLES[3])
            if algorithm == "dlx":
                dlx.solve_sudoku(expected)
            else:
                bitmask.solve_sudoku(expected, strategy="mrv" if algorithm == "mrv" else "row")
            result = self.post({"grid": puzzle, "algorithm": algorithm})
            self.assertEqual(result, {"solved": True, "grid": expected})
            if algorithm == "bitmask":
                self.assertEqual(self.post({"grid": puzzle}), result)

    def test_no_solution(self):
        puzzle = to_grid(PUZZLES[1])
        puzzle[0][6] = 3
        for algorithm in ("bitmask", "mrv", "dlx"):
            self.assertEqual(self.post({"grid": puzzle, "algorithm": algorithm}), {"solved": False})

    def test_malformed_requests(self):
        puzzle = to_grid(PUZZLES[0])
        invalid = [{}, {"grid": puzzle[:-1]}, {"grid": puzzle + [puzzle[0]]},
                   {"grid": [[]] * 9}, {"grid": puzzle, "algorithm": "unknown"}]
        for bad in (True, None, 10, -1, 2.1, "1"):
            grid = to_grid(PUZZLES[0])
            grid[0][2] = bad
            invalid.append({"grid": grid})
        for data in invalid:
            self.assertEqual(self.fast.post("/solve", json=data).status_code, 422)
            self.assertEqual(self.flask.post("/solve", json=data).status_code, 400)
