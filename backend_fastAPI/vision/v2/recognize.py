"""Batch the four possible reading directions and rank digit alternatives."""

from functools import cache
from pathlib import Path

import numpy as np

from .board import NoBoard, cells, glyphs
from .digits import normalize

HERE = Path(__file__).resolve().parent


@cache
def load_reader(path=HERE / "digits.keras"):
    from tensorflow import keras
    return keras.models.load_model(path, compile=False)


@cache
def _templates():
    with np.load(HERE / "templates.npz") as data:
        bank = data["centers"].astype("float32")
    return bank / np.maximum(np.linalg.norm(bank, axis=2, keepdims=True), 1)


def match(batch):
    """Compare the glyph with the closest average shape of each digit."""
    x = batch.astype("float32").reshape(len(batch), -1)
    x /= np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1)
    bank = _templates()
    cosine = np.einsum("ij,dkj->idk", x, bank).max(axis=2)
    weights = np.exp(24 * (cosine - cosine.max(axis=1, keepdims=True)))
    return np.pad(weights / weights.sum(axis=1, keepdims=True), ((0, 0), (1, 0)))


def classify(crops, *, model=None, use_templates=True):
    parts = glyphs(crops)
    ink = [i for i, mask in enumerate(parts) if mask is not None]
    if not ink:
        raise NoBoard("Found the grid but could not read any digits.")
    batch = np.stack([normalize(np.rot90(parts[i], k)) for k in range(4) for i in ink])
    if model is None:
        probs = match(batch)
    else:
        probs = model(batch[..., None], training=False).numpy()
        if use_templates:
            # A weak second opinion for similar printed shapes. Keep handwriting viable.
            probs = .9 * probs + .1 * match(batch)
    probs = probs.reshape(4, len(ink), 10)
    confidence = probs[:, :, 1:].max(axis=2).mean(axis=1)
    # Retain the supplied orientation when the alternatives are close.
    turn = int(confidence.argmax()) if confidence.max() > confidence[0] + .06 else 0
    scores = np.zeros((81, 10), np.float32)
    scores[:, 0] = 1
    scores[ink] = probs[turn]
    scores = np.rot90(scores.reshape(9, 9, 10), turn).reshape(81, 10)
    return scores, turn * 90


def recognize(image):
    crops = cells(image)
    return classify(crops, model=load_reader())
