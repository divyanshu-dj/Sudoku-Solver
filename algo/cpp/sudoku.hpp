#pragma once

#include <array>
#include <cstdint>

namespace sudoku {
using Board = std::array<std::uint8_t, 81>;  // row major, 0 is an empty cell
using Solver = bool (*)(Board&);

// Each solver returns the first solution in place. On failure the board
// stays unchanged. All mutable search state is local to each call.
bool solve_bitmask(Board& board);
bool solve_dlx(Board& board);
bool solve_bitmask_mrv(Board& board);  // optional second cell-selection policy
}  // namespace sudoku
