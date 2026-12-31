"""Audit the published split and reserve disjoint puzzle groups for tuning."""

import argparse
import csv
from hashlib import sha256
from pathlib import Path

from .data import photos


def manifest(folder):
    ids = {}
    for name in ("v2_train", "v2_test"):
        ids[name] = [(key, sha256(img.tobytes()).hexdigest(),
                      sha256(labels.astype('uint8').tobytes()).hexdigest())
                     for key, img, labels in photos(folder, name)]
    train = {p for _, _, p in ids["v2_train"]}
    seen = {i for _, i, _ in ids["v2_train"]}
    test = {p for _, _, p in ids["v2_test"]}
    # Reserve every fourth eligible puzzle group, sorted by content hash.
    validation = set(sorted(train - test)[::4])
    for key, image, puzzle in ids["v2_train"]:
        use = "excluded" if puzzle in test else "validation" if puzzle in validation else "fit"
        yield "v2_train", key, use
    for key, image, puzzle in ids["v2_test"]:
        kind = "same_photo" if image in seen else "same_grid" if puzzle in train else "unseen"
        yield "v2_test", key, kind


def groups(split):
    with Path(__file__).with_name("split.csv").open() as f:
        return {row["id"]: row["group"] for row in csv.DictReader(f) if row["split"] == split}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    with Path(__file__).with_name("split.csv").open("w", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["split", "id", "group"])
        writer.writerows(manifest(parser.parse_args().folder))
