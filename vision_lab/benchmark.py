"""Compare complete photo readers on the same decoded inputs."""

import argparse
import csv
from pathlib import Path
from statistics import median
from time import perf_counter_ns

import cv2
import numpy as np

from backend_fastAPI.model.model import predict_pipeline
from backend_fastAPI.vision.reader import predict
from backend_fastAPI.vision.v2.board import cells, NoBoard
from backend_fastAPI.vision.v2.recognize import classify, load_reader
from .data import SAMPLES, examples, photos
from .split import groups

LAB = Path(__file__).resolve().parent


def cases(folder):
    yield from examples()
    for split in ("v2_train", "v2_test", "v2_mixed_test"):
        tags = groups(split)
        for key, img, truth in photos(folder, split):
            if split == "v2_train" and tags[key] != "validation":
                continue
            yield split, key, tags.get(key, "mixed"), img, truth


def baseline(img):
    grid = predict_pipeline(img)
    return None if isinstance(grid, str) else {"grid": grid.tolist()}


def variant(img, model):
    scores, rotation = classify(cells(img), model=model, use_templates=False)
    return {"grid": scores.argmax(axis=1).reshape(9, 9).tolist(), "rotation": rotation}


def score(truth, result):
    grid = np.zeros(81, int) if result is None else np.array(result["grid"]).ravel()
    actual = truth != 0
    wrong = grid != truth
    tips = result.get("suggestions", []) if result else []
    revised = grid.copy()
    for tip in tips:
        revised[9 * tip["row"] + tip["col"]] = tip["digit"]
    return dict(
        grid_returned=int(result is not None), clues=int(actual.sum()),
        correct=int((actual & ~wrong).sum()), missed=int((actual & (grid == 0)).sum()),
        wrong_digit=int((actual & wrong & (grid > 0)).sum()), extra=int((~actual & wrong).sum()),
        exact=int(not wrong.any()), proposed=len(tips),
        exact_if_accepted=int(np.array_equal(revised, truth)),
        rotation=result.get("rotation", 0) if result else "",
    )


def compare(folder, rounds):
    cnn = load_reader()
    mobile = load_reader(LAB / "checkpoints" / "mobile.keras")
    methods = [
        ("v1", baseline), ("templates", lambda img: variant(img, None)),
        ("cnn", lambda img: variant(img, cnn)), ("mobile", lambda img: variant(img, mobile)),
        ("v2", predict),
    ]
    warm = cv2.imread(str(SAMPLES / "5.jpg"))
    for _, read in methods:
        read(warm)
    for index, (split, key, group, image, truth) in enumerate(cases(folder)):
        times, rows = {}, {}
        for turn in range(rounds):
            shift = (index + turn) % len(methods)
            for name, read in methods[shift:] + methods[:shift]:
                start = perf_counter_ns()
                try:
                    result = read(image)
                except NoBoard:
                    result = None
                times.setdefault(name, []).append((perf_counter_ns() - start) / 1e6)
                metrics = score(truth, result)
                if rows.setdefault(name, metrics) != metrics:
                    raise RuntimeError(f"Inconsistent predictions on {split}/{key} from {name}")
        for name, _ in methods:
            yield dict(split=split, photo=key, group=group, reader=name, **rows[name],
                       ms=round(median(times[name]), 3))


def summarize(rows):
    for split in ("repo", "v2_train", "v2_test", "unseen", "v2_mixed_test"):
        section = [r for r in rows if r["split"] == split or r["group"] == split]
        for name in ("v1", "templates", "cnn", "mobile", "v2"):
            items = [r for r in section if r["reader"] == name]
            counts = {key: sum(int(r[key]) for r in items) for key in
                      ("grid_returned", "correct", "clues", "missed", "wrong_digit",
                       "extra", "exact", "exact_if_accepted")}
            ms = median(float(r["ms"]) for r in items)
            print(split, name, len(items), *counts.values(), f"{ms:.2f} ms")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--csv", type=Path, required=True)
    parser.add_argument("--rounds", type=int, default=3)
    args = parser.parse_args()
    if args.rounds < 1:
        parser.error("Use at least one round")
    cv2.setNumThreads(1)
    results = list(compare(args.folder, args.rounds))
    with args.csv.open("w", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=list(results[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)
    print("set reader n returned correct clues missed wrong extra exact with_hints median_ms")
    summarize(results)
