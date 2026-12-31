"""Solve a 9x9 Sudoku with Algorithm X and Dancing Links (DLX).

solve_sudoku(board) accepts a list of nine lists of nine integers (0 = blank).
It fills the first solution in place and returns True. Invalid or impossible
grids return False without changing the input. No third-party packages needed.

Each row of the exact-cover matrix is a (cell, digit) choice. Its four nodes
represent the cell, row-digit, column-digit and box-digit requirements.
Node 0 is the root of the doubly linked ring of uncovered column headers.
Headers 1..324 also anchor vertical rings of compatible choices. The remaining
729 * 4 nodes occupy consecutive groups of four, one circular list per choice.
"""

_COLUMNS = 4 * 81
_FIRST = _COLUMNS + 1
_CHOICES = 81 * 9
_COVERED = 10  # more than any active column can contain


def _columns(choice):
    cell, digit = divmod(choice, 9)  # zero-based
    row, col = divmod(cell, 9)
    box = (row // 3) * 3 + col // 3
    return (
        1 + cell,
        1 + 81 + 9 * row + digit,
        1 + 2 * 81 + 9 * col + digit,
        1 + 3 * 81 + 9 * box + digit,
    )


def _template():
    """Build the sparse empty-grid matrix once, using integer node indices."""
    size = _FIRST + 4 * _CHOICES
    up = list(range(size))
    down = up.copy()
    column = [0] * size
    left = [0] * size
    right = [0] * size
    for h in range(_FIRST):
        left[h] = (h - 1) % _FIRST
        right[h] = (h + 1) % _FIRST
    for choice in range(_CHOICES):
        first = _FIRST + 4 * choice
        for offset, h in enumerate(_columns(choice)):
            node = first + offset
            column[node] = h
            left[node] = first + (offset - 1) % 4
            right[node] = first + (offset + 1) % 4
            # Append immediately above the column header.
            up[node], down[node] = up[h], h
            down[up[h]] = node
            up[h] = node
    return tuple(map(tuple, (left, right, up, down, column)))


_LEFT, _RIGHT, _UP, _DOWN, _COLUMN = _template()
# Cache a clockwise walk around each four-node row, excluding the starting
# node. A reverse walk is exactly the order needed for uncover().
_OTHERS = ((),) * _FIRST + tuple(
    (_RIGHT[k], _RIGHT[_RIGHT[k]], _LEFT[k]) for k in range(_FIRST, len(_COLUMN))
)


class _Matrix:
    """One private working copy per solve. Horizontal data links never change."""

    def __init__(self):
        self.left = list(_LEFT[:_FIRST])
        self.right = list(_RIGHT[:_FIRST])
        self.up = list(_UP)
        self.down = list(_DOWN)
        self.count = bytearray([_COVERED] + [9] * _COLUMNS)
        self.solution = []

    def cover(self, h):
        """Unlink a header and remove its rows from the other columns."""
        left, right = self.left, self.right
        up, down, count = self.up, self.down, self.count
        right[left[h]], left[right[h]] = right[h], left[h]
        count[h] += _COVERED  # leave the original size recoverable
        row = down[h]
        while row != h:
            for node in _OTHERS[row]:
                above, below = up[node], down[node]
                down[above], up[below] = below, above
                count[_COLUMN[node]] -= 1
            row = down[row]

    def uncover(self, h):
        """Restore the links in reverse order, using each removed node's links."""
        left, right = self.left, self.right
        up, down, count = self.up, self.down, self.count
        row = up[h]
        while row != h:
            for node in reversed(_OTHERS[row]):
                count[_COLUMN[node]] += 1
                down[up[node]] = up[down[node]] = node
            row = up[row]
        right[left[h]] = left[right[h]] = h
        count[h] -= _COVERED

    def add_clue(self, choice):
        first = _FIRST + 4 * choice
        for node in range(first, first + 4):
            h = _COLUMN[node]
            if self.count[h] >= _COVERED:  # a prior clue used this constraint
                return False
            self.cover(h)
        return True

    def search(self):
        """Select a smallest column and try each compatible assignment."""
        right, down, count = self.right, self.down, self.count
        if right[0] == 0:
            return True
        # Only active columns have sizes 0..9. A zero is a contradiction.
        # bytearray.find keeps the minimum-size scans out of Python loops.
        if 0 in count:
            return False
        for n in range(1, 10):
            best = count.find(n)
            if best != -1:
                break
        else:
            raise RuntimeError("Inconsistent DLX column counts")
        self.cover(best)
        row = down[best]
        while row != best:
            self.solution.append((row - _FIRST) // 4)
            for node in _OTHERS[row]:
                self.cover(_COLUMN[node])
            if self.search():
                return True  # this private matrix is discarded after success
            for node in reversed(_OTHERS[row]):
                self.uncover(_COLUMN[node])
            self.solution.pop()
            row = down[row]
        self.uncover(best)
        return False


def solve_sudoku(board):
    """Write the first solution into board and return True, or leave it intact."""
    if not isinstance(board, list) or len(board) != 9:
        return False
    if any(not isinstance(row, list) or len(row) != 9 for row in board):
        return False

    matrix = _Matrix()
    for r, row in enumerate(board):
        for c, value in enumerate(row):
            if type(value) is not int or not 0 <= value <= 9:
                return False
            if value and not matrix.add_clue(81 * r + 9 * c + value - 1):
                return False
    if not matrix.search():
        return False

    solved = [row[:] for row in board]
    for choice in matrix.solution:
        cell, digit = divmod(choice, 9)
        solved[cell // 9][cell % 9] = digit + 1
    board[:] = solved
    return True
