#pragma once

#include "sudoku.hpp"

#include <stdexcept>
#include <string_view>

namespace sudoku {
inline Board parse(std::string_view line) {
    if (line.size() != 81) throw std::invalid_argument("Expected exactly 81 cells");
    Board b{};
    for (int i = 0; i < 81; ++i) {
        const char x = line[i];
        if (x == '.') continue;
        if (x < '0' || x > '9') throw std::invalid_argument("Invalid grid character");
        b[i] = x - '0';
    }
    return b;
}

// The check is independent of the solvers and runs outside all timers.
inline bool valid(const Board& puzzle, const Board& result) {
    bool row[9][10]{}, col[9][10]{}, box[9][10]{};
    for (int i = 0; i < 81; ++i) {
        const int r = i / 9, c = i % 9, b = r / 3 * 3 + c / 3;
        const int digit = result[i];
        if (digit < 1 || digit > 9 || (puzzle[i] && digit != puzzle[i])) return false;
        if (row[r][digit] || col[c][digit] || box[b][digit]) return false;
        row[r][digit] = col[c][digit] = box[b][digit] = true;
    }
    return true;
}
}  // namespace sudoku
