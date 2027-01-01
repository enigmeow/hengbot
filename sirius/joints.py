"""Names the pose from the 14 joint positions the dog measures. Unlike its reported pose, they show what it really does.

Order as in docs/motors-and-simulation.md: 12 for the legs, then 2 for the head. About 4,096 steps a turn.
"""
# Middle of the resting readings in one session with four moves, 2027-01-01 12:52
POSTURES = {
    "stand": [2111, 2259, 2141, 1976, 1807, 1975, 2011, 2147, 2014, 2104, 1968, 2105],
    "sit": [2113, 2033, 2045, 1980, 2058, 2059, 1909, 1861, 2375, 2184, 2225, 1726],
    "lie": [2220, 3446, 2853, 1849, 646, 1238, 1849, 2582, 2846, 2257, 1514, 1270],
}
TOLERANCE = 170  # steps, about 15 degrees. Standing was 113 off after a walk; the closest two postures are 379 apart


def name(joints):
    """"stand", "sit", "lie", or None if any leg joint is out of place. It cannot tell where the dog is or faces."""
    try:
        legs = joints[:12] if len(joints) == 14 else ()
        return next((posture for posture, usual in POSTURES.items()
                     if legs and all(abs(a - b) <= TOLERANCE for a, b in zip(legs, usual))), None)
    except TypeError:
        return None
