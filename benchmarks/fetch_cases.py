"""Download the published puzzle sets, verify them, and save 81-digit rows."""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile


NORVIG = "https://norvig.com/"
TDOKU = ("https://raw.githubusercontent.com/t-dillon/tdoku/"
         "af426180dc53aef89b82868e7b3fdfcf42165654/data.zip")
MEMBERS = {
    "top1465": "data/puzzles3_magictour_top1465",
    "forum1106": "data/puzzles6_forum_hardest_1106",
    "forum11plus": "data/puzzles5_forum_hardest_1905_11+",
}
# Digests refer to normalized grid files, in the original order.
DIGESTS = {
    "top95": "2f0dba64ec5d250bb6239189dcc134b099281619ab8ee1c1620bfeeb9f362367",
    "hardest": "81d040bf4531135725efbb9066373af7aa2119808c91ca02b3b4607d17e4c6e2",
    "top1465": "703c865fc81344b8d5c306a9fbee00ea900aa98257c235b3d57c7ecea208cc95",
    "forum1106": "c96802f067c985f66b07b326b26a8a7cd8664d750b57a4dee74b3c37b538566e",
    "forum11plus": "639e4340a3294efdc4f1cd4ddf076b1a52883c0a415a9cfa8e70c30d17101a6f",
}


def download(url, path):
    subprocess.run(["curl", "--fail", "--silent", "--show-error", "--location",
                    "--proto", "=https", "--retry", "2", "--max-time", "180",
                    "--output", str(path), url], check=True)
    return path


def normalize(data):
    lines = [s.strip().replace(b".", b"0") for s in data.splitlines()
             if s.strip() and not s.startswith(b"#")]
    if any(not re.fullmatch(rb"[0-9]{81}", s) for s in lines):
        raise ValueError("Invalid grid format in downloaded data")
    return b"\n".join(lines) + b"\n"


def prepare(dest, local=None):
    dest.mkdir(parents=True, exist_ok=True)
    missing = []
    for name, digest in DIGESTS.items():
        path = dest / (name + ".txt")
        if not path.exists():
            missing.append(name)
        elif hashlib.sha256(normalize(path.read_bytes())).hexdigest() != digest:
            raise ValueError(f"Existing {path} differs from the benchmark. Move it aside first.")
    with TemporaryDirectory() as temp:
        archive = None
        for name in missing:
            if name in MEMBERS:
                if archive is None:
                    archive = (local / "tdoku.zip" if local else
                               download(TDOKU, Path(temp) / "tdoku.zip"))
                with ZipFile(archive) as z:
                    raw = z.read(MEMBERS[name])
            else:
                filename = name + ".txt"
                src = local / filename if local else download(NORVIG + filename, Path(temp) / filename)
                raw = src.read_bytes()
            data = normalize(raw)
            if hashlib.sha256(data).hexdigest() != DIGESTS[name]:
                raise ValueError(f"{name} differs from the grids that were benchmarked")
            (dest / (name + ".txt")).write_bytes(data)
    print("Verified all five external datasets in", dest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dest", type=Path, default=Path("cases"))
    parser.add_argument("--from-dir", type=Path, help="Use local top95.txt, hardest.txt and tdoku.zip")
    args = parser.parse_args()
    prepare(args.dest, args.from_dir)
