"""Fetch and read Wicht's labeled photographs without extracting archive paths."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
import subprocess
import tarfile

import cv2
import numpy as np

REVISION = "0db6de036b80b4e8e4574abe6e15026331bd5c2c"
BASE = f"https://raw.githubusercontent.com/wichtounet/sudoku_dataset/{REVISION}/datasets"
SHA = {
    "v2_train": "125d5617be1d09f81e37c1b6e537b8707252d8c4824e2a63bc540dc4acfa484f",
    "v2_test": "0465ccf13101cd9a362395742a6fd94212290357157eaa92102353a4a07fbf98",
    "v2_mixed_test": "a900140524f926c7269e70e698de0a9a9dbb704cba5b099a388df928629f9875",
}


SAMPLES = Path(__file__).resolve().parents[1] / "images"
# Hand transcriptions of the four screenshots. 5.jpg already has verified labels.
EXAMPLES = [
    "913000500 607000024 050080070 079000000 002090043 000004090 040001900 706009005 001006407",
    "985401000 000030000 106000000 000500000 402009003 090063400 060010000 000306005 200080001",
    "001702900 870000042 000040000 600050709 700010003 402080001 000060000 230000016 004503800",
    "000900102 700300600 002000030 900008700 300010009 006500001 010000400 004009006 803006000",
]


def examples():
    for i, grid in enumerate(EXAMPLES, 1):
        img = cv2.imread(str(SAMPLES / f"{i}.png"))
        yield "repo", str(i), "development", img, np.array([int(d) for d in grid if d.isdigit()])
    yield ("repo", "5", "development", cv2.imread(str(SAMPLES / "5.jpg")),
           np.array(json.loads((SAMPLES / "5.json").read_text())["grid"]).ravel())


def download(folder):
    folder.mkdir(parents=True, exist_ok=True)
    for split, digest in SHA.items():
        target = folder / (split + ".tar.bz2")
        if not target.exists():
            tmp = target.with_suffix(".part")
            subprocess.run(["curl", "-fsSL", "--retry", "2", "--proto", "=https",
                            f"{BASE}/{target.name}", "-o", str(tmp)], check=True)
            if sha256(tmp.read_bytes()).hexdigest() != digest:
                raise ValueError(f"Unexpected data for {split}")
            tmp.replace(target)
        if sha256(target.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Check your local copy of {target}")


def photos(folder, split):
    path = folder / (split + ".tar.bz2")
    if sha256(path.read_bytes()).hexdigest() != SHA[split]:
        raise ValueError(f"Unexpected digest for {path}")
    with tarfile.open(path, "r|bz2") as archive:
        files = {m.name: archive.extractfile(m).read() for m in archive if m.isfile()}
    paths = sorted(k for k in files if k.endswith(".jpg"))
    if len(paths) != (160 if split == "v2_train" else 40):
        raise ValueError(f"Unexpected number of photos in {split}")
    for path in paths:
        lines = files[path[:-4] + ".dat"].decode("latin-1").splitlines()
        grid = np.array([int(c) for row in lines[2:11] for c in row.split()])
        if grid.size != 81 or grid.min() < 0 or grid.max() > 9:
            raise ValueError(f"Bad label for {path}")
        img = cv2.imdecode(np.frombuffer(files[path], np.uint8), cv2.IMREAD_COLOR)
        yield Path(path).stem, img, grid


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    download(parser.parse_args().folder)
