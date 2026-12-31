#include "sudoku.hpp"

#include <bit>

namespace sudoku {
namespace {
using Mask = std::uint16_t;
using State = std::array<Mask, 81>;
constexpr Mask full = 0x1ff;

// Compute each row, column, box and the 20 distinct peers of every cell once.
struct Layout {
    int units[27][9]{};
    int peers[81][20]{};

    constexpr Layout() {
        for (int i = 0; i < 81; ++i) {
            const int r = i / 9, c = i % 9;
            units[r][c] = units[9 + c][r] = i;
            units[18 + 3 * (r / 3) + c / 3][3 * (r % 3) + c % 3] = i;
            int n = 0;
            for (int j = 0; j < 81; ++j) {
                const int y = j / 9, x = j % 9;
                if (i != j && (y == r || x == c || (y / 3 == r / 3 && x / 3 == c / 3)))
                    peers[i][n++] = j;
            }
        }
    }
};
constexpr Layout layout{};

struct Pending {
    // Each cell can become a singleton only once during propagation.
    int cells[81];
    int size = 0;

    bool propagate(State& masks) {
        while (size) {
            const int cell = cells[--size];
            const Mask bit = masks[cell];
            for (int i : layout.peers[cell]) {
                if (!(masks[i] & bit)) continue;
                masks[i] ^= bit;
                if (!masks[i]) return false;
                if (std::has_single_bit(masks[i])) cells[size++] = i;
            }
        }
        return true;
    }
};

// A digit with only one possible location in a unit must go there.
bool hidden_singles(State& masks, bool& changed) {
    changed = false;
    for (;;) {
        Pending pending;
        for (const auto& unit : layout.units) {
            Mask seen = 0, repeated = 0;
            for (int i : unit) {
                repeated |= seen & masks[i];
                seen |= masks[i];
            }
            if (seen != full) return false;
            const Mask unique = seen ^ repeated;
            if (!unique) continue;
            for (int i : unit) {
                const Mask forced = masks[i] & unique;
                if (!forced) continue;
                if (!std::has_single_bit(forced)) return false;
                if (forced != masks[i]) {
                    masks[i] = forced;
                    pending.cells[pending.size++] = i;
                }
            }
        }
        if (!pending.size) return true;
        changed = true;
        if (!pending.propagate(masks)) return false;
    }
}

template<bool mrv>
bool search(State& masks, int start, bool check_hidden) {
    if constexpr (mrv) {
        // As in the Python variant, defer unproductive scans until a retry.
        if (check_hidden && !hidden_singles(masks, check_hidden)) return false;
    }
    int cell = start;
    while (cell < 81 && std::has_single_bit(masks[cell])) ++cell;
    if (cell == 81) return true;

    int next = cell + 1;
    if constexpr (mrv) {
        next = cell;
        int fewest = std::popcount(masks[cell]);
        for (int i = cell + 1; fewest > 2 && i < 81; ++i) {
            const int n = std::popcount(masks[i]);
            if (n > 1 && n < fewest) {
                cell = i;
                fewest = n;
            }
        }
    }
    Mask choices = masks[cell];
    while (choices) {
        const Mask bit = choices & -choices;
        choices ^= bit;
        State branch = masks;
        branch[cell] = bit;
        Pending pending;
        pending.cells[pending.size++] = cell;
        if (pending.propagate(branch) && search<mrv>(branch, next, check_hidden)) {
            masks = branch;
            return true;
        }
        check_hidden = mrv;
    }
    return false;
}

template<bool mrv>
bool solve(Board& board) {
    State masks;
    masks.fill(full);
    Pending pending;
    for (int i = 0; i < 81; ++i) {
        const int value = board[i];
        if (value > 9) return false;
        if (value) {
            masks[i] = Mask(1u << (value - 1));
            pending.cells[pending.size++] = i;
        }
    }
    if (!pending.propagate(masks) || !search<mrv>(masks, 0, mrv)) return false;
    for (int i = 0; i < 81; ++i) board[i] = std::bit_width(masks[i]);
    return true;
}
}  // namespace

bool solve_bitmask(Board& board) { return solve<false>(board); }
bool solve_bitmask_mrv(Board& board) { return solve<true>(board); }
}  // namespace sudoku
