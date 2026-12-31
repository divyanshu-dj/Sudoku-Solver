"""Solve a grid from text, an image file or the camera."""

import argparse
from time import perf_counter

from backend_fastAPI.vision.reader import DEFAULT_VERSION, predict
from backend_fastAPI.solver_algo.sudoku_solver_optimized import (
    ALGORITHMS, DEFAULT_ALGORITHM, solve_sudoku,
)


def solve_and_time(board, algorithm=DEFAULT_ALGORITHM):
    result = [row[:] for row in board]
    start = perf_counter()
    solved = solve_sudoku(result, algorithm)
    elapsed = perf_counter() - start
    if not solved:
        print("No solution exists for this Sudoku puzzle.")
        return None
    for row in result:
        print(*row)
    print(f"{algorithm} solved the puzzle in {elapsed * 1000:.3f} ms")
    return result


def read_image(path, version=DEFAULT_VERSION):
    import cv2

    if path is None:
        camera = cv2.VideoCapture(0)
        try:
            ok, image = camera.read()
            if not ok:
                raise ValueError("Could not capture a frame")
        finally:
            camera.release()
    else:
        image = cv2.imread(path)
        if image is None:
            raise ValueError(f"Could not read image {path}")
    result = predict(image, version)
    print(f"Clues read with {version.upper()}")
    for row in result["grid"]:
        print(" ".join(str(digit or ".") for digit in row))
    for tip in result.get("suggestions", []):
        print(f"Check row {tip['row']+1}, column {tip['col']+1}. "
              f"Read {tip['previous']}, possibly {tip['digit']}.")
    return result["grid"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--algorithm", choices=ALGORITHMS, default=DEFAULT_ALGORITHM)
    parser.add_argument("--vision", choices=("v1", "v2"), default=DEFAULT_VERSION,
                        help="Photo reader for --image or --camera (default v2)")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--grid", help="81 digits, using 0 or . for blanks")
    source.add_argument("--image", help="Path to a Sudoku photo")
    source.add_argument("--camera", action="store_true", help="Capture a frame from the default camera")
    args = parser.parse_args()

    if args.grid is not None:
        digits = args.grid.replace(".", "0")
        if len(digits) != 81 or any(c not in "0123456789" for c in digits):
            parser.error("Expected 81 digits or periods")
        board = [list(map(int, digits[i:i + 9])) for i in range(0, 81, 9)]
    else:
        path = args.image
        if path is None and not args.camera:
            choice = input("1. Image file\n2. Camera\nChoose 1 or 2: ").strip()
            if choice == "1":
                path = input("Image path: ").strip()
            elif choice != "2":
                parser.error("Invalid choice")
        try:
            board = read_image(path, args.vision)
        except ValueError as error:
            parser.error(str(error))
    return 0 if solve_and_time(board, args.algorithm) else 1


if __name__ == "__main__":
    raise SystemExit(main())
