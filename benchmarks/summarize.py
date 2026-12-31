"""Summarize one or more sets of benchmark samples. All times are microseconds."""
import argparse
import csv
from math import ceil
from pathlib import Path
from statistics import median

METHODS = ("bitmask", "dlx", "mrv")
SUITES = ("repo", "unique", "search", "top95", "hardest", "top1465", "forum1106", "forum11plus")


def summarize(path):
    values = {}
    agree = {}
    repeats = None
    with path.open(newline="") as f:
        for record in csv.DictReader(f):
            case, r = int(record["puzzle"]), int(record["round"])
            row = values.setdefault(case, {})
            if r in row:
                raise ValueError(f"Duplicate observation in {path}")
            if repeats is None:
                repeats = int(record["repeats"])
            if repeats != int(record["repeats"]):
                raise ValueError("Inconsistent repetition count")
            agree[case] = int(record["same_answer"])
            row[r] = [float(record[m + "_us"]) for m in METHODS]
    n = len(values)
    rounds = len(values[1])
    indices = range(1, n + 1)
    runs = range(1, rounds + 1)
    if set(values) != set(indices) or any(set(v) != set(runs) for v in values.values()):
        raise ValueError(f"Missing observations in {path}")
    typical = [[median(v[r][m] for r in runs) for m in range(3)]
               for v in (values[i] for i in indices)]
    records = []
    for m, name in enumerate(METHODS):
        totals = [sum(values[i][r][m] for i in indices) for r in runs]
        per_puzzle = [t[m] for t in typical]
        times = sorted(per_puzzle)
        records.append(dict(
            suite=path.stem, solver=name, puzzles=n, rounds=rounds, repeats=repeats,
            solves=n*rounds*repeats, same_answer=sum(agree.values()),
            mean_us=round(median(totals)/n, 6), batch_us=round(median(totals), 6),
            median_us=round(median(times), 6), p95_us=round(times[ceil(.95*n)-1], 6),
            worst_us=round(times[-1], 6), worst_id=per_puzzle.index(times[-1])+1,
            fastest_count=sum(t[m] < min(t[(m+1)%3], t[(m+2)%3]) for t in typical),
            min_round_mean_us=round(min(totals)/n, 6), max_round_mean_us=round(max(totals)/n, 6),
        ))
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?", default=Path("results"))
    folder = parser.parse_args().folder
    rows = []
    print("Median round mean in microseconds per puzzle")
    print(f"{'Suite':<14} {'Count':>7} {'Bitmask':>10} {'DLX':>10} {'MRV':>10}")
    for suite in SUITES:
        path = folder / (suite + ".csv")
        if not path.is_file():
            continue
        summary = summarize(path)
        rows.extend(summary)
        print(f"{suite:<14} {summary[0]['puzzles']:7d} " +
              " ".join(f"{row['mean_us']:10.3f}" for row in summary))
    if not rows:
        raise SystemExit("No timing CSV files found")
    with (folder / "summary.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    print(f"Validated solves measured across all methods: {sum(r['solves'] for r in rows):,}")


if __name__ == "__main__":
    main()
