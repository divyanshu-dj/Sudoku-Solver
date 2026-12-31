from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, StrictInt

if __package__:
    from .solver_algo import sudoku_solver_optimized as solver
else:
    from solver_algo import sudoku_solver_optimized as solver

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
async def predict(file: UploadFile = File(...)):
    import cv2
    import numpy as np

    if __package__:
        from .model.model import predict_pipeline
    else:
        from model.model import predict_pipeline

    contents = await file.read()
    npimg = np.frombuffer(contents, np.uint8)
    img = cv2.imdecode(npimg, cv2.IMREAD_COLOR)

    if img is None:
        return {"error": "Invalid image"}

    ml_grid = predict_pipeline(img)
    if isinstance(ml_grid, str):
        return {"error": ml_grid}
    return {"grid": ml_grid.tolist()}


@app.post("/solve")
def solve(data: SudokuGrid):
    grid = data.grid
    if not solver.valid_grid(grid):
        raise HTTPException(status_code=422, detail="Invalid grid format")

    if solver.solve_sudoku(grid, data.algorithm):
        return {"solved": True, "grid": grid}
    return {"solved": False}
