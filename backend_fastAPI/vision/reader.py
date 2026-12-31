"""Versioned photo entry point shared by the two servers and the CLI."""

from typing import Literal

Version = Literal["v1", "v2"]
DEFAULT_VERSION: Version = "v2"


def predict(image, version: Version = DEFAULT_VERSION):
    if version == "v1":
        from ..model.model import predict_pipeline
        grid = predict_pipeline(image)
        if isinstance(grid, str):
            raise ValueError(grid)
        return {"version": "v1", "grid": grid.tolist()}
    if version != "v2":
        raise ValueError("Choose v1 or v2 for photo recognition.")

    from .v2.recognize import recognize
    from .v2.review import review
    return {"version": "v2", **review(*recognize(image))}


def decode(contents):
    import cv2
    import numpy as np

    if not contents:
        raise ValueError("Empty image")
    try:
        image = cv2.imdecode(np.frombuffer(contents, dtype=np.uint8), cv2.IMREAD_COLOR)
    except cv2.error as error:
        raise ValueError("Invalid image") from error
    if image is None:
        raise ValueError("Invalid image")
    return image
