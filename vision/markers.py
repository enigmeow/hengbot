"""Find the printed markers and measure the body's height and tilt. Setup: docs/vision-plan.md."""
import math
from dataclasses import dataclass

import cv2
import numpy as np

FLOOR, BODY = 0, 1
DICTIONARY = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
_options = cv2.aruco.DetectorParameters()
_options.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_CONTOUR  # most accurate on blurred, noisy drawn scenes
_detector = cv2.aruco.ArucoDetector(DICTIONARY, _options)


@dataclass(frozen=True)
class Sight:
    height: float  # mm from the bottom of the floor marker to the middle of the body marker
    along: float  # mm to the right of the floor marker
    tilt: float  # degrees, nose up is positive, from -180 to 180


def find(frame):
    """{marker id: 4 corners, from its own top left, clockwise}"""
    corners, ids, _ = _detector.detectMarkers(frame)
    return {} if ids is None else {int(i): c.reshape(4, 2) for i, c in zip(np.ravel(ids), corners)}


def measure(found, marker_mm):
    """A Sight, or None unless both markers are seen."""
    if FLOOR not in found or BODY not in found:
        return None
    floor, body = found[FLOOR], found[BODY]
    right = (floor[1] - floor[0]) + (floor[2] - floor[3])
    right = right / np.linalg.norm(right)
    up = np.array([right[1], -right[0]])  # picture y points down
    scale = marker_mm / np.mean([np.linalg.norm(body[i] - body[i - 1]) for i in range(4)])
    offset = body.mean(axis=0) - (floor[2] + floor[3]) / 2
    top = (body[1] - body[0]) + (body[2] - body[3])
    # The head is on the left, so nose up means the marker's right side goes down.
    tilt = math.degrees(math.atan2(-float(top @ up), float(top @ right)))
    return Sight(float(offset @ up) * scale, float(offset @ right) * scale, tilt)


def picture(marker, pixels=400):
    """A marker with the white border it needs."""
    border = pixels // 4
    return cv2.copyMakeBorder(cv2.aruco.generateImageMarker(DICTIONARY, marker, pixels), *[border] * 4, cv2.BORDER_CONSTANT, value=255)
