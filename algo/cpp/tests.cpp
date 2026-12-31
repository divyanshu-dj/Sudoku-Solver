#include "grid.hpp"

#include <algorithm>
#include <fstream>
#include <iostream>
#include <numeric>
#include <random>
#include <string>

using namespace sudoku;

void require(bool ok, const std::string& message) {
    if (!ok) throw std::runtime_error(message);
}

void check_solution(const Board& p, bool same) {
    Board first{};
    for (auto solve : {solve_bitmask, solve_dlx, solve_bitmask_mrv}) {
        auto b = p;
        require(solve(b) && valid(p, b), "Missing or invalid solution");
        if (same && first[0]) require(first == b, "Unexpected difference on a unique puzzle");
        first = b;
    }
}

void check_rejection(const Board& p) {
    for (auto solve : {solve_bitmask, solve_dlx, solve_bitmask_mrv}) {
        auto b = p;
        require(!solve(b) && b == p, "Rejected grid should be unchanged");
    }
}

int main() {
    try {
        for (const std::string suite : {"repo", "unique", "search"}) {
            std::ifstream f("../../benchmarks/cases/" + suite + ".txt");
            int n = 0;
            for (std::string s; f >> s; ++n) {
                const Board p = parse(s);
                check_solution(p, suite != "repo" || n < 2);
                if (suite == "repo" && n == 1) {
                    Board impossible = p;
                    impossible[6] = 3; // Legal locally, but impossible after search.
                    check_rejection(impossible);
                }
            }
            require(n == 8, "Expected eight inputs per original group");
        }

        Board blank{};
        check_solution(blank, false);
        for (int i : {4, 36, 10}) {
            Board bad{};
            bad[0] = bad[i] = 4;  // row, column and block conflicts
            check_rejection(bad);
        }
        blank[80] = 10;
        check_rejection(blank);
        blank[80] = 255;
        check_rejection(blank);
        for (std::string bad : {std::string(80, '0'), std::string(82, '0'), std::string(81, 'a')}) {
            bool rejected = false;
            try { (void)parse(bad); }
            catch (const std::invalid_argument&) { rejected = true; }
            require(rejected, "Accepted a malformed grid");
        }
        const auto solved = parse("534678912672195348198342567859761423426853791713924856961537284287419635345286179");
        check_solution(solved, true);
        std::mt19937 rng(3438);
        int order[81], digits[9];
        std::iota(order, order + 81, 0);
        std::iota(digits, digits + 9, 1);
        for (int k = 0; k < 240; ++k) {
            std::shuffle(order, order + 81, rng);
            std::shuffle(digits, digits + 9, rng);
            Board puzzle{};
            for (int i = 0; i < 24 + k % 45; ++i) {
                const int cell = order[i];
                puzzle[cell] = digits[solved[cell] - 1];
            }
            check_solution(puzzle, false);
        }
        std::cout << "Passed all three methods on 24 fixtures, 240 generated boards, "
                     "blank and solved boards, and invalid or impossible inputs.\n";
    } catch (const std::exception& e) {
        std::cerr << e.what() << '\n';
        return 1;
    }
}
