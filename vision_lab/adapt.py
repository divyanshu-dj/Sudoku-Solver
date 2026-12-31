"""Fine-tune the two digit models using only the development photo split."""

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
import tensorflow as tf
from tensorflow import keras

from backend_fastAPI.vision.v2 import board
from backend_fastAPI.vision.v2.digits import normalize
from .data import photos
from .split import groups
from .train import SEED, classifier

# Quarter-turns counterclockwise needed to align training photos with their labels.
# Production inference does not use filenames or this table.
TURN = {"image1031": 1, "image1036": 1, "image1038": 1, "image1039": 1,
        "image1040": 1, "image1043": 1, "image1083": 2}


def collect(folder):
    split = groups("v2_train")
    data = {"fit": [], "validation": []}
    for key, image, truth in photos(folder, "v2_train"):
        group = split[key]
        if group == "excluded":
            continue
        image = np.ascontiguousarray(np.rot90(image, TURN.get(key, 0)))
        detected = board.glyphs(board.cells(image))
        for mask, digit in zip(detected, truth):
            if digit and mask is not None:
                data[group].append((normalize(mask), digit))
    return data


def examples(data, folder):
    rng = np.random.default_rng(SEED)
    x, y = [], []
    for img, digit in data["fit"]:
        x.append(img)
        y.append(digit)
        for _ in range(5):
            transform = cv2.getRotationMatrix2D((14, 14), rng.uniform(-6, 6), rng.uniform(.9, 1.1))
            transform[:, 2] += rng.uniform(-1, 1, 2)
            x.append(cv2.warpAffine(img, transform, (28, 28)))
            y.append(digit)
    # Rehearse the synthetic and handwriting samples to keep other styles familiar.
    with np.load(folder / "train.npz") as raw:
        x = np.concatenate([np.stack(x)[..., None], raw["x"][:len(y)]])
        y = np.concatenate([np.array(y), raw["y"][:len(y)]])
    order = rng.permutation(len(y))
    vx, vy = zip(*data["validation"])
    return x[order], y[order], np.stack(vx)[..., None], np.array(vy)


def fine_tune(folder, name, batches):
    keras.utils.set_random_seed(SEED)
    model = keras.models.load_model(folder / f"{name}.keras", compile=False)
    model.compile(optimizer=keras.optimizers.Adam(.00025),
                  loss="sparse_categorical_crossentropy", metrics=["accuracy"])
    x, y, vx, vy = batches
    before = model.evaluate(vx, vy, verbose=0)
    backup = model.get_weights()
    history = model.fit(x, y, batch_size=128, validation_data=(vx, vy), epochs=5,
                        verbose=2, callbacks=[
        keras.callbacks.EarlyStopping(monitor="val_loss", patience=2, restore_best_weights=True)
    ])
    losses = [before[0]] + history.history["val_loss"]
    best = int(np.argmin(losses))
    info = dict(base_accuracy=before[1], base_loss=before[0], best_epoch=best,
                train_cells=len(x), validation_cells=len(vx), metrics=history.history)
    (folder / f"{name}-adapted.json").write_text(json.dumps(info, indent=2) + "\n")
    exported = classifier(name)
    exported.set_weights(model.get_weights() if best else backup)
    exported.save(folder / f"{name}-adapted.keras")
    print(name, "selected epoch", best, "using", len(vx), "validation digits")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("photos", type=Path)
    parser.add_argument("models", type=Path)
    args = parser.parse_args()
    cv2.setNumThreads(1)
    tf.config.experimental.enable_op_determinism()
    inputs = collect(args.photos)
    print({key: len(value) for key, value in inputs.items()})
    for method in ("cnn", "mobile"):
        fine_tune(args.models, method, examples(inputs, args.models))
