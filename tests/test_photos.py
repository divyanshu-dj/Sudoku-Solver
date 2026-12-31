"""Integration tests with the bundled networks, no network access required."""

from io import BytesIO
import json
from pathlib import Path
from unittest import TestCase

import cv2
from fastapi.testclient import TestClient

from backend_fastAPI.main import app
from backend_fastAPI.vision.reader import predict
from backend_flask.app import app as flask_app
from benchmarks.benchmark_sudoku import validate
from vision_lab.data import examples

SAMPLES = Path(__file__).resolve().parents[1] / "images"


class PhotoTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.flask = flask_app.test_client()
        cls.raw = (SAMPLES / "5.jpg").read_bytes()
        cls.expected = json.loads((SAMPLES / "5.json").read_text())["grid"]

    @classmethod
    def tearDownClass(cls):
        cls.client.close()

    def test_repository_clues(self):
        for _, key, _, image, expected in examples():
            with self.subTest(sample=key):
                self.assertEqual(predict(image)["grid"], expected.reshape(9, 9).tolist())

    def test_rotation(self):
        image = cv2.imread(str(SAMPLES / "5.jpg"))
        result = predict(cv2.rotate(image, cv2.ROTATE_90_CLOCKWISE))
        self.assertEqual(result["rotation"], 90)
        self.assertEqual(result["grid"], self.expected)

    def test_versions_and_default_solver(self):
        for data in ({}, {"version": "v1"}, {"version": "v2"}):
            fast = self.client.post("/predict", files={"file": ("5.jpg", self.raw)}, data=data)
            flask = self.flask.post("/predict", data={**data, "file": (BytesIO(self.raw), "5.jpg")})
            for result in (fast.json(), flask.get_json()):
                with self.subTest(version=data):
                    self.assertEqual(result["version"], data.get("version", "v2"))
                    if result["version"] == "v1":
                        self.assertEqual(result["grid"][0][8], 8)
                        continue
                    self.assertTrue(result["consistent"])
                    self.assertEqual(result["grid"], self.expected)
                    self.assertEqual(result["suggestions"], [])
                    answer = self.client.post("/solve", json={"grid": result["grid"]}).json()
                    self.assertTrue(answer["solved"])
                    validate(answer["grid"], self.expected)

    def test_bad_upload(self):
        for raw in [b"", b"bad file"]:
            fast = self.client.post("/predict", files={"file": ("x.jpg", raw)})
            self.assertIn("error", fast.json())
            flask = self.flask.post("/predict", data={"file": (BytesIO(raw), "x.jpg")})
            self.assertEqual(flask.status_code, 400)
        fast = self.client.post("/predict", files={"file": ("x.jpg", self.raw)},
                                data={"version": "other"})
        self.assertEqual(fast.status_code, 422)
        flask = self.flask.post("/predict", data={"file": (BytesIO(self.raw), "x.jpg"),
                                                  "version": "other"})
        self.assertEqual(flask.status_code, 400)
