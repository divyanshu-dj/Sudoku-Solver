# Sudoku Solver

Turn a photo of a Sudoku into an editable grid. OpenCV locates the puzzle, a TensorFlow model reads the digits, and a Python solver fills the remaining cells once you confirm the clues.

[Open the app](https://sudoku-solver-beta-navy.vercel.app/) · [Download the example puzzle](https://raw.githubusercontent.com/divyanshu-dj/Sudoku-Solver/main/images/5.jpg) · [Check the example grid](images/5.json)

## Try a puzzle

1. Upload the example image or drag a clear photo onto the page. The hosted API may need time to wake up.
2. Compare the grid with the photo. Select a cell and type a digit to correct it. Use the arrow keys to move and Backspace to clear a cell.
3. Select **Solve Puzzle**. If the grid has no solution, check for misread digits before trying again.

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
- [The Python solver](backend_fastAPI/solver_algo/sudoku_solver_optimized.py) tracks candidates with bit masks, propagates constraints and backtracks when a choice leads to a contradiction.

The [FastAPI app](backend_fastAPI/main.py) uses the trained model in `backend_fastAPI/model/`. The [Flask version](backend_flask) and [standalone algorithm experiments](algo) are separate implementations. The FastAPI path requires no C compilation.

## Local setup

Use Python 3.11 on Linux for the pinned backend dependencies, plus Node.js and npm for the frontend.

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

## Test the API

Run these commands from the repository root. The first sends a photo for recognition. The second sends the verified clues to test the solver independently.

```sh
curl -F 'file=@images/5.jpg' http://127.0.0.1:8000/predict
curl -H 'Content-Type: application/json' --data-binary @images/5.json http://127.0.0.1:8000/solve
```

`POST /predict` returns a 9 × 9 grid. `POST /solve` expects the same shape with zeroes for empty cells. A successful response contains `"solved": true` and the completed grid. The first solved row for the sample is `2 3 5 1 4 7 9 8 6`.
