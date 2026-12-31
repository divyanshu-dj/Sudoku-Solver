"""Fixed benchmarks and an independent check of each puzzle's solution count.

Only the first eight cases come from GitHub. The other groups were generated
from completions of those grids. Run this module to reproduce and verify them.
"""

from pathlib import Path
from random import Random

from backend_fastAPI.solver_algo.bitmask import solve_sudoku


CASES = Path(__file__).with_name("cases")
SUITES = {
    name: tuple((CASES / f"{name}.txt").read_text().splitlines())
    for name in ("repo", "unique", "search")
}
PUZZLES, UNIQUE, SEARCH = SUITES.values()
SEARCH_SEEDS = (24, 25, 10, 19, 44, 29, 14, 15)


def to_grid(s):
    if len(s) != 81 or any(c not in "0123456789" for c in s):
        raise ValueError("A grid must be 81 digits long")
    return [list(map(int, s[i:i + 9])) for i in range(0, 81, 9)]


def count_solutions(grid):
    """Return 0, 1, or 2 (meaning two or more) via independent bitmask search."""
    rows, cols, boxes = [0] * 9, [0] * 9, [0] * 9
    blanks = []
    for r in range(9):
        for c in range(9):
            b = 3 * (r // 3) + c // 3
            value = grid[r][c]
            if value == 0:
                blanks.append((r, c, b))
                continue
            bit = 1 << (value - 1)
            if bit & (rows[r] | cols[c] | boxes[b]):
                return 0
            rows[r] |= bit
            cols[c] |= bit
            boxes[b] |= bit

    def count(start, limit):
        if start == len(blanks):
            return 1
        fewest = 10
        for i in range(start, len(blanks)):
            r, c, b = blanks[i]
            choices = 511 & ~(rows[r] | cols[c] | boxes[b])
            n = choices.bit_count()
            if not n:
                return 0
            if n < fewest:
                fewest, best, mask = n, i, choices
                if n == 1:
                    break

        blanks[start], blanks[best] = blanks[best], blanks[start]
        r, c, b = blanks[start]
        total = 0
        while mask and total < limit:
            bit = mask & -mask
            mask ^= bit
            rows[r] |= bit
            cols[c] |= bit
            boxes[b] |= bit
            total += count(start + 1, limit - total)
            rows[r] ^= bit
            cols[c] ^= bit
            boxes[b] ^= bit
        blanks[start], blanks[best] = blanks[best], blanks[start]
        return total

    return count(0, 2)


def make_unique(puzzle, seed):
    board = [row[:] for row in puzzle]
    if not solve_sudoku(board):
        raise ValueError("No solution to the source puzzle")
    cells = list(range(81))
    Random(seed).shuffle(cells)
    for cell in cells:
        r, c = divmod(cell, 9)
        old = board[r][c]
        board[r][c] = 0
        if count_solutions(board) != 1:
            board[r][c] = old
    return board


def needs_search(puzzle):
    """True if naked and hidden singles alone leave unresolved cells."""
    rows = [tuple(range(i, i + 9)) for i in range(0, 81, 9)]
    columns = list(zip(*rows))
    boxes = [tuple(i + dr * 9 + dc for dr in range(3) for dc in range(3))
             for i in (0, 3, 6, 27, 30, 33, 54, 57, 60)]
    units = rows + columns + boxes
    cells = [value for row in puzzle for value in row]
    while 0 in cells:
        possible = {i: set(range(1, 10)) for i, x in enumerate(cells) if not x}
        for unit in units:
            fixed = {cells[i] for i in unit}
            for i in unit:
                if i in possible:
                    possible[i] -= fixed
        forced = {i: next(iter(s)) for i, s in possible.items() if len(s) == 1}
        for unit in units:
            for digit in range(1, 10):
                spots = [i for i in unit if i in possible and digit in possible[i]]
                if len(spots) == 1:
                    forced[spots[0]] = digit
        if not forced:
            return True
        for i, value in forced.items():
            cells[i] = value
    return False


def make_search_cases(puzzles):
    for i, grid in enumerate(puzzles):
        seed = i + len(puzzles)
        while True:
            test = make_unique(grid, seed)
            if needs_search(test):
                yield seed, test
                break
            seed += len(puzzles)


def verify_cases():
    sources = list(map(to_grid, PUZZLES))
    if [count_solutions(board) for board in sources] != [1, 1, 2, 2, 2, 2, 2, 2]:
        raise ValueError("Unexpected number of solutions in repository cases")
    for i, grid in enumerate(sources):
        if make_unique(grid, i) != to_grid(UNIQUE[i]):
            raise ValueError(f"Could not regenerate unique case {i + 1}")
    for i, (seed, grid) in enumerate(make_search_cases(sources)):
        if seed != SEARCH_SEEDS[i] or grid != to_grid(SEARCH[i]):
            raise ValueError(f"Could not regenerate search case {i + 1}")
    for s in UNIQUE + SEARCH:
        if count_solutions(to_grid(s)) != 1:
            raise ValueError("Expected exactly one solution for a generated grid")


if __name__ == "__main__":
    verify_cases()
    print("Verified all 24 cases and regenerated the 16 extra puzzles.")
