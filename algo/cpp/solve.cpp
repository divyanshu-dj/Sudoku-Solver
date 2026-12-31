#include "grid.hpp"

#include <iostream>
#include <string>

int main(int argc, char** argv) {
    using namespace sudoku;
    const std::string arg = argc == 1 ? "bitmask" : (argc == 2 ? argv[1] : "");
    const Solver solve = arg == "bitmask" ? solve_bitmask :
                         arg == "dlx" ? solve_dlx :
                         arg == "mrv" ? solve_bitmask_mrv : nullptr;
    if (!solve) {
        std::cerr << "Usage: sudoku [bitmask|dlx|mrv] < grids.txt\n";
        return 2;
    }
    int status = 0;
    for (std::string line; std::getline(std::cin, line); ) {
        if (!line.empty() && line.back() == '\r') line.pop_back();
        if (line.empty() || line.front() == '#') continue;
        try {
            const auto puzzle = parse(line);
            auto board = puzzle;
            if (!solve(board)) {
                std::cout << "No solution\n";
                status = 1;
                continue;
            }
            if (!valid(puzzle, board)) throw std::logic_error("Invalid solution");
            for (auto digit : board) std::cout << static_cast<int>(digit);
            std::cout << '\n';
        } catch (const std::invalid_argument& e) {
            std::cerr << e.what() << '\n';
            status = 2;
        }
    }
    return status;
}
