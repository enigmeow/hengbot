import threading
import time
import unittest

from sirius.commands import TRANSITIONS, parse
from sirius.controller import CLEAR, DONE, FAILED, REFUSED, STOPPED, Controller, TurnLeft, TurnRight, WalkBack, WalkForward
from sirius.fake import FakeRobot
from sirius.poses import LIE, POSES, SIT, STAND, identify
from sirius.robot import Robot, RobotError, turned

SIT_DOWN, LIE_DOWN, GET_UP = TRANSITIONS[STAND, SIT], TRANSITIONS[STAND, LIE], TRANSITIONS[LIE, STAND]


class ControllerTest(unittest.TestCase):
    def setUp(self):
        self.fake = FakeRobot(action_seconds=0.1)
        self.addCleanup(self.fake.close)
        self.log = []
        self.robot = Robot("127.0.0.1", self.fake.port, timeout=2)
        self.dog = self.controller()
        self.assertTrue(self.dog.prepare())

    def controller(self):
        return Controller(self.robot, log=self.log.append, poll=0.01, start_grace=0.2, settle=0.03, takeover=0.2, reset=0.45)

    def do(self, text, wait=True):
        started = self.dog.submit(parse(text)[0])
        if wait:
            self.dog.wait(10)
        return started

    def posture(self):
        return identify(self.fake.pose())

    def said(self, words):
        self.assertIn(words, " ".join(self.log))


class Moving(ControllerTest):
    def test_prepare_keeps_it_in_place(self):
        self.assertEqual((self.fake.mode, self.fake.paused, self.fake.played()), ("desktop", True, []))

    def test_every_move_starts_from_its_own_pose(self):
        for text in ("sit then shake", "lie down", "dance", "sit", "lie down then look left", "sit", "stand"):
            count = len(self.fake.played())
            self.do(text)
            self.assertGreater(len(self.fake.played()), count, text)
        self.assertEqual((self.fake.unsafe, self.log), ([], []))

    def test_first_real_session(self):
        for text, posture in (("look left", STAND), ("look right", STAND), ("sit", SIT), ("stand", STAND), ("lie down", LIE), ("stand", STAND)):
            self.do(text)
            self.assertEqual(self.posture(), posture, text)
        self.assertEqual((self.fake.unsafe, self.log), ([], []))

    def test_already_there(self):
        self.do("stand")
        self.assertEqual(self.fake.played(), [])
        self.said("Already there")

    def test_never_sends_walking_or_update_commands(self):
        for text in ("dance", "shake", "lie down", "stand"):
            self.do(text)
        allowed = {"action/play", "action/stop", "gait/stop", "behavior/pause", "behavior/random-action", "user/robot-mode"}
        self.assertEqual({path for path, _ in self.fake.calls} - allowed, set())


class Fall(ControllerTest):
    """The fall on 2026-12-31."""

    def test_replay(self):
        # Repeats 0.2 s apart, with a robot that takes far longer than that to stop.
        self.fake.action_seconds, self.fake.cancel_seconds = 0.3, 0.3
        for text in ("lie down", "stand up"):
            for _ in range(3):
                self.do(text, wait=False)
                time.sleep(0.02)
            self.dog.wait(5)
        self.assertEqual(self.fake.played(), [LIE_DOWN, GET_UP])
        self.assertEqual((self.posture(), self.fake.unsafe), (STAND, []))

    def test_getting_up_is_refused_when_already_standing(self):
        with self.assertRaisesRegex(RobotError, "starts from the lie pose"):
            self.dog._step(GET_UP, LIE, STAND, threading.Event())
        self.assertEqual(self.fake.played(), [])

    def test_ignored_request_is_not_counted_as_done(self):
        real = self.robot.play

        def crossed(path, torque):  # something else gets in first
            self.fake.post("action/play", {"file_path": "/x/stand_default_yawn_brief.avi"})
            real(path, torque)
        self.robot.play = crossed
        self.do("lie down then stand")
        self.said("instead of")
        self.assertIsNone(self.robot.playing())
        self.assertNotIn(GET_UP, self.fake.played())

    def test_pose_changed_by_something_else_mid_sequence(self):
        real = self.robot.play

        def play(path, torque):
            real(path, torque)
            time.sleep(0.05)
            self.fake.end = POSES[STAND]  # it ends up standing, not lying
        self.robot.play = play
        self.do("lie down then sit")
        self.assertEqual(self.fake.played(), [LIE_DOWN])
        self.said("did not end in the lie pose")


class Refusing(ControllerTest):
    def test_new_command_is_refused_while_busy(self):
        self.fake.action_seconds = 0.4
        self.assertTrue(self.do("dance", wait=False))
        self.assertFalse(self.do("sit", wait=False))
        self.dog.wait(5)
        self.assertEqual(len(self.fake.played()), 1)
        self.said("Still busy")

    def test_waits_for_the_dogs_own_action_to_end(self):
        self.fake.playing_until = time.monotonic() + 0.3  # standing still, but busy
        self.do("sit")
        self.assertEqual((self.fake.played(), self.fake.ignored), ([SIT_DOWN], []))

    def test_request_that_never_starts_is_noticed(self):
        self.robot.play = lambda path, torque: None
        self.do("sit")
        self.said("did not start")

    def test_unknown_pose_means_no_movement(self):
        self.fake.put({k: (v + POSES[LIE][k]) / 2 for k, v in POSES[STAND].items()})
        self.do("sit")
        self.assertEqual(self.fake.played(), [])
        self.said("not in a pose I know")

    def test_prepare_sends_nothing_if_not_standing(self):
        halfway = {k: (v + POSES[LIE][k]) / 2 for k, v in POSES[STAND].items()}
        for pose, gravity, busy in ((halfway, 10, False), (STAND, -9, False), (STAND, 0, False), (LIE, 10, True), (LIE, 10, False), (SIT, 10, False)):
            self.fake.put(pose)
            self.fake.gravity, self.fake.playing_until = gravity, time.monotonic() + 9 if busy else 0
            sent = len(self.fake.calls)
            dog = self.controller()
            self.assertFalse(dog.prepare())
            self.assertEqual((len(self.fake.calls), dog.took_over), (sent, False))

    def test_takes_over_a_dog_that_sways_until_paused(self):
        self.fake.paused, self.fake.sway = False, 10
        self.assertTrue(self.controller().prepare())

    def test_refuses_a_dog_that_keeps_moving_while_its_status_says_idle(self):
        self.fake.sway, self.fake.sways_when_paused = 5, True  # small enough to match standing
        dog, real = self.controller(), Controller._settled
        dog._settled = lambda **k: real(dog, **{**k, "timeout": 0.6})
        self.assertFalse(dog.prepare())
        self.do_with(dog, "sit")
        self.assertEqual(self.fake.played(), [])

    def do_with(self, dog, text):
        dog.submit(parse(text)[0])
        dog.wait(5)

    def test_does_not_move_when_tipped_over(self):
        self.fake.gravity = 0.5
        self.do("sit")
        self.assertEqual(self.fake.played(), [])
        self.said("not upright")

    def test_missing_pose_numbers_are_not_trusted(self):
        pose = dict(POSES[STAND])
        del pose["BackLeftLeg x"]
        self.assertIsNone(identify(pose))

    def test_lost_robot_is_reported(self):
        self.robot.port = 1  # nothing listens here
        self.assertFalse(self.dog.stop())
        self.said("STOP NOT CONFIRMED")

    def test_one_missed_status_check_is_tolerated(self):
        real, count = self.robot.playing, iter(range(10**6))
        self.dog._settled = lambda **k: True

        def flaky():
            if next(count) % 3 == 1:
                raise RobotError("timed out")
            return real()
        self.robot.playing = flaky
        self.do("sit")
        self.assertEqual((self.posture(), self.log), (SIT, []))


class Stopping(ControllerTest):
    def test_stop_midway_then_no_more_movement(self):
        self.fake.action_seconds, self.fake.cancel_seconds = 1, 0.2
        self.do("lie down then stand", wait=False)
        time.sleep(0.4)
        start = time.monotonic()
        self.assertTrue(self.dog.stop())
        self.assertLess(time.monotonic() - start, 0.5)
        self.do("sit")  # waits for the slow stop, then finds an in-between pose
        self.assertEqual(self.fake.played(), [LIE_DOWN])
        self.said("not in a pose I know")

    def test_stop_during_a_trick_can_carry_on(self):
        self.fake.action_seconds = 0.5
        self.do("dance", wait=False)
        time.sleep(0.2)
        self.dog.stop()
        self.do("sit")
        self.assertEqual((self.posture(), self.fake.unsafe), (SIT, []))

    def test_speech_from_before_a_stop_is_ignored(self):
        epoch = self.dog.epoch
        self.dog.stop()
        self.assertFalse(self.dog.submit(parse("dance")[0], epoch))

    def test_stop_racing_a_new_command_always_wins(self):
        self.fake.action_seconds = 5
        for i in range(30):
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


class Walking(ControllerTest):
    def walk(self, seconds=0.5):
        return self.dog.run(WalkBack(seconds), None, STAND)

    def test_walks_then_stops_and_leaves_walking_mode(self):
        self.assertEqual(self.walk().status, DONE)
        self.assertEqual(len(self.fake.walked), 1)
        self.assertLess(self.fake.walked[0], 1)
        self.assertEqual((self.fake.walking_since, self.fake.mode), (None, "desktop"))

    def test_only_short_and_only_from_standing(self):
        self.assertEqual([self.walk(s).status for s in (0, 5, float("nan"))], [REFUSED] * 3)
        self.fake.put(LIE)
        self.assertEqual(self.walk().status, REFUSED)
        self.assertEqual(self.fake.walked, [])

    def test_stop_ends_it(self):
        threading.Timer(0.6, self.dog.stop).start()
        self.assertEqual(self.walk(1.5).status, STOPPED)
        self.assertIsNone(self.fake.walking_since)
        self.assertLess(sum(self.fake.walked), 1.2)

    def test_a_walk_the_dog_ignores_is_a_failure(self):
        """As on 2026-12-31: accepted, but the legs never moved."""
        self.fake.walk_delay = 99
        result = self.walk()
        self.assertEqual(result.status, FAILED)
        self.assertIn("did not move", result.reason)
        self.assertIsNone(self.fake.walking_since)

    def test_the_reset_move_does_not_count_as_walking(self):
        self.fake.motor_mode = 0
        self.assertEqual(self.walk().status, DONE)
        self.assertEqual((self.fake.resets, len(self.fake.walked), self.fake.unsafe), (1, 2, []))
        self.assertLess(self.fake.walked[0], 0.3)  # the command behind the reset also walks, until it is stopped

    def test_an_answer_that_hangs_stops_the_walk(self):
        """Without new commands the real dog does not stop by itself."""
        answer = self.fake.get
        self.fake.get = lambda path: (path == "transform/status" and self.fake.walking_since and time.sleep(1.5)) or answer(path)
        for walk in (WalkBack(1), WalkForward(1)):
            with self.subTest(walk.direction):
                self.fake.walked.clear()
                result = self.dog.run(walk, None, STAND)
                self.assertEqual(result.status, FAILED)
                self.assertIn("answer", result.reason)
                self.assertLess(sum(self.fake.walked), 0.9)

    def test_tipping_over_ends_it(self):
        self.dog._may_start = lambda *args: setattr(self.fake, "gravity", 0) or True
        self.assertEqual(self.walk(1.5).status, FAILED)
        self.assertIsNone(self.fake.walking_since)
        self.assertLess(sum(self.fake.walked), 1)

    def test_losing_the_mac_ends_it(self):
        self.dog.permit = lambda: "The Mac has gone quiet" if self.fake.walking_since else None
        self.assertEqual(self.walk(1.5).status, FAILED)
        self.assertIsNone(self.fake.walking_since)
        self.assertLess(sum(self.fake.walked), 0.5)

    def test_a_lost_stop_is_sent_again(self):
        left = [2]

        def fault(path):
            if path == "gait/stop" and self.fake.walking_since and left[0]:
                left[0] -= 1
                return "error"
        self.fake.fault = fault
        self.assertEqual(self.walk().status, DONE)
        self.assertIsNone(self.fake.walking_since)


class Turning(ControllerTest):
    """On the spot. The dog limits every turn itself, by time and by its own sense of direction."""

    def turn(self, turn):
        before = self.fake.heading
        return self.dog.run(turn, None, STAND), turned(before, self.fake.heading)

    def moves(self):
        return {path for path, _ in self.fake.calls if path.startswith("gait/move")}

    def test_both_ways(self):
        for turn, way in ((TurnLeft(0.5), 1), (TurnRight(0.5), -1)):
            with self.subTest(turn.direction):
                self.fake.calls.clear()
                result, degrees = self.turn(turn)
                self.assertEqual((result.status, self.moves()), (DONE, {"gait/move/" + turn.direction}))
                self.assertTrue(10 < degrees * way < 40, degrees)
                self.assertEqual((self.fake.walking_since, self.fake.mode), (None, "desktop"))

    def test_degrees_across_the_back(self):
        self.assertEqual([turned(a, b) for a, b in ((10, 30), (30, 10), (170, -170), (-170, 170))], [20, -20, 20, -20])
        self.fake.heading = 175
        self.assertTrue(10 < self.turn(TurnLeft(0.5))[1] < 40)

    def test_only_short_ones(self):
        for seconds in (0, 1.1, float("nan")):
            self.assertEqual(self.turn(TurnLeft(seconds))[0].status, REFUSED)
        self.assertEqual(self.moves(), set())

    def test_turning_much_further_than_expected_ends_it(self):
        self.fake.turn_rate = 200
        result, degrees = self.turn(TurnRight(1))
        self.assertEqual(result.status, FAILED)
        self.assertIn("degrees", result.reason)
        self.assertLess(abs(degrees), 100)  # a whole second would be about 180

    def test_may_turn_away_from_what_stops_a_walk(self):
        self.fake.ahead = CLEAR - 50
        self.assertEqual(self.dog.run(WalkForward(0.5), None, STAND).status, REFUSED)
        self.assertEqual(self.turn(TurnLeft(0.5))[0].status, DONE)
        self.assertEqual(self.fake.ahead, CLEAR - 50)

    def test_not_with_something_right_at_its_nose(self):
        for near in (130, 220):
            with self.subTest(near):
                self.fake.ahead = near
                result = self.turn(TurnLeft(0.5))[0]
                self.assertEqual((result.status, self.moves()), (REFUSED, set()))
                self.assertIn("won't turn left", result.reason)

    def test_something_that_appears_ends_it(self):
        def appear():
            while not self.fake.walking_since:
                time.sleep(0.005)
            time.sleep(0.25)
            self.fake.ahead = 120
        threading.Thread(target=appear, daemon=True).start()
        result = self.turn(TurnLeft(1))[0]
        self.assertEqual(result.status, FAILED)
        self.assertIn("in front", result.reason)

    def test_the_reset_move_never_turns_it(self):
        self.fake.motor_mode = 0
        self.assertEqual(self.turn(TurnLeft(0.5))[0].status, DONE)
        self.assertEqual((self.fake.calls[[p.startswith("gait/move") for p, _ in self.fake.calls].index(True)][0], self.fake.unsafe),
                         ("gait/move/backward", []))


class WalkingForward(ControllerTest):
    """Its distance sensor must see free space before and during every step forwards."""

    def walk(self, seconds=0.5):
        return self.dog.run(WalkForward(seconds), None, STAND)

    def moves(self):
        return [path for path, _ in self.fake.calls if path.startswith("gait/move")]

    def refused(self, why):
        result = self.walk()
        self.assertEqual((result.status, self.moves()), (REFUSED, []))
        self.assertIn(why, result.reason)

    def stopped_early(self, why, within=0.6):
        began = time.monotonic()
        result = self.walk(1)
        self.assertEqual(result.status, FAILED)
        self.assertIn(why, result.reason)
        self.assertIsNone(self.fake.walking_since)
        self.assertLess(sum(self.fake.walked), within)
        return time.monotonic() - began

    def once_walking(self, change):
        def watch():
            while not self.fake.walking_since:
                time.sleep(0.005)
            time.sleep(0.25)
            change()
        threading.Thread(target=watch, daemon=True).start()

    def test_walks_when_the_way_is_free(self):
        self.assertEqual(self.walk().status, DONE)
        self.assertEqual((set(self.moves()), len(self.fake.walked), self.fake.mode), ({"gait/move/forward"}, 1, "desktop"))

    def test_refuses_with_something_in_front(self):
        self.fake.ahead = CLEAR - 10
        self.refused("in front")

    def test_refuses_with_something_low_right_in_front(self):
        self.fake.floor = 90
        self.refused("low")

    def test_refuses_where_it_sees_no_floor(self):
        """The edge of a step, or a sensor that sees nothing at all."""
        self.fake.floor = 2047
        self.refused("no floor")

    def test_refuses_without_a_working_sensor(self):
        for what in ("error", "drop"):
            with self.subTest(what):
                self.fake.fault = lambda path: path == "sensor/tof" and what
                self.refused("distance sensor")
        self.fake.fault = lambda path: None
        self.fake.distance_age = 5000
        self.refused("distance sensor")
        self.fake.distance_age = 1
        self.fake.distances = [[{"distance_mm": 0, "valid": False}] * 4] * 4
        self.refused("distance sensor")

    def test_only_shorter_than_backwards(self):
        self.assertEqual([self.walk(s).status for s in (0, 1.2, float("nan"))], [REFUSED] * 3)
        self.assertEqual(self.moves(), [])

    def test_something_that_appears_ends_it(self):
        self.once_walking(lambda: setattr(self.fake, "ahead", 300))
        self.stopped_early("in front")

    def test_stops_before_it_reaches_what_is_in_front(self):
        self.fake.ahead = CLEAR + 60
        self.stopped_early("in front", 0.8)
        self.assertGreater(self.fake.ahead, CLEAR - 190)

    def test_losing_sight_of_the_floor_ends_it(self):
        """Too late for an edge: it sees the floor only just ahead of its feet. So this is no protection from falling."""
        self.once_walking(lambda: setattr(self.fake, "floor", 2047))
        self.stopped_early("no floor", 0.85)

    def test_one_picture_without_floor_does_not_end_it(self):
        """Seen on the real dog while it walked and swayed."""
        def blink():
            self.fake.floor = 2047
            time.sleep(0.1)
            self.fake.floor = 220
        self.once_walking(blink)
        self.assertEqual(self.walk(0.8).status, DONE)

    def test_a_sensor_that_hangs_ends_it_quickly(self):
        self.once_walking(lambda: setattr(self.fake, "fault", lambda path: path == "sensor/tof" and (time.sleep(3) or "drop")))
        self.stopped_early("distance sensor", 0.7)

    def test_a_picture_that_stops_changing_ends_it(self):
        """It still answers, and says how old its picture is."""
        def freeze():
            began, age = time.monotonic(), self.fake.distance_age
            picture = self.fake._distances()
            self.fake._tof = lambda: {"distances_2d": picture, "data_age_ms": age + (time.monotonic() - began) * 1000}
        self.once_walking(freeze)
        self.stopped_early("old", 0.7)

    def test_a_stuck_sensor_that_claims_to_be_fresh_ends_it(self):
        """The age on the real dog is that of the message, found on 2027-01-01. So the pictures must change, too."""
        self.once_walking(lambda: setattr(self.fake, "every", 99))
        self.stopped_early("same picture", 1.05)

    def test_refuses_with_a_stuck_sensor_that_claims_to_be_fresh(self):
        self.fake._tof()
        self.fake.every = 99
        self.refused("same picture")

    def test_a_picture_that_comes_late_does_not_end_it(self):
        self.once_walking(lambda: setattr(self.fake, "every", 0.24))
        result = self.walk(0.8)
        self.assertEqual((result.status, result.reason), (DONE, ""))

    def test_refuses_a_picture_older_than_a_step_allows(self):
        self.fake.distance_age = 300
        self.refused("old")

    def test_a_late_start_of_the_legs_does_not_make_it_longer(self):
        """Time from the first command counts too, not only from when the legs are seen to move."""
        self.fake.walk_delay = 0.7
        self.assertEqual(self.walk(0.5).status, DONE)
        self.assertLess(sum(self.fake.walked), 1.25)

    def test_slow_answers_about_its_pose_do_not_make_it_longer(self):
        slow = self.fake.get

        def get(path):
            if path == "transform/status" and self.fake.walking_since:
                time.sleep(0.8)
            return slow(path)
        self.fake.get = get
        self.walk(0.5)
        self.assertLess(sum(self.fake.walked), 2)
        self.assertLess(len(self.moves()), 3)  # without new commands the real dog stops by itself

    def test_a_narrow_thing_counts(self):
        self.fake.ahead, self.fake.narrow = CLEAR - 10, True
        self.refused("in front")

    def once_reading(self, mm, seconds):
        def stray():
            picture = self.fake._distances()
            picture[1][2] = {"distance_mm": mm, "valid": True}
            self.fake.distances = picture
            time.sleep(seconds)
            self.fake.distances = None
        self.once_walking(stray)

    def test_one_stray_reading_just_under_the_limit_does_not_end_it(self):
        """Seen on the real dog: a single cell, in a single picture."""
        self.once_reading(400, 0.2)
        self.assertEqual(self.walk(0.8).status, DONE)

    def test_a_reading_just_under_the_limit_that_stays_ends_it(self):
        self.once_reading(400, 2)
        self.stopped_early("in front", 0.8)

    def test_one_reading_far_under_the_limit_ends_it(self):
        self.once_reading(250, 0.09)
        self.stopped_early("in front", 0.6)

    def test_the_reset_move_comes_first_and_the_way_is_checked_again(self):
        self.fake.motor_mode = 0
        reset = self.fake.post

        def post(path, body):
            if path.startswith("gait/move"):
                self.fake.ahead = 300
            return reset(path, body)
        self.fake.post = post
        self.assertEqual(self.walk().status, REFUSED)
        self.assertEqual((len(self.fake.walked), "gait/move/forward" in self.moves(), self.fake.unsafe), (1, False, []))

    def test_backwards_does_not_care_what_is_in_front(self):
        self.fake.ahead = 100
        self.assertEqual(self.dog.run(WalkBack(0.4), None, STAND).status, DONE)
