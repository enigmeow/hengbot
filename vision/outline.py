"""Find the dog by comparing each frame with a picture of the empty mat. No markers needed.

The camera, the background and the lights must stay as they were in that picture.
"""
from collections import deque
from dataclasses import dataclass

import cv2
import numpy as np

LIMIT = 0.55  # lower makes patches of mat flicker in and out; how different a place must be, as a ratio of brightness (log scale)
LOOSE = 0.35  # for noticing that the whole picture changed
MIN_SHARE = 0.01  # of the picture; the lying dog covers about 0.08
MAX_SHARE = 0.4  # more than this means the light or camera changed, not a dog
CHANGED = "the picture no longer matches the empty mat"
MOVED = "the camera has moved"
MAX_SHIFT = 2  # full-size pixels


@dataclass(frozen=True)
class Dog:
    left: int  # box around the dog, in full-size pixels
    top: int
    width: int
    height: int
    area: int
    middle: tuple
    contours: tuple  # to draw it
    mask: np.ndarray  # half size, 1 where the dog is
    gray: np.ndarray  # half size, brightness corrected for the camera's own adjustments


def _prepare(frame):
    small = cv2.resize(frame, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
    return cv2.GaussianBlur(small, (0, 0), 1.2).astype(np.float32) + 12  # keeps noise in black areas small


class Finder:
    def __init__(self, empty):
        self.shape, self._empty = empty.shape, _prepare(empty)
        self._corners = self._cut(empty)
        self.problem = None  # why the last answer was None

    def _cut(self, frame):
        """The four corners, where the dog rarely is."""
        gray = cv2.GaussianBlur(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 1.5)
        h, w = gray.shape[0] // 3, gray.shape[1] // 5
        return [gray[y, x] for y in (slice(0, h), slice(-h, None)) for x in (slice(0, w), slice(-w, None))]

    def camera_moved(self, frame):
        """True if at least two corners agree that the picture has shifted. Slower: call it now and then."""
        window = cv2.createHanningWindow(self._corners[0].shape[::-1], cv2.CV_32F)
        shifts = []
        for old, new in zip(self._corners, self._cut(frame)):
            (x, y), trust = cv2.phaseCorrelate(old, new, window)
            if trust > 0.3 and np.hypot(x, y) > MAX_SHIFT:
                shifts.append((x, y))
        return any(np.hypot(a[0] - b[0], a[1] - b[1]) < 2 for i, a in enumerate(shifts) for b in shifts[:i])

    def find(self, frame):
        """The Dog, or None. Then problem says whether the picture itself can't be trusted."""
        if frame.shape != self.shape:
            raise ValueError("the empty picture has a different size")
        now = _prepare(frame)
        now /= np.median((now / self._empty)[::4, ::4].reshape(-1, 3), axis=0)  # the camera adjusts its brightness
        ratio = now / self._empty
        change = np.abs(np.log(ratio)).max(axis=2)
        mask = (change > LIMIT).astype(np.uint8)
        self.problem = None
        if np.mean(change > LOOSE) > MAX_SHARE:
            self.problem = CHANGED
            return None
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
        count, labels, stats, middles = cv2.connectedComponentsWithStats(mask)
        if count < 2:
            return None
        best = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        x, y, w, h, area = (int(v) for v in stats[best])
        if area < MIN_SHARE * mask.size:
            return None
        dog = (labels == best).astype(np.uint8)
        contours, _ = cv2.findContours(dog, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        return Dog(x * 2, y * 2, w * 2, h * 2, area * 4, tuple(float(v) * 2 for v in middles[best]),
                   tuple(c * 2 for c in contours), dog, now.mean(axis=2))


class Motion:
    """Is the dog moving? Compares the picture where the dog is with a moment earlier.

    Comparing outlines instead flickers: their edges shift while nothing moves.
    """

    def __init__(self, window=0.3, change=0.15, share=0.03):
        self.window, self.change, self.share, self._recent = window, change, share, deque()

    def update(self, now, dog):
        """True, False, or None when there is not enough to judge."""
        if dog is None:
            self._recent.clear()
            return None
        self._recent.append((now, dog))
        while len(self._recent) > 1 and now - self._recent[1][0] >= self.window:
            self._recent.popleft()
        before, old = self._recent[0]
        if now - before < self.window:
            return None
        where = (old.mask | dog.mask) > 0
        change = np.log(dog.gray[where] / old.gray[where])
        changed = np.abs(change - np.median(change)) > self.change  # all of it changing alike is light
        return bool(changed.mean() > self.share)
