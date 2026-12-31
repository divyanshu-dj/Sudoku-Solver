# Sudoku Solver frontend

The React and TypeScript client displays the uploaded image, lets you correct the detected digits and submits the grid to FastAPI.

From this directory, run `npm ci` and `npm run dev`, then open [localhost:8080](http://localhost:8080). By default the client calls the hosted API. To use the local server, run `VITE_BACKEND_URL=http://127.0.0.1:8000 npm run dev`.

See the [project guide](../README.md) for the FastAPI setup, [sample image](../images/5.jpg) and [verified clues](../images/5.json). Run `npm run build` to create the production bundle in `dist/`.
