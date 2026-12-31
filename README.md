# Sudoku Solver

Upload a Sudoku photo or type in the clues. The app uses the **V2 photo reader** and **optimized bitmasking** by default. You can change either one independently.

[Open the app](https://sudoku-solver-beta-navy.vercel.app/) · [Download the example puzzle](https://raw.githubusercontent.com/divyanshu-dj/Sudoku-Solver/main/images/5.jpg) · [Check the example grid](images/5.json)

## Try a puzzle

1. Upload the example image or drag a clear photo onto the page and select **Process Image**. You can also choose **Enter puzzle manually**. The hosted API may need time to wake up.
2. Compare the grid with the photo. V2 marks uncertain or conflicting digits in amber. Check suggestions before applying them, or type directly into a cell. Use the arrow keys to move and Backspace to clear a cell.
3. Choose an algorithm and select **Solve Puzzle**. **Reset** restores the clues you submitted so you can try a different algorithm. If the grid has no solution, check for misread digits before trying again.

To compare the same photo, choose **V1 · Original** and click **Read with V1**. Reading again replaces the displayed clues. You can switch back to V2 without uploading again.

<details>
<summary>Check the clues in the sample photo</summary>

<img src="images/5.jpg" width="280" alt="Sudoku example with printed clues" />

V1 reads the top right 6 as an 8 in this photo. V2 reads all 36 clues correctly in the regression test. Each dot below represents an empty square.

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

- [V2](backend_fastAPI/vision/v2) checks the grid lines, corrects perspective and lighting, separates ink from empty cells and tests four reading directions. A Sudoku CNN ranks the digits with help from printed templates. Dancing Links checks possible corrections.
- [The React editor](frontend/src/components/SudokuGrid.tsx) lets you review the predictions before sending the corrected grid to the API.
- [The shared solver](backend_fastAPI/solver_algo/sudoku_solver_optimized.py) uses **optimized bitmasking by default** in the web app, both APIs and the Python command line. The C++ command line uses the same default.

Both APIs use the [same V2 reader](backend_fastAPI/vision/reader.py) and include the trained weights. Each keeps its original V1 path ([FastAPI](backend_fastAPI/model/model.py), [Flask](backend_flask/app.py)). No training or external recognition service is required.

| Algorithm | API value | How the next move is chosen |
| --- | --- | --- |
| Optimized bitmasking | `bitmask` | Propagate forced digits, then try the first unresolved cell in row order |
| Bitmasking + MRV | `mrv` | Look for hidden singles and choose a cell with the fewest candidates |
| Algorithm X with Dancing Links | `dlx` | Choose the Sudoku requirement with the fewest possible placements |

All three have [Python](backend_fastAPI/solver_algo) and [C++20](algo/cpp) implementations. FastAPI and Flask use the C++ library when it is built and otherwise run the same algorithm in Python. A grid with multiple solutions can return different valid answers depending on the search order.

## Photo recognition

On 40 labeled camera photos, V2 read 1,136 of 1,156 clues correctly and reproduced 29 complete grids. FastAPI V1 read 83 clues correctly and reproduced no complete grids. V2 took 34 ms per photo at the median, up from 24 ms. The 40 include 26 puzzles also represented in the source training archive. All matching puzzles were excluded from model fitting. V2 matched all 14 grids in the separate subset.

[How the reader works, training and benchmark details](vision_lab/README.md) · [Per-photo results](vision_lab/results/photos.csv)

## Solver benchmarks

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

Run these commands from the repository root to compare the readers and test the solver independently.

```sh
curl -F 'file=@images/5.jpg' http://127.0.0.1:8000/predict
curl -F 'file=@images/5.jpg' -F 'version=v1' http://127.0.0.1:8000/predict
curl -H 'Content-Type: application/json' --data-binary @images/5.json http://127.0.0.1:8000/solve
```

`POST /predict` accepts a multipart file and an optional `version` of `v1` or `v2`. V2 returns the original 9 × 9 reading along with [review information](vision_lab/README.md#reviewing-a-photo). `POST /solve` expects the same shape with zeroes for empty cells. A successful response contains `"solved": true` and the completed grid. The first solved row for the sample is `2 3 5 1 4 7 9 8 6`.

Omit `algorithm` to use `bitmask`, or include `"algorithm": "mrv"` or `"algorithm": "dlx"` alongside `grid`. Both APIs reject malformed grids and unknown algorithms. Unsolvable grids return `{"solved": false}`.

## Command line

Solving text grids in Python needs only the standard library on Python 3.10+. Both tools accept 81 digits with `0` or `.` for blanks. The Python script also supports `--image` and `--camera` with the FastAPI dependencies.

```sh
python3 sudoku_solver.py --image images/5.jpg
python3 sudoku_solver.py --vision v1 --image images/5.jpg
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

To exercise both HTTP APIs in one environment, install the FastAPI requirements above plus `python -m pip install Flask==3.1.0 Flask-Cors==5.0.1` and run `python -m unittest tests.test_api tests.test_board tests.test_review tests.test_photos`.
