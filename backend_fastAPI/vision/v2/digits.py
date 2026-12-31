"""Canonical representation used by both training and inference."""

import cv2
import numpy as np


def normalize(mask):
    """Center a white-on-black digit, keeping its aspect ratio."""
    result = np.zeros((28, 28), np.uint8)
    if mask is None:
        return result
    x, y, w, h = cv2.boundingRect(mask)
    if w and h:
        width = min(22, max(1, round(w * 20 / h)))
        left = (28 - width) // 2
        result[4:24, left:left + width] = cv2.resize(
            mask[y:y+h, x:x+w], (width, 20), interpolation=cv2.INTER_AREA
        )
    return result
