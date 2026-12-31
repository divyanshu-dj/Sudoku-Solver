from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, StrictInt

if not __package__:
    # Support "uvicorn main:app" from the backend directory too.
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend_fastAPI.solver_algo import sudoku_solver_optimized as solver
from backend_fastAPI.vision import reader

app = FastAPI()


class SudokuGrid(BaseModel):
    grid: list[list[StrictInt]]
    algorithm: solver.Algorithm = solver.DEFAULT_ALGORITHM


origins = [
    "https://sudoku-solver-beta-navy.vercel.app",
    "http://localhost:8080",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "Hello World"}


@app.post("/predict")
def predict(file: UploadFile = File(...), version: reader.Version = Form(reader.DEFAULT_VERSION)):
    # FastAPI runs synchronous handlers in a worker, away from the event loop.
    try:
        return reader.predict(reader.decode(file.file.read()), version)
    except ValueError as error:
        # Retain the original endpoint's error field for existing clients.
        return {"error": str(error)}


@app.post("/solve")
def solve(data: SudokuGrid):
    grid = data.grid
    if not solver.valid_grid(grid):
        raise HTTPException(status_code=422, detail="Invalid grid format")

    if solver.solve_sudoku(grid, data.algorithm):
        return {"solved": True, "grid": grid}
    return {"solved": False}
