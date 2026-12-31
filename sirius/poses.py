"""Known resting poses, and telling which one the dog is in.

The numbers are the first and last frames of the robot's own 2.4.5 action files, which
agree with each other. Lengths are in the robot's units (probably mm), angles in radians.
"""
import math

STAND, SIT, SIT_HAPPY, LIE = "stand", "sit", "sit_happy", "lie"
LEGS = ("FrontLeftLeg", "FrontRightLeg", "BackLeftLeg", "BackRightLeg")

# Standing also covers the walking stance, up to 12 away. The two sits are 20 apart.
# In the 2026-12-31 fall the poses were 58 to 121 away.
MAX_LENGTH, MAX_ANGLE = 15, 0.25


def _pose(pitch, x, z, front, back):
    pose = {"body pitch": pitch, "body roll": 0, "body yaw": 0, "body tran_x": x, "body tran_y": 0, "body tran_z": z}
    for leg in LEGS:
        pose |= {f"{leg} x": front if "Front" in leg else back, f"{leg} y": 69.7 if "Left" in leg else -69.7, f"{leg} z": 0}
    return pose


POSES = {
    STAND: _pose(0, -10, 161.6, 79.2, -79.2),
    SIT: _pose(-0.61, -11, 79.6, 124.2, 6.4),
    SIT_HAPPY: _pose(-0.68, -17, 86.6, 104.7, 5.9),
    LIE: _pose(-0.04, -10, 40.6, 189, -8),
}


def flatten(body, feet, head=None):
    """Return {name: number}, with x forward and y left.

    Some of the robot's data uses axes turned by 90 degrees and says so with a body yaw
    near -1.57, so the same stance looks different until it is turned back.
    """
    body = dict(body)
    turns = round(body.get("yaw", 0) / (math.pi / 2))
    if "yaw" in body:
        body["yaw"] -= turns * math.pi / 2

    def turn(point, x, y):
        point = dict(point)
        if x in point and y in point:
            for _ in range(turns % 4):
                point[x], point[y] = point[y], -point[x]
        return point
    flat = {f"body {k}": v for k, v in turn(body, "tran_x", "tran_y").items()}
    flat |= {f"head {k}": v for k, v in (head or {}).items()}
    for leg in LEGS:
        flat |= {f"{leg} {k}": v for k, v in turn(feet.get(leg, {}), "x", "y").items()}
    return {k: float(v) for k, v in flat.items() if isinstance(v, (int, float))}


def _worst(pose, posture):
    """How far a pose is from a posture; over 1 is too far. Missing numbers count as too far."""
    return max(abs(pose.get(k, math.inf) - v) / (MAX_LENGTH if _is_length(k) else MAX_ANGLE)
               for k, v in POSES[posture].items())


def _is_length(name):
    return "tran" in name or name[-2:] in (" x", " y", " z")


def moved(a, b):
    """Has the body or a foot moved between two poses? The head doesn't count."""
    return any(abs(a.get(k, math.inf) - b.get(k, math.inf)) > (1 if _is_length(k) else 0.02) for k in POSES[STAND])


def matches(pose, posture):
    return _worst(pose, posture) <= 1


def identify(pose):
    """The posture this pose is, or None. The head may point anywhere."""
    best = min(POSES, key=lambda p: _worst(pose, p))
    return best if matches(pose, best) else None
