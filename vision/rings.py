"""Find the red rings on the dog's left leg joints, inside its outline.

Seen from its left side with the head on the left, the front joint is the left ring.
Searching the whole picture for red does not work: see docs/vision-plan.md.
"""
import math
from dataclasses import dataclass

import cv2
import numpy as np

RADII = (6, 7.5, 9.5, 12, 15)  # in the half-size picture
MIN_SCORE = 2.5  # real rings: 6.7 to 9.7 live, 3.3 or more in saved video; the rest of the dog: up to 1.1
SPACING = (0.115, 0.21)  # of the picture's width; seen: 0.136 to 0.18. The eye to the front ring is 0.075
APART = 25  # half-size pixels; closer hits are the same ring


@dataclass(frozen=True)
class Rings:
    front: tuple  # middle of each ring, in full-size pixels
    back: tuple
    score: float  # of the weaker ring

    @property
    def spacing(self):
        return math.dist(self.front, self.back)

    @property
    def tilt(self):
        """Degrees, front higher than back is positive. Includes any camera tilt."""
        return math.degrees(math.atan2(self.back[1] - self.front[1], self.back[0] - self.front[0]))


def redness(frame):
    """Pink-red counts, brown-red does not: in brown, green is well above blue."""
    blue, green, red = cv2.split(cv2.GaussianBlur(frame, (0, 0), 1.0).astype(np.float32))
    typical = max(20.0, float(np.mean(green[::8, ::8])))  # so dim light matters less
    return (red - cv2.max(green, blue) - cv2.absdiff(green, blue)) * (120 / typical)


def _kernel(radius):
    """Average on the ring minus average of what surrounds it. Rings may look broken."""
    reach = math.ceil(radius * 2)
    y, x = np.mgrid[-reach:reach + 1, -reach:reach + 1]
    r = np.hypot(x, y)
    ring = (abs(r - radius) <= max(1.5, radius * 0.22)).astype(np.float32)
    outside = ((r > radius * 1.45) & (r <= reach)).astype(np.float32)
    return ring / ring.sum() - outside / outside.sum()


_KERNELS = [_kernel(r) for r in RADII]


def find_rings(frame, dog):
    """Rings, or None unless it is clear which two places on the dog they are."""
    half = cv2.resize(frame, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
    red = np.clip(redness(half) - 5, 0, 30)
    score = np.max([cv2.filter2D(red, cv2.CV_32F, k, borderType=cv2.BORDER_REPLICATE) for k in _KERNELS], axis=0)
    # The outline can have a bite taken out of it at a ring, so search everything it stretches around.
    area = np.zeros(score.shape, np.uint8)
    cv2.fillConvexPoly(area, cv2.convexHull(np.vstack(dog.contours)) // 2, 1)
    score[cv2.dilate(area, np.ones((9, 9), np.uint8)) == 0] = 0
    found = []
    while len(found) < 4:
        _, best, _, (x, y) = cv2.minMaxLoc(score)
        if best < MIN_SCORE:
            break
        found.append((x * 2 + 0.5, y * 2 + 0.5, best))
        cv2.circle(score, (x, y), APART, 0, -1)
    if len(found) == 3:  # its lit eye is a red ring too, and the highest one
        found.remove(min(found, key=lambda ring: ring[1]))
    if len(found) != 2:
        return None
    front, back = sorted(found)
    if not SPACING[0] < math.dist(front[:2], back[:2]) / frame.shape[1] < SPACING[1]:
        return None
    return Rings(front[:2], back[:2], min(front[2], back[2]))
