"""Measured joint positions: naming the pose, and passing them from the vendor's ROS topic to the helper."""
import io
import json
import os
import tempfile
import time
import unittest
from pathlib import Path

from onboard.joints import Reading, Wish, ask
from sirius.joints import POSTURES, TOLERANCE, name

HEAD = [2056, 1983]


def block(joints, other=0):
    """The 85 numbers as the dog's motor program publishes them."""
    return [other] * 20 + list(joints) + [14] * 12 + [0] * 39


class Naming(unittest.TestCase):
    def test_resting_poses_recorded_on_the_dog(self):
        for posture, joints in POSTURES.items():
            self.assertEqual(name(joints + HEAD), posture)

    def test_standing_after_a_walk(self):
        """2027-01-01, 12:55: one joint was 113 steps away from where it was before."""
        joints = list(POSTURES["stand"])
        joints[7] += 113
        self.assertEqual(name(joints + HEAD), "stand")

    def test_the_head_does_not_matter(self):
        self.assertEqual(name(POSTURES["sit"] + [1500, 2600]), "sit")

    def test_one_joint_out_of_place_is_no_pose(self):
        for posture in POSTURES:
            for leg in range(12):
                joints = list(POSTURES[posture])
                joints[leg] += (TOLERANCE + 1) * (1 if leg % 2 else -1)
                with self.subTest(posture=posture, leg=leg):
                    self.assertNotEqual(name(joints + HEAD), posture)

    def test_no_reading_can_fit_two_poses(self):
        names = list(POSTURES)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                self.assertGreater(max(abs(x - y) for x, y in zip(POSTURES[a], POSTURES[b])), 2 * TOLERANCE)

    def test_nothing_or_nonsense_has_no_name(self):
        for joints in (None, [], [0] * 14, POSTURES["stand"], ["a"] * 14, [float("nan")] * 14):
            self.assertIsNone(name(joints))


class Passing(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(dir="/tmp")  # socket paths must be short
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "now.json"
        self.reading = Reading(self.path)
        self.joints = POSTURES["stand"] + HEAD

    def now(self):
        return json.loads(self.path.read_text())

    def test_picks_the_joints(self):
        self.reading.take(block(self.joints), 5.0)
        self.assertEqual(self.now(), {"joints": self.joints, "at": 5.0})

    def test_a_block_that_stops_changing_grows_old(self):
        """The topic can go on repeating the last block. As with the distance sensor, a new message is no proof."""
        self.reading.take(block(self.joints, 1), 5.0)
        for now in (5.1, 5.2, 9.0):
            self.reading.take(block(self.joints, 1), now)
        self.assertEqual(self.now()["at"], 5.0)

    def test_joints_at_rest_stay_fresh(self):
        """At rest all 14 were unchanged for 44 s, while the rest of the block changed every 36 ms or sooner."""
        self.reading.take(block(self.joints, 1), 5.0)
        self.reading.take(block(self.joints, 2), 5.1)
        self.assertEqual(self.now(), {"joints": self.joints, "at": 5.1})

    def test_a_block_of_another_size_is_not_guessed_at(self):
        """Another firmware may order them differently."""
        self.reading.take(block(self.joints)[:-1], 5.0)
        self.assertFalse(self.path.exists())

    def test_clearing(self):
        self.reading.clear()
        self.reading.take(block(self.joints), 5.0)
        self.reading.clear()
        self.assertFalse(self.path.exists())

    def test_only_wanted_during_a_session(self):
        path = self.path.with_name("wish")
        ask(path)  # nobody there yet: no error
        path.write_text("left behind by an earlier run")
        wish = Wish(path, patience=0.3)
        self.addCleanup(wish.socket.close)
        self.assertFalse(wish.active())
        for _ in range(500):  # nobody empties it: never waits, no error
            ask(path)
        self.assertTrue(wish.active())
        time.sleep(0.4)  # a helper that died
        self.assertFalse(wish.active())

    def test_any_user_may_ask(self):
        """systemd gives the helper and the reader different users, and hides the helper's own folder from the reader."""
        wish = Wish(self.path.with_name("wish"))
        self.addCleanup(wish.socket.close)
        self.assertEqual(os.stat(self.path.with_name("wish")).st_mode & 0o777, 0o666)
