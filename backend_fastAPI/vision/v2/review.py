"""Flag suspect clues and suggest corrections without silently changing a puzzle."""

from itertools import combinations, product

import numpy as np

from ...solver_algo.bitmask import PEERS
from ...solver_algo.sudoku_solver_optimized import solve_sudoku


def conflicts(values):
    return {i for i, value in enumerate(values) if value and
            any(values[j] == value for j in PEERS[i])}


def possible(values):
    # The solver overwrites a private list. Only use its yes/no answer here.
    return solve_sudoku(values.reshape(9, 9).tolist(), "dlx")


def _suggest(values, scores, clashes):
    """Try one edit before two. Ambiguous or exhausted searches get no hint."""
    digits = [i for i, d in enumerate(values) if d]
    ranked = sorted(digits, key=lambda i: (i not in clashes, scores[i, values[i]]))
    choices = {}
    for i in ranked[:10]:
        alternatives = scores[i, 1:].argsort()[::-1] + 1
        choices[i] = [int(d) for d in alternatives[1:3] if scores[i, d] >= .001]
    attempts = 0
    for edits in (1, 2):
        candidate = None
        for positions in combinations(choices, edits):
            for replacements in product(*(choices[i] for i in positions)):
                trial = values.copy()
                trial[list(positions)] = replacements
                if conflicts(trial):
                    continue
                attempts += 1
                if attempts > 24:
                    return []
                if possible(trial):
                    if candidate is not None:
                        return []
                    candidate = [
                        dict(row=i // 9, col=i % 9, previous=int(values[i]), digit=d)
                        for i, d in zip(positions, replacements)
                    ]
        if candidate:
            return candidate
    return []


def review(scores, rotation):
    values = scores.argmax(axis=1)
    clashes = conflicts(values)
    doubtful = set(np.flatnonzero(scores.max(axis=1) < .86).tolist())
    viable = not clashes and possible(values)
    suggestions = [] if viable else _suggest(values, scores, clashes)
    doubtful.update(clashes)
    doubtful.update(s["row"] * 9 + s["col"] for s in suggestions)
    return {
        "grid": values.reshape(9, 9).tolist(),
        "rotation": rotation,
        "lowConfidenceCells": [list(divmod(i, 9)) for i in sorted(doubtful)],
        "consistent": viable,
        "suggestions": suggestions,
    }
