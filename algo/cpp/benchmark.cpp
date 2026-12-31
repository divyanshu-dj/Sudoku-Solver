#include "grid.hpp"

#include <algorithm>
#include <chrono>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <numeric>
#include <random>
#include <string>
#include <vector>

namespace fs = std::filesystem;
using namespace sudoku;
using Clock = std::chrono::steady_clock;

namespace {
constexpr Solver methods[] = {solve_bitmask, solve_dlx, solve_bitmask_mrv};
constexpr const char* names[] = {"bitmask", "dlx", "mrv"};
using Times = std::array<double, 3>;

std::vector<Board> read_cases(const fs::path& input) {
    std::ifstream f(input);
    if (!f) throw std::runtime_error("Could not open " + input.string());
    std::vector<Board> cases;
    for (std::string line; std::getline(f, line); ) {
        if (!line.empty() && line.back() == '\r') line.pop_back();
        if (!line.empty() && line.front() != '#') cases.push_back(parse(line));
    }
    if (cases.empty() || f.bad()) throw std::runtime_error("Missing or unreadable grid data");
    return cases;
}

void check(const Board& input, const Board& output, bool ok, int method, int id) {
    if (!ok || !valid(input, output))
        throw std::runtime_error(std::string(names[method]) +
                                 " failed validation on puzzle " + std::to_string(id + 1));
}

void run(const fs::path& input, const fs::path& outdir) {
    const auto boards = read_cases(input);
    const std::string suite = input.stem().string();
    const int n = static_cast<int>(boards.size());
    const int rounds = n <= 24 ? 15 : (n <= 2000 ? 9 : 3);
    const int repeats = n <= 8 ? 40 : (n <= 24 ? 8 : 1);
    std::vector<int> order(n);
    std::iota(order.begin(), order.end(), 0);
    std::mt19937 rng(3438);
    std::vector<std::vector<Times>> samples(rounds, std::vector<Times>(n));
    std::vector<Board> first_answers(n);
    std::vector<bool> agree(n, true);
    std::cout << suite << " (" << n << " puzzles, " << rounds << " rounds x "
              << repeats << ")\n" << std::flush;

    for (int id = 0; id < std::min(n, 32); ++id) {
        for (int m = 0; m < 3; ++m) {
            Board copy = boards[id];
            const bool ok = methods[m](copy);
            check(boards[id], copy, ok, m, id);
        }
    }
    for (int r = 0; r < rounds; ++r) {
        Times totals{};
        for (int rep = 0; rep < repeats; ++rep) {
            // Mix puzzles in the same order for all methods. Rotate the
            // method that goes first to spread out thermal and scheduling effects.
            std::shuffle(order.begin(), order.end(), rng);
            for (int pos = 0; pos < n; ++pos) {
                const int id = order[pos];
                for (int slot = 0; slot < 3; ++slot) {
                    const int m = (slot + pos + rep + r) % 3;
                    Board output = boards[id];
                    const auto start = Clock::now();
                    const bool solved = methods[m](output);
                    const auto stop = Clock::now();
                    const double us = std::chrono::duration<double, std::micro>(stop - start).count();
                    check(boards[id], output, solved, m, id);
                    if (r == 0 && rep == 0 && slot == 0) first_answers[id] = output;
                    if (output != first_answers[id]) agree[id] = false;
                    totals[m] += us;
                    samples[r][id][m] += us;
                }
            }
        }
        std::cout << "  round " << r+1 << ", us/puzzle";
        for (int m = 0; m < 3; ++m)
            std::cout << "  " << names[m] << " " << std::fixed << std::setprecision(3)
                      << totals[m] / repeats / n;
        std::cout << '\n' << std::flush;
    }

    std::ofstream csv(outdir / (suite + ".csv"));
    csv << "puzzle,round,repeats,bitmask_us,dlx_us,mrv_us,same_answer\n"
        << std::fixed << std::setprecision(6);
    for (int i = 0; i < n; ++i) {
        for (int r = 0; r < rounds; ++r) {
            csv << i + 1 << ',' << r + 1 << ',' << repeats;
            for (double t : samples[r][i]) csv << ',' << t / repeats;
            csv << ',' << agree[i] << '\n';
        }
    }
    csv.close();
    if (!csv) throw std::runtime_error("Could not write benchmark data");
    std::cout << "  All outputs valid. Same answer on "
              << std::count(agree.begin(), agree.end(), true) << "/" << n << ".\n";
}
}  // namespace

int main(int argc, char** argv) {
    if (argc < 3) {
        std::cerr << "Usage: benchmark OUTPUT_DIRECTORY PUZZLES.txt ...\n";
        return 2;
    }
    try {
        fs::create_directories(argv[1]);
        for (int i = 2; i < argc; ++i) run(argv[i], argv[1]);
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
