# Reading a Sudoku from a photo

V2 is the default reader. To try it on the [sample photo](../images/5.jpg), run `python sudoku_solver.py --image images/5.jpg` from the repository root. For the original reader, add `--vision v1`. Both use the same solver selection. The [solver benchmarks](../benchmarks/README.md) measure a separate step.

On the published 40-photo test set, V2 read **1,136 of 1,156 clues** correctly and recovered **29 full grids** before any edits. V1 missed most printed clues. The extra image processing took about 10 ms per photo at the median on this machine.

## What changed

The [original FastAPI reader](../backend_fastAPI/model/model.py) picks the largest external quadrilateral, warps it to 450 × 450, takes equal slices, trims five pixels per side, and classifies all 81 cells. It uses zero for a blank or a prediction scoring at most 0.5. In [the first screenshot](../images/1.png), the outer frame is larger than the board. Even when it finds the grid in [5.jpg](../images/5.jpg), V1 reads the top right 6 as an 8 with a score of 0.988.

1. **Find the puzzle.** [OpenCV](../backend_fastAPI/vision/v2/board.py) looks for inner and outer contours at several thresholds. Each plausible quadrilateral is rectified to 540 × 540. Darkness near the eight interior lines in each direction helps distinguish a board from a page or a screenshot border. A distance penalty keeps dark digits from displacing faint lines.
2. **Find the ink.** Divide out the slowly varying background and crop between measured line positions. Ignore the outside of each cell. Compare contrast at its center with the ink on the page, then keep a central connected component of plausible size. [Center it on a 28 × 28 canvas](../backend_fastAPI/vision/v2/digits.py), 20 pixels high.
3. **Read the digits.** [One batch](../backend_fastAPI/vision/v2/recognize.py) covers all occupied cells at four quarter turns. The score combines 90% CNN output with 10% printed shape matching. Template scores use cosine similarity to the closest of 12 average glyphs per digit. Rotate only if the mean top digit score improves by more than 0.06. Treat the scores as ranking signals. They have not been calibrated as probabilities.
4. **Check the clues.** [The reviewer](../backend_fastAPI/vision/v2/review.py) flags duplicates and scores below 0.86. It uses Dancing Links to test whether the grid admits a solution. If it fails, try the next two readings for up to ten suspicious clues, starting with direct conflicts. Skip alternatives below 0.001. Try one edit before two and stop after 24 candidate solver calls. Suppress ambiguous suggestions at the same edit count. No suggestion fills a blank or removes an existing clue.
5. **Solve after review.** The app sends the displayed clues to `/solve`. Optimized bitmasking remains the default. MRV and Dancing Links are independent options.

## Reviewing a photo

Both backends accept a multipart `file` and an optional `version` (`v2` by default, or `v1`). FastAPI V1 retains the original batch model. Flask V1 retains its own model and per-cell path. The benchmark baseline is the FastAPI version used by the hosted app.

| V2 response field | Meaning |
| --- | --- |
| `grid` | Nine rows of nine digits, zero for blanks, before any suggested edits |
| `version` | Reader used for this request |
| `rotation` | Degrees counterclockwise to align the photo with the grid |
| `lowConfidenceCells` | Zero-based row and column pairs to highlight |
| `consistent` | Whether the clues admit at least one solution |
| `suggestions` | Zero-based `row`, `col`, `previous` and proposed `digit` for each change |

For example, on `image114`, row 8 column 6 was read as 6. The alternative 5 removed the contradiction and matched the label. The UI shows one-based coordinates. Accepting the hint changes that cell. Editing a cell dismisses stale suggestions. Reset after solving restores the submitted clues. The CLI prints hints and keeps the original reading.

A solvable grid can still contain a misread clue. A unique suggestion within this limited search does not establish what was printed. On the 40 test photos the app offered five candidate corrections. Four restored the exact grid. One left a mismatch. Check the photo before applying suggestions.

## Results

Every method received the same decoded photos. An exact grid requires all 81 positions, including blanks, to match the labels. A failure to return a board counts as a miss for every printed clue. We score missed clues, wrong digits and extra digits separately. The last column measures local median time per photo.

| Camera test, 40 photos | Correct clues / 1,156 | Missed | Wrong digits | Extra | Exact grids | Median |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original FastAPI V1 | 83 | 1,023 | 50 | 2 | 0 | 24.09 ms |
| V2 extraction + templates | 1,004 | 0 | 152 | 0 | 18 | 27.66 ms |
| V2 extraction + CNN | 1,136 | 0 | 20 | 0 | 29 | 32.84 ms |
| V2 extraction + small MobileNet | 1,121 | 0 | 35 | 0 | 27 | 40.87 ms |
| V2 with templates, CNN and review | 1,136 | 0 | 20 | 0 | 29 | 33.99 ms |

The CNN was smaller and faster than the MobileNet variant. Template voting tied the CNN on printed grids and recovered two additional digits in the mixed set. The review step provides optional corrections. Applying every offered correction would yield 33/40 exact printed grids. That is a simulation, and the measured unedited result is 29/40.

| Other comparisons | V1 exact | V2 exact | V2 correct digits | V2 exact if all hints accepted |
| --- | ---: | ---: | ---: | ---: |
| Repository examples used during development | 0/5 | 5/5 | 145/145 | 5/5 |
| Validation photos | 0/21 | 20/21 | 600/601 | 20/21 |
| Subset of test photos with puzzles absent from the training archive | 0/14 | 14/14 | 392/392 | 14/14 |
| Mixed set with handwriting added to the source photos | 0/40 | 3/40 | 2,996/3,240 | 8/40 |

The 14-photo result is a small subset of the 40. The mixed set contains artificially completed boards. Treat it as a stress test. Faint or disconnected handwriting, heavy blur, curvature and marks near grid lines remain difficult. V2 missed 155 digits in that set. Manual entry is available for photos that fail detection.

[Per-photo measurements](results/photos.csv) · [Benchmark code](benchmark.py) · [Photo groups](split.csv)

### Where the photos came from

The [Wicht Sudoku dataset](https://github.com/wichtounet/sudoku_dataset/tree/0db6de036b80b4e8e4574abe6e15026331bd5c2c) contains labeled camera photographs of printed puzzles. Credit goes to Baptiste Wicht and Jean Hennebert, *Camera-based Sudoku recognition with deep belief network*, SoCPaR 2014, and *Mixed handwritten and printed digit recognition in Sudoku with Convolutional Deep Belief Network*, ICDAR 2015. The source publishes its dataset under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The photos stay local. This project derives normalized digit crops for training and publishes aggregate and per-photo scores.

The source calls its archives `v2_train`, `v2_test` and `v2_mixed_test`. These are dataset names. Both readers run on the same files.

- The 160 training images include repeats. During development I checked the training archive for detection errors. The [split audit](split.py) then found that 26 of the 40 official test images share an 81-cell label with a training image, including two exact image matches. This means the full test cannot be treated as entirely unseen during development.
- I excluded all 94 matching training entries from model fitting and validation. Grouping the other photos by the hash of their clue grid left 45 fitting images and 21 validation images. No labeled test digits were used to fit the networks. Test labels were used for overlap checks and scoring. The untouched 14-photo subset has no matching clue grids in the original training archive.
- The four repository screenshots were transcribed manually. The fifth uses [the verified clues](../images/5.json). These are regression checks. They are too few to estimate accuracy on new photographs.

### Timing

The run used Python 3.12, TensorFlow 2.19, Keras 3.9.2 and OpenCV 4.11 on Apple silicon. The runner sets one OpenCV thread. TensorFlow used six intra-op threads and one inter-op thread. The optional C++ library was present for the DLX consistency check.

Warm up each reader on the same sample. Run three rounds per image, rotating the order. Take the median for each image and then the median across images. The timer includes board detection, preprocessing, classification and V2 review. It excludes loading weights, JPEG decoding, HTTP, scoring and the user's final solve. Standalone variants use the same V2 extraction and orientation logic without the review step.

## Training

[train.py](train.py) starts both networks from random weights. Seed 373 selects 289 training faces and 32 validation faces from the [font list](results/fonts.json). Font faces can share the same family or digit design. Neither synthetic split measures accuracy on whole photographs.

| Stage | Examples | Selection |
| --- | --- | --- |
| Initial training | 40,500 printed, 13,500 handwritten and 6,000 blank or noise cells | 4,000 validation cells made with held-out faces and the MNIST test pool |
| Camera fine-tuning | 1,300 detected clues from 45 photos, each used once and with five variations, plus 7,800 initial samples | 600 detected clues from the 21 validation photos |

The generator varies glyph width and resolution, stroke thickness, blur, perspective, light, noise and partial grid edges. Handwritten examples come from the [MNIST archive distributed by Keras](https://storage.googleapis.com/tensorflow/tf-keras-datasets/mnist.npz). K-means groups normalized printed shapes into 12 prototypes per digit. The app loads those averages from [templates.npz](../backend_fastAPI/vision/v2/templates.npz) without requiring font files.

The [camera pass](adapt.py) aligns sideways development photos with their labels. The runtime determines orientation from the image alone. The validation score covers detected clues only. Both networks recognized all 600 validation crops before and after adaptation, but one printed clue never reached the classifier. Validation loss selected the checkpoints.

| Model | Architecture | Parameters | Initial validation accuracy | Epochs selected, initial / adapted |
| --- | --- | ---: | ---: | ---: |
| [Sudoku CNN](../backend_fastAPI/vision/v2/digits.keras) | Three 3 × 3 convolution blocks, 16/32/64 filters, max pooling | 61,210 | 99.275% | 9 / 4 |
| [Small MobileNet V1 variant](checkpoints/mobile.keras) | Five depthwise and pointwise blocks after a 16-filter convolution | 160,346 | 98.875% | 5 / 5 |

Both use 28 × 28 grayscale inputs, a 64-unit dense layer, dropout, Adam and ten outputs for blanks and digits 1–9. The CNN is the production reader. The mobile model is retained for comparisons.

Training logs for [CNN](results/cnn.json), [MobileNet](results/mobile.json), [adapted CNN](results/cnn-adapted.json) and [adapted MobileNet](results/mobile-adapted.json) include validation metrics by epoch.

## Reproduce the results

Run from the repository root with the [FastAPI environment](../README.md#local-setup) activated. The weights ship with the project. The following downloads and verifies about 42 MB of data and writes a new CSV outside the checkout.

```sh
DATA=../vision-data
python -m vision_lab.data "$DATA"
export TF_NUM_INTRAOP_THREADS=6 TF_NUM_INTEROP_THREADS=1
make -C algo/cpp shared
python -m vision_lab.benchmark "$DATA" --csv ../vision-repeat.csv
```

To audit the assignments, run `python -m vision_lab.split "$DATA"` and check the changes to [split.csv](split.csv). The pinned [download script](data.py) checks each archive before reading images and labels. To train new models in a separate directory, keep the same environment and run the following commands.

```sh
curl -fsSL https://storage.googleapis.com/tensorflow/tf-keras-datasets/mnist.npz -o ../mnist.npz
python -m vision_lab.train --mnist ../mnist.npz --out ../vision-models
python -m vision_lab.adapt "$DATA" ../vision-models
```

The default font directory is `/System/Library/Fonts/Supplemental` on macOS. Elsewhere pass `--fonts /path/to/fonts` with at least 12 usable TTF, TTC or OTF faces in that directory. Different fonts, library builds and hardware can change the outputs. The published results use the committed weights.

Training writes `cnn-adapted.keras`, `mobile-adapted.keras` and `templates.npz` under the chosen output directory. The benchmark reads the committed files. To evaluate a replacement in your own branch, copy those three artifacts to `backend_fastAPI/vision/v2/digits.keras`, `vision_lab/checkpoints/mobile.keras` and `backend_fastAPI/vision/v2/templates.npz`, respectively. Restart the backend to reload them and rerun the photo tests and benchmark. Keep the original V1 files in place.
