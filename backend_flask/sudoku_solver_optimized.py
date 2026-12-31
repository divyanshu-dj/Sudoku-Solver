"""Preserve the Flask import path while using the same solver as FastAPI."""

import sys
from pathlib import Path

# Flask and gunicorn can start with backend_flask as the working directory.
if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend_fastAPI.solver_algo.sudoku_solver_optimized import (
    ALGORITHMS, DEFAULT_ALGORITHM, solve_sudoku, valid_grid,
)

__all__ = ["ALGORITHMS", "DEFAULT_ALGORITHM", "solve_sudoku", "valid_grid"]
