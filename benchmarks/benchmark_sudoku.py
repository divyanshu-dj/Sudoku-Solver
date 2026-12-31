"""Compare Python implementations without loading the optional C++ library.

    python3 -m benchmarks.benchmark_sudoku --csv python-results.csv
    python3 -m benchmarks.benchmark_sudoku --suite repo
"""

import argparse
import csv
from functools import partial
from pathlib import Path
import platform
from statistics import median, quantiles
from time import perf_counter_ns

from backend_fastAPI.solver_algo import bitmask, dlx
from . import original
from .sudoku_cases import SUITES, count_solutions, to_grid


def solvers():
    return {
        "GitHub original": original.solve_sudoku,
        "Row order": bitmask.solve_sudoku,
        "MRV + hidden singles": partial(bitmask.solve_sudoku, strategy="mrv"),
        "Algorithm X + DLX": dlx.solve_sudoku,
    }


def validate(grid, original):
    digits = set(range(1, 10))
    if len(grid) != 9 or any(len(row) != 9 for row in grid):
        raise ValueError("Invalid output shape")
    for row, clues in zip(grid, original):
        if any(type(x) is not int for x in row) or set(row) != digits:
            raise ValueError("Invalid row")
        if any(a and a != b for a, b in zip(clues, row)):
            raise ValueError("Clue changed")
    if any(set(col) != digits for col in zip(*grid)):
        raise ValueError("Invalid column")
    for r in (0, 3, 6):
        for c in (0, 3, 6):
            box = {grid[r + i][c + j] for i in range(3) for j in range(3)}
            if box != digits:
                raise ValueError("Invalid box")


def reference(puzzle, original):
    """Compare completions exactly only when the solution is unique."""
    n = count_solutions(puzzle)
    if n == 0:
        raise ValueError("Unsolvable benchmark fixture")
    if n > 1:
        return None
    expected = [row[:] for row in puzzle]
    if not original(expected):
        raise ValueError("Original solver rejected a solvable board")
    validate(expected, puzzle)
    return expected


def measure(solve, puzzle, expected, repetitions):
    copies = [[row[:] for row in puzzle] for _ in range(repetitions)]
    start = perf_counter_ns()
    for board in copies:
        if solve(board) is not True:
            raise ValueError("Solver rejected a solvable example")
    elapsed = perf_counter_ns() - start
    for board in copies:
        validate(board, puzzle)
        if expected is not None and board != expected:
            raise ValueError("Solvers disagree on a unique puzzle")
    return elapsed / repetitions / 1_000_000


def benchmark(methods, cases, rounds, repetitions):
    puzzles = [to_grid(s) for s in cases]
    expected = [reference(p, methods["GitHub original"]) for p in puzzles]
    samples = {name: [] for name in methods}
    order = list(methods)
    for r in range(rounds + 1):
        for name in order:
            times = [
                measure(methods[name], puzzle, answer, repetitions)
                for puzzle, answer in zip(puzzles, expected)
            ]
            if r:  # discard a full warm-up round
                samples[name].append(times)
        order = order[1:] + order[:1]
    return samples, expected


def report(suite, samples, expected, repetitions):
    records = []
    unique = sum(answer is not None for answer in expected)
    print(f"\n{suite}  |  {len(expected)} puzzles, {unique} unique solutions")
    print(f"{'Solver':<23} {'Batch ms':>10} {'vs original':>13} {'Puzzle 2 ms':>13}")
    baseline = median(map(sum, samples["GitHub original"]))
    for name, series in samples.items():
        totals = [sum(round_times) for round_times in series]
        total = median(totals)
        second = median(times[1] for times in series)
        print(f"{name:<23} {total:10.3f} {baseline/total:12.2f}x {second:13.3f}")
        for i, values in enumerate([totals, *zip(*series)]):
            if len(values) > 1:
                q1, _, q3 = quantiles(values, method="inclusive")
            else:
                q1 = q3 = values[0]
            status = "batch" if i == 0 else ("unique" if expected[i - 1] else "multiple")
            records.append([
                suite, name, i or "all", status, repetitions,
                *(f"{t:.6f}" for t in (median(values), q1, q3, *values)),
            ])
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", choices=["all", *SUITES], default="all")
    parser.add_argument("--rounds", type=int, default=15)
    parser.add_argument("--repetitions", type=int, default=40)
    parser.add_argument("--csv", type=Path, help="Save per-round and median times")
    args = parser.parse_args()
    if min(args.rounds, args.repetitions) < 1:
        parser.error("Rounds and repetitions must be positive")

    methods = solvers()
    print(platform.python_implementation(), platform.python_version(), platform.machine())
    print(f"Median of {args.rounds} rounds, {args.repetitions} solves per puzzle per round.")
    print("One warm-up round excluded. Times in milliseconds. Higher speedup is better.")
    records = []
    for suite, cases in SUITES.items():
        if args.suite not in ("all", suite):
            continue
        samples, expected = benchmark(methods, cases, args.rounds, args.repetitions)
        records.extend(report(suite, samples, expected, args.repetitions))
    if args.csv:
        with args.csv.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["suite", "solver", "puzzle", "solution_type", "repetitions",
                             "median_ms", "q1_ms", "q3_ms",
                             *(f"round_{r + 1}_ms" for r in range(args.rounds))])
            writer.writerows(records)
    print("\nAll returned grids validated.")


if __name__ == "__main__":
    main()
