"""Train printed/handwritten Sudoku classifiers from scratch on CPU."""

import argparse
import hashlib
import json
from pathlib import Path
from time import perf_counter

import cv2
import numpy as np
from PIL import ImageFont
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers as L

from backend_fastAPI.vision.v2.digits import normalize

SEED = 373
MNIST_SHA = "731c5ac602752760c8e48fbffcf8c3b850d9dc2a2aedcf2cc48468fc17b673d1"


def render_fonts(folder):
    """Read local typefaces, including multiple faces from a collection."""
    faces, names = [], []
    for path in sorted(folder.iterdir()):
        if path.suffix.lower() not in (".ttf", ".otf", ".ttc"):
            continue
        for index in range(64):
            try:
                font = ImageFont.truetype(str(path), 52, index=index)
                glyphs = [font.getmask(str(digit), mode="L") for digit in range(1, 10)]
            except (OSError, ValueError):
                break
            if len({bytes(g) for g in glyphs}) != 9:
                continue  # Skip symbol fonts without distinct Latin digits.
            masks = [np.array(g, np.uint8).reshape(g.size[::-1]) for g in glyphs]
            if all(m.size and m.max() > 100 for m in masks):
                faces.append(masks)
                names.append(f"{path.name}#{index}")
    if len(faces) < 12:
        raise ValueError("Provide at least 12 usable font faces via --fonts")
    return faces, names


def degrade(mask, rng):
    """Simulate skew, stroke changes, downsampling, shadows and camera noise."""
    x, y, w, h = cv2.boundingRect(mask)
    edge = int(rng.integers(18, 52))
    canvas = np.zeros((64, 64), np.uint8)
    width = min(54, max(3, int(edge * w / h * rng.uniform(0.8, 1.2))))
    top, left = (64 - edge) // 2, (64 - width) // 2
    canvas[top:top+edge, left:left+width] = cv2.resize(
        mask[y:y+h, x:x+w], (width, edge), interpolation=cv2.INTER_AREA
    )
    src = np.float32([[0, 0], [63, 0], [0, 63], [63, 63]])
    dst = src + rng.uniform(-5, 5, src.shape).astype(np.float32)
    ink = cv2.warpPerspective(canvas, cv2.getPerspectiveTransform(src, dst), (64, 64))
    stroke = rng.random()
    if stroke < 0.28:
        ink = cv2.dilate(ink, np.ones((2, 2), np.uint8))
    elif stroke > 0.94 and edge > 32:
        ink = cv2.erode(ink, np.ones((2, 2), np.uint8))
    ink = cv2.GaussianBlur(ink, (5, 5), rng.uniform(0.25, 1.35))
    brightness = np.linspace(rng.uniform(.55, 1), 1, 64)
    noisy = ink * brightness + rng.normal(0, rng.uniform(0, 7), ink.shape)
    binary = (noisy > max(45, noisy.max() * rng.uniform(.34, .62))).astype(np.uint8) * 255
    if cv2.countNonZero(binary) < 20:
        return normalize(mask)
    result = normalize(binary)
    # A partial grid line can survive the board crop.
    if rng.random() < .15:
        side = int(rng.choice([1, 2, 25, 26]))
        if rng.random() < .5:
            result[:, side] = 180
        else:
            result[side, :] = 180
    return result


def negative(rng):
    # Empty cells, thin border fragments and isolated ink flecks.
    result = np.zeros((28, 28), np.uint8)
    for _ in range(int(rng.integers(0, 5))):
        x, y = rng.integers(1, 27, 2).tolist()
        cv2.circle(result, (x, y), int(rng.integers(1, 3)), 255, -1)
    if rng.random() < .65:
        result[:, int(rng.choice([1, 3, 24, 26]))] = 220
    return result


def synthesize(faces, handwriting, per_digit, rng):
    chars, labels = [], []
    for digit in range(10):
        for index in range(per_digit):
            if digit == 0:
                glyph = negative(rng)
            elif index % 4 == 0:
                pool = handwriting[digit]
                glyph = degrade(pool[rng.integers(len(pool))], rng)
            else:
                face = faces[rng.integers(len(faces))]
                glyph = degrade(face[digit - 1], rng)
            labels.append(digit)
            chars.append(glyph)
    order = rng.permutation(len(chars))
    return np.stack(chars)[order, ..., None], np.array(labels)[order]


def templates(faces):
    """Compress the training fonts into twelve average shapes per digit."""
    cv2.setRNGSeed(SEED)
    centers = []
    for digit in range(9):
        x = np.stack([normalize(f[digit]) for f in faces]).reshape(len(faces), -1)
        _, _, mean = cv2.kmeans(x.astype('float32'), 12, None,
                                (cv2.TERM_CRITERIA_MAX_ITER, 30, 0), 3, cv2.KMEANS_PP_CENTERS)
        centers.append(mean)
    return np.round(centers).astype(np.uint8)


def dataset(args):
    if hashlib.sha256(args.mnist.read_bytes()).hexdigest() != MNIST_SHA:
        raise ValueError("Unexpected MNIST file")
    faces, names = render_fonts(args.fonts)
    rng = np.random.default_rng(SEED)
    order = rng.permutation(len(faces))
    held = max(1, len(faces) // 10)
    train = [faces[i] for i in order[held:]]
    val = [faces[i] for i in order[:held]]
    print(f"{len(train)} training and {held} validation font faces", flush=True)
    np.savez_compressed(args.out / "templates.npz", centers=templates(train))
    with np.load(args.mnist) as raw:
        for key, fonts, size in [("train", train, args.per_digit), ("test", val, 400)]:
            hands = {i: raw["x_" + key][raw["y_" + key] == i] for i in range(1, 10)}
            x, y = synthesize(fonts, hands, size, rng)
            np.savez(args.out / (key + ".npz"), x=x, y=y)
    meta = dict(seed=SEED, train_per_class=args.per_digit, validation_per_class=400,
                training_faces=[names[i] for i in order[held:]],
                validation_faces=[names[i] for i in order[:held]])
    (args.out / "fonts.json").write_text(json.dumps(meta, indent=2) + "\n")


def classifier(name):
    model = keras.Sequential([keras.Input((28, 28, 1)), L.Rescaling(1 / 255.)])
    if name == "cnn":
        for width in (16, 32, 64):
            model.add(L.Conv2D(width, 3, padding="same", use_bias=False))
            model.add(L.BatchNormalization())
            model.add(L.ReLU())
            model.add(L.MaxPooling2D())
    else:
        # A small MobileNet V1 variant for 28x28 inputs, trained from scratch.
        model.add(L.Conv2D(16, 3, padding="same", use_bias=False))
        model.add(L.BatchNormalization())
        model.add(L.ReLU(6.))
        for width, stride in ((32, 1), (48, 2), (64, 1), (96, 2), (128, 2)):
            model.add(L.DepthwiseConv2D(3, strides=stride, padding="same", use_bias=False))
            model.add(L.BatchNormalization())
            model.add(L.ReLU(6.))
            model.add(L.Conv2D(width, 1, use_bias=False))
            model.add(L.BatchNormalization())
            model.add(L.ReLU(6.))
    model.add(L.Flatten())
    model.add(L.Dense(64, activation="relu"))
    model.add(L.Dropout(.2))
    model.add(L.Dense(10, activation="softmax"))
    return model


def fit(args, name):
    keras.utils.set_random_seed(SEED)
    model = classifier(name)
    with np.load(args.out / "train.npz") as train, np.load(args.out / "test.npz") as val:
        x, y, vx, vy = train["x"], train["y"], val["x"], val["y"]
    model.compile(optimizer=keras.optimizers.Adam(.002),
                  loss="sparse_categorical_crossentropy", metrics=["accuracy"])
    print(name, model.count_params(), "parameters", flush=True)
    start = perf_counter()
    history = model.fit(x, y, batch_size=192, validation_data=(vx, vy),
                        verbose=2, epochs=args.epochs, callbacks=[
        keras.callbacks.ReduceLROnPlateau(monitor="val_loss", patience=1, factor=.4),
        keras.callbacks.EarlyStopping(monitor="val_loss", patience=3, restore_best_weights=True)
    ])
    record = dict(parameters=model.count_params(), seconds=round(perf_counter() - start, 1),
                  best_epoch=int(np.argmin(history.history["val_loss"])) + 1,
                  metrics=history.history)
    (args.out / f"{name}.json").write_text(json.dumps(record, indent=2) + "\n")
    # Export only inference state, without Adam's optimizer slots.
    exported = classifier(name)
    exported.set_weights(model.get_weights())
    exported.save(args.out / f"{name}.keras")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--fonts", type=Path, default=Path("/System/Library/Fonts/Supplemental"))
    p.add_argument("--mnist", type=Path, required=True)
    p.add_argument("--per-digit", type=int, default=6000)
    p.add_argument("--epochs", type=int, default=9)
    p.add_argument("--reuse-data", action="store_true")
    p.add_argument("--model", choices=["cnn", "mobile", "both"], default="both")
    opts = p.parse_args()
    opts.out.mkdir(parents=True, exist_ok=True)
    cv2.setNumThreads(1)
    tf.config.experimental.enable_op_determinism()
    if not opts.reuse_data:
        dataset(opts)
    for kind in (["cnn", "mobile"] if opts.model == "both" else [opts.model]):
        fit(opts, kind)
