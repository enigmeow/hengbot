"""Name what the dog is doing from what the camera measures.

The limits are first guesses, to be corrected in stage 2 of docs/vision-plan.md.
"""
from collections import deque

from sirius.poses import LIE, POSES, SIT, STAND

NOT_VISIBLE, MOVING, FALLEN, OTHER = "not visible", "moving", "fallen", "other"
LYING_DROP = POSES[STAND]["body tran_z"] - POSES[LIE]["body tran_z"]  # 121
SITTING_DROP = POSES[STAND]["body tran_z"] - POSES[SIT]["body tran_z"]  # 82

FALLEN_TILT = 60  # degrees
FAST, FAST_TILT = 40, 20  # mm and degrees a second
LOST_AFTER = 0.4  # seconds
WINDOW = 0.3  # seconds used to judge speed
HOLD = 0.15  # seconds a new state must last before it is believed


def resting(drop, tilt):
    """drop: mm below the standing height."""
    if abs(drop) < 30 and abs(tilt) < 12:
        return STAND
    if abs(drop - LYING_DROP) < 30 and abs(tilt) < 15:
        return LIE
    if abs(drop - SITTING_DROP) < 35 and 18 < tilt < 52:
        return SIT
    return OTHER


class Watcher:
    def __init__(self, standing_height):
        self.standing_height = standing_height
        self.state, self._maybe, self._since = NOT_VISIBLE, None, 0
        self._recent, self._last_seen = deque(), None

    def update(self, now, sight):
        """Feed every frame, with None when the markers are not seen. Returns the state."""
        if sight:
            self._last_seen = now
            self._recent.append((now, sight))
        while self._recent and now - self._recent[0][0] > WINDOW:
            self._recent.popleft()
        if self._last_seen is None or now - self._last_seen > LOST_AFTER:
            self._recent.clear()
            self.state, self._maybe = NOT_VISIBLE, None  # at once: never keep an old answer
            return self.state
        if sight:
            self._believe(now, self._judge(sight))
        return self.state

    def _judge(self, sight):
        if abs(sight.tilt) > FALLEN_TILT:
            return FALLEN
        (t0, first), (t1, last) = self._recent[0], self._recent[-1]
        if t1 - t0 < WINDOW / 2:
            return self.state if self.state != NOT_VISIBLE else OTHER  # too soon to judge speed
        seconds = t1 - t0
        if (abs(last.height - first.height) > FAST * seconds or abs(last.along - first.along) > FAST * seconds
                or abs(last.tilt - first.tilt) > FAST_TILT * seconds):
            return MOVING
        return resting(self.standing_height - sight.height, sight.tilt)

    def _believe(self, now, state):
        if state == self.state:
            self._maybe = None
        elif state != self._maybe:
            self._maybe, self._since = state, now
        elif now - self._since >= HOLD:
            self.state, self._maybe = state, None
