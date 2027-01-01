"""Name the dog's pose from its outline: standing, sitting, lying, or unsure.

Limits come from one dog, checked against its own pose in 14 films of 2026-12-31 and 2027-01-01 (docs/vision-plan.md).
"""
import math

import cv2

STANDING, SITTING, LYING, UNSURE = "standing", "sitting", "lying", "unsure"
_BODY = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25))


def slope(dog):
    """Degrees the body slopes, without legs and tail. Positive: front higher. None if there is no body."""
    body = cv2.moments(cv2.morphologyEx(dog.mask, cv2.MORPH_OPEN, _BODY), True)
    if not body["m00"]:
        return None
    return math.degrees(math.atan2(2 * body["mu11"], body["mu20"] - body["mu02"]) / 2)


def name(dog):
    """The pose in one picture. Anything not clearly one of the three is unsure."""
    if dog is None or dog.top == 0:  # an arm reaching in from above joins the outline
        return UNSURE
    tall, shape, angle = dog.height / (dog.mask.shape[0] * 2), dog.height / dog.width, slope(dog)
    if angle is None:
        return UNSURE
    # A standing dog whose lower legs are missed can be 0.47 tall, so above 0.41 lying also needs a clear slope.
    if tall < 0.48 and shape < 0.66 and (0 if tall < 0.41 else 22) <= angle < 40:  # seen: tall up to 0.45, shape up to 0.61
        return LYING
    if tall < 0.36 and shape < 0.8 and 0 <= angle < 40:  # turned partly away, so shorter from front to back: seen 0.32, 0.71
        return LYING
    if shape > 0.78 and angle > 42:  # no height: that changes with the distance. Seen: shape from 0.83, slope 46 to 68
        return SITTING
    wide = dog.width / (dog.mask.shape[1] * 2)
    if wide > 0.42:  # too close: a lying dog looked like a standing one from there
        return UNSURE
    if tall > 0.43 and shape > 0.68 and abs(angle) < 18.5:  # seen: 0.44 to 0.63, shape from 0.70, slope up to 16
        return STANDING
    return UNSURE


class Pose:
    """A pose counts only once it has been seen without a break for a moment."""

    def __init__(self, hold=0.3):
        self.hold, self._name, self._since = hold, None, 0

    def update(self, now, dog):
        seen = name(dog)
        if seen != self._name:
            self._name, self._since = seen, now
        return seen if now - self._since >= self.hold else UNSURE
