# Sudoku Solver

Turn a photo of a Sudoku into an editable grid. OpenCV locates the puzzle, a TensorFlow model reads the digits, and the solver fills the remaining cells once you confirm the clues.

[Open the app](https://sudoku-solver-beta-navy.vercel.app/) · [Download the example puzzle](https://raw.githubusercontent.com/divyanshu-dj/Sudoku-Solver/main/images/5.jpg) · [Check the example grid](images/5.json)

## Try a puzzle

1. Upload the example image or drag a clear photo onto the page and select **Process Image**. You can also choose **Enter puzzle manually**. The hosted API may need time to wake up.
2. Compare the grid with the photo. Select a cell and type a digit to correct it. Use the arrow keys to move and Backspace to clear a cell.
3. Choose an algorithm and select **Solve Puzzle**. **Reset** restores the clues you submitted so you can try a different algorithm. If the grid has no solution, check for misread digits before trying again.

<details>
<summary>Check the clues in the sample photo</summary>

<img src="images/5.jpg" width="280" alt="Sudoku example with printed clues" />

The model can confuse 6, 8 and 9. The example has a 6 in the top right corner. Check the two digits at the end of row five as well. Each dot below represents an empty square.

```text
2 . 5 | . . 7 | . . 6
4 . . | 9 6 . | . 2 .
. . . | . 8 . | . 4 5
------+-------+------
9 8 . | . 7 4 | . . .
5 7 . | 8 . 2 | . 6 9
. . . | 6 3 . | . 5 7
------+-------+------
7 5 . | . 2 . | . . .
. 6 . | . 5 1 | . . 2
3 . . | 4 . . | 5 . 8
```

</details>

## How it works

- [Image processing](backend_fastAPI/model/model.py) straightens the grid, splits it into 81 cells and sends them to the digit classifier in a batch.
- [The React editor](frontend/src/components/SudokuGrid.tsx) lets you review the predictions before sending the corrected grid to the API.
- [The shared solver](backend_fastAPI/solver_algo/sudoku_solver_optimized.py) uses **optimized bitmasking by default** in the web app, both APIs and the Python command line. The C++ command line uses the same default.

The [FastAPI app](backend_fastAPI/main.py) uses the trained model in `backend_fastAPI/model/`. [Flask](backend_flask) has its own image pipeline. Both use the same solver code. The [older algorithm experiments](algo) are still available.

| Algorithm | API value | How the next move is chosen |
| --- | --- | --- |
| Optimized bitmasking | `bitmask` | Propagate forced digits, then try the first unresolved cell in row order |
| Bitmasking + MRV | `mrv` | Look for hidden singles and choose a cell with the fewest candidates |
| Algorithm X with Dancing Links | `dlx` | Choose the Sudoku requirement with the fewest possible placements |

All three have [Python](backend_fastAPI/solver_algo) and [C++20](algo/cpp) implementations. FastAPI and Flask use the C++ library when it is built and otherwise run the same algorithm in Python. A grid with multiple solutions can return different valid answers depending on the search order.

## Benchmarks

On the 24 original test grids, C++ bitmasking took **57.86 µs** in total, compared with **125.38 µs** for Dancing Links. On the 48,766-puzzle high-difficulty set, Dancing Links averaged **90.23 µs per grid** and row-order bitmasking averaged **452.86 µs**. These measurements cover solving alone. Image recognition and network time are separate.

[Algorithm walkthrough, Python and C++ results, datasets and reproduction steps](benchmarks/README.md) · [C++ results](benchmarks/results/cpp.csv) · [Python results](benchmarks/results/python.csv)

## Local setup

Use Python 3.11 on Linux for the pinned backend dependencies, or Python 3.12 on macOS, plus Node.js and npm for the frontend.

```sh
git clone https://github.com/divyanshu-dj/Sudoku-Solver.git
cd Sudoku-Solver/backend_fastAPI
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

In a second terminal, start from the repository root.

```sh
cd frontend
npm ci
VITE_BACKEND_URL=http://127.0.0.1:8000 npm run dev
```

Open [localhost:8080](http://localhost:8080), the development origin allowed by the API. Without `VITE_BACKEND_URL` the frontend uses the hosted API.

### Optional C++ build

From the repository root, run `make -C algo/cpp shared` with a C++20 compiler on Linux or macOS before starting the backend. Restart the server after rebuilding. Without the library, the Python implementations run automatically.

### Flask

From the repository root, use a separate Python environment with `python -m pip install -r backend_flask/requirements.txt` and run `python -m flask --app backend_flask.app run --port 5000`. Point the frontend at port 5000. Keep the repository checkout available so Flask can import the shared solver.

## Test the API

Run these commands from the repository root. The first sends a photo for recognition. The second sends the verified clues to test the solver independently.

```sh
curl -F 'file=@images/5.jpg' http://127.0.0.1:8000/predict
curl -H 'Content-Type: application/json' --data-binary @images/5.json http://127.0.0.1:8000/solve
```

`POST /predict` returns a 9 × 9 grid. `POST /solve` expects the same shape with zeroes for empty cells. A successful response contains `"solved": true` and the completed grid. The first solved row for the sample is `2 3 5 1 4 7 9 8 6`.

Omit `algorithm` to use `bitmask`, or include `"algorithm": "mrv"` or `"algorithm": "dlx"` alongside `grid`. Both APIs reject malformed grids and unknown algorithms. Unsolvable grids return `{"solved": false}`.

## Command line

Solving text grids in Python needs only the standard library on Python 3.10+. Both tools accept 81 digits with `0` or `.` for blanks. The Python script also supports `--image` and `--camera` with the FastAPI dependencies.

```sh
python3 sudoku_solver.py --grid "$(head -n 1 benchmarks/cases/repo.txt)"
python3 sudoku_solver.py --algorithm mrv --grid "$(head -n 2 benchmarks/cases/repo.txt | tail -n 1)"
make -C algo/cpp all
algo/cpp/sudoku < benchmarks/cases/repo.txt
algo/cpp/sudoku dlx < benchmarks/cases/repo.txt
```

## Tests

```sh
python3 -m unittest tests.test_sudoku
make -C algo/cpp test
```

To exercise both HTTP APIs in one environment, install the FastAPI requirements above plus `python -m pip install Flask==3.1.0 Flask-Cors==5.0.1` and run `python -m unittest tests.test_api`.
