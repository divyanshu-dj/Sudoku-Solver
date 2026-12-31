"""Shared /solve entry point for FastAPI and Flask."""

import ctypes
import logging
from pathlib import Path
from typing import Literal

from . import bitmask, dlx

Algorithm = Literal["bitmask", "mrv", "dlx"]
# IDs match the C entry point in algo/cpp/library.cpp.
_NATIVE_IDS = {"bitmask": 0, "mrv": 1, "dlx": 2}
ALGORITHMS = tuple(_NATIVE_IDS)
DEFAULT_ALGORITHM: Algorithm = "bitmask"
_Cells = ctypes.c_uint8 * 81


def _load_native():
    # Build once with make -C algo/cpp shared. No compiler is needed at startup.
    library = Path(__file__).resolve().with_name("libsudoku.so")
    if not library.is_file():
        return None
    try:
        solve = ctypes.CDLL(str(library)).sudoku_solve
    except (OSError, AttributeError) as error:
        logging.getLogger(__name__).warning("Using Python solvers: %s", error)
        return None
    solve.argtypes = [ctypes.POINTER(ctypes.c_uint8), ctypes.c_int]
    solve.restype = ctypes.c_int
    return solve


_native = _load_native()


def valid_grid(board):
    # Check before narrowing to uint8. In Python, bool is a subclass of int.
    return (
        isinstance(board, list) and len(board) == 9
        and all(isinstance(row, list) and len(row) == 9 for row in board)
        and all(type(value) is int and 0 <= value <= 9 for row in board for value in row)
    )


def solve_sudoku(board, algorithm: Algorithm = DEFAULT_ALGORITHM):
    """Fill the first solution in place. Leave invalid or impossible grids intact."""
    if algorithm not in ALGORITHMS:
        raise ValueError(f"Unknown Sudoku algorithm: {algorithm}")
    if not valid_grid(board):
        return False

    if _native is None:
        if algorithm == "dlx":
            return dlx.solve_sudoku(board)
        return bitmask.solve_sudoku(board, strategy="mrv" if algorithm == "mrv" else "row")

    cells = _Cells(*(value for row in board for value in row))
    if not _native(cells, _NATIVE_IDS[algorithm]):
        return False
    board[:] = [cells[i:i + 9] for i in range(0, 81, 9)]
    return True
