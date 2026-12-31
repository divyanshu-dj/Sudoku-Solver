# Sudoku Solver frontend

The React and TypeScript client defaults to V2 for reading photos and optimized bitmasking for solving. V1 is available in the photo reader switch. You can process the same photo with either reader.

Amber cells need a closer look. A suggested edit is applied only when you accept it. Editing the grid dismisses the suggestion, and Reset restores the clues you submitted to the solver. [Reader details](../vision_lab/README.md)

From this directory, run `npm ci` and `npm run dev`, then open [localhost:8080](http://localhost:8080). By default the client calls the hosted API. To use the local server, run `VITE_BACKEND_URL=http://127.0.0.1:8000 npm run dev`.

See the [project guide](../README.md) for the FastAPI setup, [sample image](../images/5.jpg) and [verified clues](../images/5.json). Run `npm run build` to create the production bundle in `dist/`.
