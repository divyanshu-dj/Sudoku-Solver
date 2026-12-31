#include "sudoku.hpp"

#include <algorithm>

// C ABI for ctypes. The caller supplies 81 bytes and gets the result in place.
// The numeric IDs below are private to the Python binding.
extern "C" int sudoku_solve(std::uint8_t* cells, int algorithm) {
    constexpr sudoku::Solver solvers[] = {
        sudoku::solve_bitmask, sudoku::solve_bitmask_mrv, sudoku::solve_dlx
    };
    if (!cells || algorithm < 0 || algorithm >= 3) return 0;
    sudoku::Board board;
    std::copy_n(cells, board.size(), board.begin());
    if (!solvers[algorithm](board)) return 0;
    std::copy(board.begin(), board.end(), cells);
    return 1;
}
