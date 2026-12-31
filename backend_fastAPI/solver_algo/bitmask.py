"""A 9x9 Sudoku solver compatible with solve_sudoku(board) in both backends.

Python 3.10+. No third-party dependencies. A zero denotes an empty cell.
Use solve_sudoku(board) for row order, or solve_sudoku(board, strategy="mrv")
to combine Minimum Remaining Values with selective hidden-single checks.
Both find one completion. They can disagree if a puzzle has multiple solutions.
"""

FULL = (1 << 9) - 1
ROWS = tuple(tuple(range(i, i + 9)) for i in range(0, 81, 9))
COLS = tuple(tuple(range(i, 81, 9)) for i in range(9))
BOXES = tuple(
    tuple(start + 9 * r + c for r in range(3) for c in range(3))
    for start in (0, 3, 6, 27, 30, 33, 54, 57, 60)
)
UNITS = ROWS + COLS + BOXES


def _peers(cell):
    """Find the 20 distinct neighbors of a cell, excluding the cell itself."""
    neighbors = {other for unit in UNITS if cell in unit for other in unit}
    neighbors.remove(cell)
    return tuple(sorted(neighbors))


# Import once. Each solve uses its own candidate masks and stack.
PEERS = tuple(_peers(cell) for cell in range(81))


def _propagate(masks, pending):
    """Eliminate fixed digits from neighbors and process newly forced cells."""
    while pending:
        cell = pending.pop()
        bit = masks[cell]
        for other in PEERS[cell]:
            old = masks[other]
            if old & bit:
                new = old ^ bit
                if not new:
                    return False
                masks[other] = new
                if new & (new - 1) == 0:  # only one digit remains
                    pending.append(other)
    return True


def _hidden_singles(masks):
    """Find digits with only one possible location in a row, column or box.

    Return None on contradiction. Otherwise report whether a digit was fixed.
    """
    found = False
    while True:
        pending = []
        for unit in UNITS:
            seen = repeated = 0
            for cell in unit:
                mask = masks[cell]
                repeated |= seen & mask
                seen |= mask
            if seen != FULL:  # some digit cannot go anywhere in this unit
                return None

            unique = seen ^ repeated
            if not unique:
                continue
            for cell in unit:
                mask = masks[cell]
                forced = mask & unique
                if forced & (forced - 1):  # two digits need the same cell
                    return None
                if forced and forced != mask:
                    masks[cell] = forced
                    pending.append(cell)

        if not pending:
            return found
        found = True
        if not _propagate(masks, pending):
            return None


def _search(masks, start, use_mrv, check_hidden):
    if check_hidden:
        # Keep scanning while productive. After a fruitless scan, skip this
        # extra work until a branch fails. Plain propagation is always active.
        check_hidden = _hidden_singles(masks)
        if check_hidden is None:
            return None

    # All cells before "start" are fixed. Find the first unresolved cell.
    for cell in range(start, 81):
        choices = masks[cell]
        if choices & (choices - 1):
            break
    else:
        return masks

    next_start = cell + 1
    if use_mrv:
        # A different cell might win, so retain the first unresolved index.
        next_start = cell
        fewest = choices.bit_count()
        for i in range(cell + 1, 81):
            if fewest == 2:  # smallest possible choice after propagation
                break
            n = masks[i].bit_count()
            if 1 < n < fewest:
                cell, choices, fewest = i, masks[i], n

    while choices:
        bit = choices & -choices  # extract the lowest remaining digit
        branch = masks.copy()    # one flat copy, discarded on failure
        branch[cell] = bit
        if _propagate(branch, [cell]):
            solution = _search(branch, next_start, use_mrv, check_hidden)
            if solution is not None:
                return solution
        choices ^= bit
        check_hidden = use_mrv
    return None


def solve_sudoku(board, *, strategy="row"):
    """Fill a 9x9 list of lists in place and return True on success.

    Invalid or unsolvable grids return False with the input unchanged.
    Pass strategy="mrv" to enable MRV and hidden singles.
    """
    if strategy not in ("row", "mrv"):
        raise ValueError('strategy must be "row" or "mrv"')
    if not isinstance(board, list) or len(board) != 9:
        return False
    if any(not isinstance(row, list) or len(row) != 9 for row in board):
        return False

    masks = [FULL] * 81
    pending = []
    for r, row in enumerate(board):
        for c, value in enumerate(row):
            if type(value) is not int or not 0 <= value <= 9:
                return False
            if value:
                cell = 9 * r + c
                masks[cell] = 1 << (value - 1)
                pending.append(cell)

    if not _propagate(masks, pending):
        return False
    use_mrv = strategy == "mrv"
    solution = _search(masks, 0, use_mrv, use_mrv)
    if solution is None:
        return False
    board[:] = [[solution[i].bit_length() for i in row] for row in ROWS]
    return True
