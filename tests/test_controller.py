import threading
import time
import unittest

from sirius.commands import RESET, SIT, STAND, TRANSITIONS, parse
from sirius.controller import Controller
from sirius.fake import FakeRobot
from sirius.robot import Robot, RobotError

SIT_DOWN = TRANSITIONS[STAND, SIT]


class ControllerTest(unittest.TestCase):
    def setUp(self):
        self.fake = FakeRobot(action_seconds=0.1)
        self.addCleanup(self.fake.close)
        self.log = []
        self.robot = Robot("127.0.0.1", self.fake.port, timeout=2)
        self.dog = Controller(self.robot, log=self.log.append, poll=0.01, start_grace=0.2, settle=0.03)
        self.dog.prepare()

    def do(self, text, wait=True):
        started = self.dog.submit(parse(text)[0])
        if wait:
            self.dog.wait(10)
        return started

    def said(self, words):
        self.assertIn(words, " ".join(self.log))

    def test_prepare_keeps_it_in_place(self):
        self.assertEqual((self.fake.mode, self.fake.paused, self.dog.posture), ("desktop", True, STAND))

    def test_moves_only_through_safe_transitions(self):
        for text in ("sit then shake", "lie down", "sleep", "dance", "sit", "lie down then look left"):
            self.assertTrue(self.do(text), text)
        self.assertEqual(self.fake.unsafe, [])
        self.assertNotIn(RESET, self.fake.played())

    # The fall on 2026-12-31: repeated commands cut moves off and forced a reset.
    def test_repeated_commands_never_interrupt_a_move(self):
        self.fake.action_seconds = 0.4
        self.do("sit", wait=False)
        for _ in range(10):
            self.assertFalse(self.do("sit", wait=False))
            time.sleep(0.02)
        self.dog.wait(5)
        self.assertEqual(self.fake.played(), [SIT_DOWN])
        self.assertEqual((self.dog.posture, self.fake.unsafe), (SIT, []))
        self.said("Still busy")

    # The other half of the fall: an ignored request was counted as done.
    def test_ignored_request_is_not_counted_as_done(self):
        self.do("stretch")
        real = self.robot.play

        def crossed(path, torque):  # something else gets in first
            self.fake.post("action/play", {"file_path": "/x/" + RESET})
            real(path, torque)
        self.robot.play = crossed
        self.do("sit")
        self.assertIsNone(self.dog.posture)
        self.said("instead of")
        self.assertIsNone(self.robot.playing())

    def test_request_that_never_starts_is_noticed(self):
        self.robot.play = lambda path, torque: None
        self.do("sit")
        self.assertIsNone(self.dog.posture)
        self.said("did not start")

    def test_nothing_moves_after_a_stop_until_reset(self):
        self.fake.action_seconds = 5
        self.do("dance", wait=False)
        time.sleep(0.1)
        start = time.monotonic()
        self.assertTrue(self.dog.stop())
        self.assertLess(time.monotonic() - start, 0.5)
        count = len(self.fake.played())
        self.assertFalse(self.do("sit"))
        self.assertEqual(len(self.fake.played()), count)
        self.fake.action_seconds = 0.1
        self.assertTrue(self.dog.reset())
        self.dog.wait(3)
        self.assertEqual((self.fake.played()[-1], self.dog.posture), (RESET, STAND))

    def test_unclear_posture_at_start_means_no_movement(self):
        for height, gravity in ((40, 10), (151, -9), (151, 0)):
            self.fake.height, self.fake.gravity = height, gravity
            dog = Controller(self.robot, log=self.log.append, poll=0.01, settle=0.03)
            dog.prepare()
            self.assertFalse(dog.submit(parse("sit")[0]))
        self.assertEqual(self.fake.played(), [])

    def test_does_not_move_when_tipped_over(self):
        self.fake.gravity = 0.5
        self.do("sit")
        self.dog.reset()
        self.dog.wait(3)
        self.assertEqual(self.fake.played(), [])
        self.said("not upright")

    def test_stop_cancels_the_rest(self):
        self.fake.action_seconds = 0.5
        self.do("sit then dance", wait=False)
        time.sleep(0.2)
        self.dog.stop()
        time.sleep(0.2)
        self.assertEqual(self.fake.played(), [SIT_DOWN])

    def test_speech_from_before_a_stop_is_ignored(self):
        epoch = self.dog.epoch
        self.dog.stop()
        self.assertFalse(self.dog.submit(parse("dance")[0], epoch))

    def test_stop_racing_a_new_command_always_wins(self):
        self.fake.action_seconds = 5
        for i in range(30):
            self.dog.posture = STAND
            epoch = self.dog.epoch
            t = threading.Thread(target=self.dog.submit, args=(parse("dance")[0], epoch))
            t.start()
            time.sleep(i * 0.003)
            self.dog.stop()
            t.join()
            self.assertFalse(self.dog.busy)
            self.assertIsNone(self.robot.playing())

    def test_overlong_action_is_stopped(self):
        self.fake.action_seconds, self.dog.max_action = 5, 0.2
        self.do("dance")
        self.assertIsNone(self.robot.playing())
        self.said("too long")

    def test_one_missed_status_check_is_tolerated(self):
        real, count = self.robot.playing, iter(range(10**6))
        self.dog._settled = lambda **k: True

        def flaky():
            if next(count) % 3 == 1:
                raise RobotError("timed out")
            return real()
        self.robot.playing = flaky
        self.do("sit")
        self.assertEqual(self.dog.posture, SIT)

    def test_lost_robot_is_reported(self):
        self.robot.port = 1  # nothing listens here
        self.assertFalse(self.dog.stop())
        self.said("STOP NOT CONFIRMED")

    def test_never_sends_walking_or_update_commands(self):
        for text in ("dance", "shake", "sleep", "stand"):
            self.do(text)
        allowed = {"action/play", "action/stop", "gait/stop", "behavior/pause", "behavior/random-action", "user/robot-mode"}
        self.assertEqual({path for path, _ in self.fake.calls} - allowed, set())
