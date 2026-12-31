"""Find a Sudoku board by its repeating grid lines, then extract its cells."""

import cv2
import numpy as np

PITCH = 60
SIDE = PITCH * 9
DEST = np.float32([[0, 0], [SIDE-1, 0], [SIDE-1, SIDE-1], [0, SIDE-1]])


class NoBoard(ValueError):
    pass


def _candidates(gray):
    """Include inner contours (a screenshot can have a larger outer frame)."""
    h, w = gray.shape
    yield np.float32([[0, 0], [w-1, 0], [w-1, h-1], [0, h-1]])
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    adaptive = cv2.adaptiveThreshold(blur, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                     cv2.THRESH_BINARY_INV, 31, 5)
    closed = cv2.morphologyEx(adaptive, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    _, otsu = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
    seen = set()
    # A connected newspaper caption can distort the hull of the puzzle.
    dark = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C,
                                 cv2.THRESH_BINARY_INV, 15, 12)
    for binary in (adaptive, dark, closed, otsu, cv2.inRange(blur, 160, 255)):
        contours = cv2.findContours(binary, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)[0]
        for c in contours:
            if cv2.contourArea(c) < gray.size * .055:
                continue
            hull = cv2.convexHull(c)
            perimeter = cv2.arcLength(hull, True)
            for fraction in (.015, .035):
                poly = cv2.approxPolyDP(hull, fraction * perimeter, True)
                if len(poly) != 4:
                    continue
                points = poly[:, 0].astype(np.float32)
                # The hull is cyclic. Start at top left and walk clockwise.
                if cv2.contourArea(points, oriented=True) < 0:
                    points = points[::-1]
                points = np.roll(points, -points.sum(axis=1).argmin(), axis=0)
                lengths = np.linalg.norm(points - np.roll(points, 1, axis=0), axis=1)
                key = tuple((points // 3).ravel())
                if lengths.min() >= .52 * lengths.max() and key not in seen:
                    seen.add(key)
                    yield points
                break


def _lines(profile):
    """Find all eight inner lines near the expected pitch after rectification."""
    positions, strength = [0], []
    for center in range(PITCH, SIDE, PITCH):
        window = profile[center-12:center+13]
        # A dark digit can otherwise pull a weak line to the edge of the window.
        offset = int((window + .12 * np.arange(-12, 13) ** 2).argmin())
        positions.append(center - 12 + offset)
        strength.append(np.median(profile[center-24:center+25]) - window.min())
    positions.append(SIDE)
    return np.array(positions), np.array(strength)


def locate(image):
    if image is None or not image.size or min(image.shape[:2]) < 90:
        raise NoBoard("Try a clearer photo with the whole puzzle in view.")
    if max(image.shape[:2]) > 1280:
        scale = 1280 / max(image.shape[:2])
        image = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    best, chosen = -1, None
    for corners in _candidates(gray):
        mat = cv2.getPerspectiveTransform(corners, DEST)
        board = cv2.warpPerspective(gray, mat, (SIDE, SIDE))
        xs, vertical = _lines(board.mean(axis=0))
        ys, horizontal = _lines(board.mean(axis=1))
        contrast = np.concatenate([vertical, horizontal])
        if min(np.count_nonzero(vertical > 5), np.count_nonzero(horizontal > 5)) < 6:
            continue
        # Reward consistent lines across the board, including thin ones.
        score = contrast.mean() + np.percentile(contrast, 15)
        if score > best:
            best, chosen = score, (board, xs, ys)
    if chosen is None:
        raise NoBoard("Could not find a 9 by 9 grid. Include all four corners or enter the clues.")
    return chosen


def _isolate(cell):
    """Exclude grid edges and reject isolated noise before digit recognition."""
    inner = cell[7:53, 7:53]
    _, mask = cv2.threshold(inner, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)
    _, labels, stats, centers = cv2.connectedComponentsWithStats(mask)
    for i in np.argsort(stats[1:, 4])[::-1] + 1:
        x, y, w, h, area = stats[i]
        cx, cy = centers[i]
        if 34 <= area <= 1100 and 10 <= h <= 45 and w <= 45 and 8 < cx < 38 and 8 < cy < 38:
            return np.uint8(labels[y:y+h, x:x+w] == i) * 255
    return None


def cells(image):
    board, xs, ys = locate(image)
    # Divide out slowly changing light across the page before local thresholding.
    lighting = cv2.GaussianBlur(board, (0, 0), 12)
    flat = cv2.divide(board, np.maximum(lighting, 1), scale=220)
    return np.stack([cv2.resize(flat[top:bottom, left:right], (60, 60))
                     for top, bottom in zip(ys, ys[1:])
                     for left, right in zip(xs, xs[1:])])


def glyphs(crops):
    # Measure local contrast away from grid lines. Adapt to the ink on this page.
    center = crops[:, 17:43, 17:43]
    low, high = np.percentile(center, (3, 88), axis=(1, 2))
    contrast = high - low
    minimum = max(15, .4 * np.percentile(contrast, 80))
    return [_isolate(c) if d > minimum else None for c, d in zip(crops, contrast)]
