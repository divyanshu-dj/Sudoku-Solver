#include "sudoku.hpp"

#include <cstring>

namespace sudoku {
namespace {
// 0 is the root. Headers 1..324 represent four groups of constraints.
// Each of the 729 cell-digit choices contributes four nodes to the matrix.
using Index = std::uint16_t;
constexpr int first = 1 + 4 * 81;
constexpr int nodes = first + 729 * 4;
constexpr std::uint8_t covered = 10;  // live column counts range from 0 to 9

struct Links {
    Index left[first]{}, right[first]{};
    Index up[nodes]{}, down[nodes]{};
    std::uint8_t size[first]{};
};

struct Template {
    Links empty;
    Index column[nodes]{};
    // The other three nodes in each four-node row, in circular order.
    // These horizontal row links are immutable. Reverse them to undo.
    Index other[nodes][3]{};

    constexpr Template() {
        for (int h = 0; h < first; ++h) {
            empty.left[h] = (h + first - 1) % first;
            empty.right[h] = (h + 1) % first;
            empty.up[h] = empty.down[h] = h;
        }
        empty.size[0] = covered;
        for (int choice = 0; choice < 729; ++choice) {
            const int cell = choice / 9, digit = choice % 9;
            const int r = cell / 9, c = cell % 9, box = 3 * (r / 3) + c / 3;
            const int headers[] = {1 + cell, 82 + 9 * r + digit,
                                   163 + 9 * c + digit, 244 + 9 * box + digit};
            const int base = first + choice * 4;
            for (int i = 0; i < 4; ++i) {
                const int h = headers[i], node = base + i;
                column[node] = h;
                for (int j = 0; j < 3; ++j)
                    other[node][j] = base + (i + j + 1) % 4;
                // Insert just above the column header in its vertical ring.
                empty.up[node] = empty.up[h];
                empty.down[node] = h;
                empty.down[empty.up[h]] = node;
                empty.up[h] = node;
                ++empty.size[h];
            }
        }
    }
};
constexpr Template table{};

class Matrix {
    Links l = table.empty;

    void cover(int h) {
        l.right[l.left[h]] = l.right[h];
        l.left[l.right[h]] = l.left[h];
        l.size[h] += covered;
        for (int row = l.down[h]; row != h; row = l.down[row]) {
            for (int node : table.other[row]) {
                l.down[l.up[node]] = l.down[node];
                l.up[l.down[node]] = l.up[node];
                --l.size[table.column[node]];
            }
        }
    }

    void uncover(int h) {
        // Removed nodes still remember both neighbors. Relink in reverse order.
        for (int row = l.up[h]; row != h; row = l.up[row]) {
            for (int j = 2; j >= 0; --j) {
                const int node = table.other[row][j];
                ++l.size[table.column[node]];
                l.up[l.down[node]] = l.down[l.up[node]] = node;
            }
        }
        l.right[l.left[h]] = l.left[l.right[h]] = h;
        l.size[h] -= covered;
    }

    int shortest_column() const {
        // Count 0 means a contradiction. Covered headers are outside 0..9.
        // Search by byte value to break ties in ascending header order.
        for (int n = 0; n <= 9; ++n) {
            const auto* p = static_cast<const std::uint8_t*>(
                std::memchr(l.size, n, sizeof l.size));
            if (p) return static_cast<int>(p - l.size);
        }
        return 0;
    }

public:
    bool add_clue(int choice) {
        const int base = first + 4 * choice;
        for (int i = 0; i < 4; ++i) {
            const int h = table.column[base + i];
            if (l.size[h] >= covered) return false;
            cover(h);
        }
        return true;
    }

    bool search(Board& board) {
        if (!l.right[0]) return true;
        const int h = shortest_column();
        if (!h || !l.size[h]) return false;
        cover(h);
        for (int row = l.down[h]; row != h; row = l.down[row]) {
            for (int node : table.other[row]) cover(table.column[node]);
            if (search(board)) {
                // Only write on the successful return path.
                const int choice = (row - first) / 4;
                board[choice / 9] = choice % 9 + 1;
                return true;
            }
            for (int j = 2; j >= 0; --j) uncover(table.column[table.other[row][j]]);
        }
        uncover(h);
        return false;
    }
};
}  // namespace

bool solve_dlx(Board& board) {
    Matrix matrix;
    for (int i = 0; i < 81; ++i) {
        const int digit = board[i];
        if (digit > 9) return false;
        if (digit && !matrix.add_clue(i * 9 + digit - 1)) return false;
    }
    return matrix.search(board);
}
}  // namespace sudoku
