# How the Sudoku solvers compare

**Bitmasking is the default.** It solved the 24 original grids in 57.86 µs in C++ versus 125.38 µs with Dancing Links. If the input is a batch of very hard puzzles, try `dlx`. It took 4.40 seconds for 48,766 puzzles versus 22.08 seconds with row-order bitmasking.

These are local measurements of the solving functions. The API also does request parsing and conversion. Reading a photo adds OpenCV and TensorFlow inference.

## What changed

### From backtracking to bitmasks

The [basic C++ solver](../algo/sudoku_solver.cpp) finds the first empty cell, tries digits 1–9, checks the row, column and box, and recursively fills the rest. If a choice leads to a dead end, it erases the digit and tries the next one. The original [Python backend](original.py) already improved on this with bitmasks and constraint propagation.

Each cell starts with nine possible digits, represented by the nine low bits of `0x1FF`. Digit 5 corresponds to `1 << 4`. Placing a 5 clears that bit from every other cell in its row, column and box. If a neighbor had only 2 and 5 left, it now has to be 2. That forced move goes onto a stack so its neighbors can be updated too.

For a nonzero mask, `mask & (mask - 1) == 0` means exactly one candidate remains. A zero mask means the current branch failed. When propagation stops, the default solver tries the first unresolved cell in row order and uses `mask & -mask` to take one candidate at a time.

The optimized version precomputes the 20 distinct neighbors of each cell, uses one flat array of 81 masks, and copies that array once per attempt. A failed guess can change many cells through propagation. Discarding the copy undoes all those changes together.

[Python bitmasking](../backend_fastAPI/solver_algo/bitmask.py) · [C++ bitmasking](../algo/cpp/bitmask.cpp)

### When the choice of cell matters

**Minimum remaining values (MRV)** picks an unresolved cell with the fewest candidates. **Hidden singles** look for a digit with only one possible location in a row, column or box. In the second repository puzzle, row 7 column 4 allows 1, 4, 5, 7 and 9, yet it is the only place for 9 in that row. This fixes the cell without guessing. The MRV variant scans for hidden singles while it makes progress and retries after a failed branch.

The first puzzle's 51 blanks are all forced. On the second puzzle, an early Python trace gave these results. An attempt is one speculative placement. A backtrack is a failed attempt whose state is discarded.

| Search on puzzle 2 | Attempts | Backtracks |
| --- | ---: | ---: |
| Original row order | 57 | 47 |
| MRV alone, with row-order tie breaking | 152 | 145 |
| MRV with hidden singles | 1 | 0 |

MRV alone chose an expensive branch on that input. The combined version is available as `mrv`. Scanning all the units costs time too, so a smaller search can still take longer on easy grids.

### Algorithm X with Dancing Links

Each possible placement is one of 729 rows in an exact-cover matrix. A placement satisfies four of 324 requirements, one each for the cell, row and digit, column and digit, and box and digit. Selecting 81 compatible rows covers every requirement exactly once.

Algorithm X picks the requirement with the fewest remaining placements. This can be a cell or a place for a digit within a unit. Zero placements means failure and one means a forced move. The Dancing Links representation keeps the 2,916 nonzero entries in circular lists. Covering a column unlinks conflicting placements. On failure, uncovering in reverse order restores their original neighbors. Each solve has its own mutable links and stops at the first complete covering.

[Python DLX](../backend_fastAPI/solver_algo/dlx.py) · [C++ DLX](../algo/cpp/dlx.cpp)

## Python results

Milliseconds to solve a batch of eight puzzles. The Python benchmark calls the Python functions directly even when the native library is present. The original backend snapshot is from [b7e90f0](https://github.com/divyanshu-dj/Sudoku-Solver/blob/b7e90f02e3dc2270ab10fed2d54b922bded5c7d8/backend_fastAPI/solver_algo/sudoku_solver_optimized.py), with console output excluded.

| Eight-puzzle batch | Original | Optimized bitmask | MRV + hidden singles | DLX |
| --- | ---: | ---: | ---: | ---: |
| Repository | 3.383 | **0.792** | 1.444 | 1.992 |
| Generated unique | 4.086 | **0.906** | 1.332 | 2.115 |
| Singles stall | 3.968 | **0.951** | 2.430 | 3.295 |

In the initial three-way run on the repository puzzles, the original took 3.253 ms, optimized bitmasking 0.789 ms and MRV with hidden singles 1.429 ms. That was a 4.1× improvement for row order. The table uses the later four-way run including DLX. On puzzle 2 alone the four times were 1.187, 0.238, 0.209 and 0.239 ms respectively.

[Python measurements by puzzle and round](results/python.csv) · [Python benchmark](benchmark_sudoku.py)

## C++20 results

Microseconds **per puzzle**. Lower is faster. These numbers use the original native run so they match the saved [summary](results/cpp.csv) and [interactive report](results/report.html). Download the HTML file and open it locally to compare mean, median, 95th percentile and slowest solves.

| Dataset | Grids | Bitmask | MRV + hidden singles | DLX |
| --- | ---: | ---: | ---: | ---: |
| Repository | 8 | **1.89** | 2.76 | 4.57 |
| Generated unique | 8 | 2.59 | **2.31** | 4.51 |
| Singles stall | 8 | **2.55** | 3.78 | 6.73 |
| Norvig Top 95 | 95 | 1,969.54 | 48.29 | **28.83** |
| Norvig hardest | 11 | 89.53 | **8.93** | 9.07 |
| Magic Tour Top 1465 | 1,465 | 553.22 | 39.26 | **28.05** |
| Forum 1106 | 375 | 298.40 | 215.97 | **195.42** |
| Forum 1905, 11+ | 48,766 | 452.86 | 127.89 | **90.23** |

Row order was fastest on 260 of the 375 Forum 1106 puzzles. A few long searches still pushed its total above DLX. Its 95th percentile was 1,589 µs versus 574 µs for DLX. On Top 95, DLX averaged about 68× the throughput of row order. On the largest set it averaged about 5×. Changing the order of rows or digits can change which branch succeeds first.

## Datasets and checks

- The 24 [shared fixtures](cases) include eight grids explicitly initialized in [the original C file](../algo/sudoku_solver.c), eight derived grids with one solution, and eight more that stall after both kinds of singles. The [generator](sudoku_cases.py) removes clues in seeded order and checks uniqueness with an independent counter. No timing is used to choose the grids.
- The five external inputs are Peter Norvig's [Top 95](https://www.norvig.com/top95.txt) and [hardest](https://www.norvig.com/hardest.txt) lists and three collections from [Tdoku](https://github.com/t-dillon/tdoku/blob/master/benchmarks/README.md#benchmarked-data-sets). The [downloader](fetch_cases.py) pins the archive revision and verifies the normalized grid files. The Forum 1106 file contains 375 grid records after comments and blank lines are removed.
- The 50,736 entries represent 50,512 distinct grid strings. Top 95 and Top 1465 overlap by 93 grids, and the forum sets by 131. Each dataset keeps its own puzzle IDs and results.
- Every measured answer must preserve the clues and contain 1–9 in each row, column and box. The first two repository puzzles have one solution each. The remaining six have multiple solutions, so their completed grids can differ. Each C++ strategy reproduced the corresponding Python output on all 24 shared grids. The native run checked 538,299 timed results across three methods.

## Timing method

Both runs used one thread on arm64. Times include per-call setup, search and filling the answer. Imports, building shared lookup tables, copying the caller's input, validation, HTTP and image processing are excluded.

- CPython 3.14.3 ran 15 measured rounds of 40 repetitions after one discarded round, rotating solver order. Each round sums the per-puzzle means before taking the median across rounds.
- Apple Clang 17 compiled all native methods with `-std=c++20 -O3 -DNDEBUG`. Each solver warmed up on up to 32 grids. The runner shuffled the grids and rotated method order. Each group of eight used 15 rounds of 40 passes, the 11-grid set used 15 rounds of eight, the 95–1,465 grid sets used nine single passes and the largest set used three single passes.
- The native table uses the median of the round means. To compare the original 24 together, sum the three group times within each round and take the median. The totals were 57.86 µs for bitmasking, 72.45 µs for MRV and 125.38 µs for DLX. For the percentiles, take each puzzle's median first.

## Run from the repository root

```sh
python3 -m unittest tests.test_sudoku
python3 -m benchmarks.sudoku_cases
python3 -m benchmarks.benchmark_sudoku --csv /tmp/sudoku-python.csv
make -C algo/cpp test sanitizers
make -C algo/cpp bench
make -C algo/cpp full
```

The Python suite and native tests need no ML packages. The native tests include 240 additional generated boards plus malformed, contradictory and unsolvable inputs. The checked build uses undefined-behavior and bounds sanitizers. AddressSanitizer stalled at startup on the test machine, including on a minimal program.

`bench` runs the 24 included grids offline. `full` uses Python 3 and curl to fetch the external inputs, including a roughly 73 MB archive. For a local copy, run `python3 benchmarks/fetch_cases.py --dest benchmarks/cases --from-dir /path/to/data` with `top95.txt`, `hardest.txt` and `tdoku.zip` in that folder first. Native output includes every puzzle and round under `algo/cpp/local-run/` or `algo/cpp/full-run/`. Downloaded puzzles, binaries and new runs stay out of Git.
