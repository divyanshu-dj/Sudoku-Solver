"""Geometry and empty-cell tests without loading TensorFlow."""

from pathlib import Path
import unittest

import cv2
import numpy as np

from backend_fastAPI.vision.v2.board import NoBoard, cells, glyphs, locate
from backend_fastAPI.vision.v2.digits import normalize

IMAGES = Path(__file__).resolve().parents[1] / "images"


class BoardTests(unittest.TestCase):
    def test_inner_grid_and_outer_frame(self):
        img = cv2.imread(str(IMAGES / "1.png"))
        _, xs, ys = locate(img)
        for positions in (xs, ys):
            self.assertEqual(len(positions), 10)
            self.assertTrue((np.diff(positions) > 30).all())

    def test_clue_counts(self):
        for name, expected in [("1.png", 30), ("2.png", 25), ("3.png", 29),
                               ("4.png", 25), ("5.jpg", 36)]:
            with self.subTest(sample=name):
                crops = cells(cv2.imread(str(IMAGES / name)))
                self.assertEqual(crops.shape, (81, 60, 60))
                self.assertEqual(sum(g is not None for g in glyphs(crops)), expected)

    def test_reject_unrelated_and_tiny_images(self):
        frame = np.full((320, 400, 3), 250, np.uint8)
        cv2.rectangle(frame, (40, 40), (280, 280), (0, 0, 0), 4)
        for bad in [None, frame, frame[:60], np.zeros_like(frame)]:
            with self.assertRaises(NoBoard):
                cells(bad)

    def test_normalization(self):
        self.assertFalse(normalize(None).any())
        digit = np.zeros((40, 40), np.uint8)
        digit[10:30, 1:7] = 255
        self.assertEqual(cv2.boundingRect(normalize(digit)), (11, 4, 6, 20))
