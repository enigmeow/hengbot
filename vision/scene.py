"""Draw a pretend side view of the dog's markers, for tests."""
import cv2
import numpy as np

from .markers import BODY, FLOOR, picture

SIZE = (1280, 720)


def draw(height, tilt=0, along=350, marker_mm=50, px_per_mm=1.4, camera_roll=0, hide=(), noise=0, blur=0):
    """Same units and signs as markers.Sight."""
    frame = np.full((SIZE[1], SIZE[0]), 150, np.uint8)
    floor = np.array([300.0, 640.0])
    side = marker_mm * px_per_mm
    for marker, middle, nose_up in ((FLOOR, floor - [0, side / 2], 0),
                                    (BODY, floor + np.array([along, -height]) * px_per_mm, tilt)):
        if marker in hide:
            continue
        art = picture(marker)
        n = art.shape[0]
        # The black square is 400 of the 600 pixels; the rest is its white border.
        matrix = cv2.getRotationMatrix2D((n / 2, n / 2), -nose_up, side / 400)
        matrix[:, 2] += middle - n / 2
        shape = SIZE
        warped = cv2.warpAffine(art, matrix, shape, flags=cv2.INTER_AREA)
        mask = cv2.warpAffine(np.full_like(art, 255), matrix, shape)
        frame = np.where(mask > 127, warped, frame)
    if camera_roll:
        frame = cv2.warpAffine(frame, cv2.getRotationMatrix2D((SIZE[0] / 2, SIZE[1] / 2), camera_roll, 1), SIZE, borderValue=150)
    if blur:
        frame = cv2.GaussianBlur(frame, (0, 0), blur)
    if noise:
        frame = np.clip(frame + np.random.default_rng(1).normal(0, noise, frame.shape), 0, 255).astype(np.uint8)
    return cv2.cvtColor(frame.astype(np.uint8), cv2.COLOR_GRAY2BGR)
