"""What each command reports back, and what happens when the dog is unfit or unreliable."""
import threading
import time
import unittest

from sirius.commands import TRANSITIONS, parse
from sirius.controller import DONE, FAILED, MAX_LEG_TEMP, MIN_CHARGE, REFUSED, STOPPED
from sirius.poses import LIE, POSES, SIT, STAND

from .test_controller import GET_UP, LIE_DOWN, SIT_DOWN, ControllerTest


class FaultTest(ControllerTest):
    def run_words(self, text):
        return self.dog.run(parse(text)[0])

    def check(self, result, status, reason="", completed=()):
        self.assertEqual((result.status, result.completed), (status, completed), result)
        self.assertIn(reason, result.reason)

    def refuses(self, reason):
        """A move is refused for this reason, and nothing is played."""
        self.check(self.run_words("sit"), REFUSED, reason)
        self.assertEqual(self.fake.played(), [])


class Results(FaultTest):
    def test_done_lists_the_moves(self):
        self.check(self.run_words("lie down then stand"), DONE, completed=(LIE_DOWN, GET_UP))

    def test_already_there_is_done(self):
        self.check(self.run_words("stand"), DONE, "Already there")

    def test_wait_gives_the_result_too(self):
        self.assertTrue(self.dog.submit(parse("sit")[0]))
        self.check(self.dog.wait(5), DONE, completed=(SIT_DOWN,))

    def test_wait_gives_nothing_while_still_moving(self):
        self.fake.action_seconds = 1
        self.dog.submit(parse("sit")[0])
        self.assertIsNone(self.dog.wait(0.05))
        self.dog.stop()

    def test_busy_is_refused_and_leaves_the_running_move_alone(self):
        self.fake.action_seconds = 0.4
        self.dog.submit(parse("sit")[0])
        self.check(self.run_words("dance"), REFUSED, "busy")
        self.check(self.dog.wait(5), DONE, completed=(SIT_DOWN,))

    def test_words_from_before_a_stop_are_refused(self):
        epoch = self.dog.epoch
        self.dog.stop()
        self.check(self.dog.run(parse("dance")[0], epoch), REFUSED, "stop")

    def test_nothing_runs_after_a_failed_takeover(self):
        self.fake.put(LIE)
        self.assertFalse(self.dog.prepare())
        self.check(self.dog.run(parse("stand")[0]), REFUSED, "not taken over")
        self.assertEqual(self.fake.played(), [])

    def test_unknown_pose_is_refused(self):
        self.fake.put({k: v + 40 for k, v in self.fake.pose().items()})
        self.refuses("not in a pose I know")

    def test_ignored_request_is_a_failure(self):
        self.robot.play = lambda path, torque: None
        self.check(self.run_words("sit"), FAILED, "did not start")

    def test_stopped_midway(self):
        self.fake.action_seconds = 1
        self.dog.submit(parse("lie down then stand")[0])
        time.sleep(0.3)
        self.dog.stop()
        self.check(self.dog.wait(5), STOPPED)

    def test_a_bug_is_a_failure_not_silence(self):
        def broken():
            raise ValueError("unexpected")
        self.robot.pose = broken
        self.addCleanup(setattr, threading, "excepthook", threading.excepthook)
        threading.excepthook = lambda args: None
        self.check(self.run_words("sit"), FAILED, "unexpected")


class Unfit(FaultTest):
    def test_low_battery(self):
        self.fake.charge = MIN_CHARGE - 0.01
        self.refuses("Battery")

    def test_says_what_to_do_when_it_becomes_unfit(self):
        # Its own behaviour is paused, so it won't lie down by itself.
        for break_it in (lambda: setattr(self.fake, "charge", 0.2), lambda: self.fake.legs.update(back_left=MAX_LEG_TEMP)):
            self.fake.charge = 0.9
            break_it()
            self.refuses("Support the dog and switch it off")

    def test_enough_battery(self):
        self.fake.charge = MIN_CHARGE
        self.check(self.run_words("sit"), DONE, completed=(SIT_DOWN,))

    def test_charging(self):
        self.fake.current = 1.2
        self.refuses("charging")

    def test_one_hot_leg(self):
        self.fake.legs["back_left"] = MAX_LEG_TEMP
        self.refuses("back_left")

    def test_warm_legs_are_fine(self):
        self.fake.legs["back_left"] = MAX_LEG_TEMP - 1
        self.check(self.run_words("sit"), DONE, completed=(SIT_DOWN,))

    def test_unreadable_battery(self):
        for fault in ("error", "drop"):
            self.fake.fault = lambda path: fault if path == "battery/status" else None
            self.refuses("battery")

    def test_unreadable_temperature(self):
        for fault in ("error", "drop"):
            self.fake.fault = lambda path: fault if path == "motor/temperature" else None
            self.refuses("temperature")

    def test_readings_that_are_not_numbers(self):
        for charge, leg in ((None, 30), (float("nan"), 30), (0.9, None), (0.9, float("nan"))):
            self.fake.charge, self.fake.legs["front_left"] = charge, leg
            self.refuses("")

    def test_unreadable_current(self):
        for current in (None, float("nan")):
            self.fake.current = current
            self.refuses("battery")

    def test_a_missing_leg_is_not_trusted(self):
        del self.fake.legs["front_right"]
        self.refuses("front_right")

    def test_checked_again_before_every_step(self):
        real = self.robot.play

        def play(path, torque):
            real(path, torque)
            self.fake.charge = 0.1
        self.robot.play = play
        self.check(self.run_words("lie down then stand"), REFUSED, "Battery", (LIE_DOWN,))
        self.assertEqual(self.fake.played(), [LIE_DOWN])

    def test_stop_is_not_held_up_by_a_slow_battery_reading(self):
        asked, reading, release = [], threading.Event(), threading.Event()
        self.addCleanup(release.set)

        def slow(path):
            asked.append(path)
            if path == "battery/status":
                reading.set()
                release.wait(5)
        self.fake.fault = slow
        before = len(self.fake.calls)
        self.dog.submit(parse("sit")[0])
        self.assertTrue(reading.wait(2))
        stopping = threading.Thread(target=self.dog.stop)
        stopping.start()
        deadline = time.monotonic() + 1
        while ("action/stop", {}) not in self.fake.calls[before:] and time.monotonic() < deadline:
            time.sleep(0.01)
        self.assertIn(("action/stop", {}), self.fake.calls[before:])  # sent while the reading still hangs
        release.set()
        stopping.join(5)
        self.check(self.dog.wait(5), STOPPED)
        self.assertNotIn("motor/temperature", asked)  # and nothing more is read first
        self.assertEqual(self.fake.played(), [])


class TakingOver(FaultTest):
    def test_leaves_an_unfit_dog_alone(self):
        # Pausing it would also pause the lie-down it does by itself when its battery is low.
        faults = (("Battery", lambda: setattr(self.fake, "charge", 0.2)),
                  ("charging", lambda: setattr(self.fake, "current", 1.2)),
                  ("back_left", lambda: self.fake.legs.update(back_left=MAX_LEG_TEMP)),
                  ("battery", lambda: setattr(self.fake, "fault", lambda path: "error" if path == "battery/status" else None)),
                  ("temperature", lambda: setattr(self.fake, "fault", lambda path: "drop" if path == "motor/temperature" else None)))
        fit = {"charge": self.fake.charge, "current": self.fake.current, "legs": dict(self.fake.legs), "fault": self.fake.fault}
        for posture in (STAND, SIT):
            for reason, break_it in faults:
                self.fake.put(posture)
                for name, value in fit.items():
                    setattr(self.fake, name, dict(value) if name == "legs" else value)
                break_it()
                self.log.clear()
                sent, dog = len(self.fake.calls), self.controller()
                self.assertFalse(dog.prepare(), reason)
                self.assertEqual((len(self.fake.calls), dog.took_over), (sent, False), reason)
                self.said(reason)
                self.assertNotIn("Support the dog", " ".join(self.log))  # it still looks after itself


class ExpectedPosture(FaultTest):
    def changes_while_settling(self, posture):
        self.dog.settle = 0.3
        timer = threading.Timer(0.1, self.fake.put, (posture,))
        timer.start()
        self.addCleanup(timer.join)

    def test_refuses_if_the_dog_changed_posture_while_settling(self):
        self.changes_while_settling(LIE)
        self.check(self.dog.run(parse("dance")[0], None, STAND), REFUSED, "from stand to lie")
        self.assertEqual(self.fake.played(), [])

    def test_refuses_even_if_that_left_nothing_to_do(self):
        self.changes_while_settling(SIT)
        self.check(self.dog.run(parse("sit")[0], None, STAND), REFUSED, "from stand to sit")

    def test_moves_if_the_posture_is_as_expected(self):
        self.check(self.dog.run(parse("sit")[0], None, STAND), DONE, completed=(SIT_DOWN,))

    def test_without_it_the_plan_follows_the_dog(self):
        self.changes_while_settling(LIE)
        self.check(self.dog.run(parse("sit")[0]), DONE, completed=(TRANSITIONS[LIE, SIT],))


class Landing(FaultTest):
    def after_the_move(self, answers):
        """Give these upright readings once the first move has ended, then real ones."""
        real, answers = self.robot.upright, iter(answers)
        self.robot.upright = lambda: next(answers, real()) if self.fake.played() and not self.robot.playing() else real()

    def test_a_jolt_on_landing_is_not_a_fall(self):
        self.after_the_move([False, False])
        self.check(self.run_words("sit"), DONE, completed=(SIT_DOWN,))

    def test_a_dog_that_stays_down_has_fallen(self):
        self.after_the_move([False] * 50)
        self.check(self.run_words("sit then stand"), FAILED, "fell over")
        self.assertEqual(self.fake.played(), [SIT_DOWN])


class Unreliable(FaultTest):
    def test_a_bug_during_a_move_stops_the_dog(self):
        self.fake.action_seconds, real = 5, self.robot.playing

        def broken():
            if self.fake.played():
                raise KeyError("is_playing")
            return real()
        self.robot.playing = broken
        self.addCleanup(setattr, threading, "excepthook", threading.excepthook)
        threading.excepthook = lambda args: None
        self.check(self.run_words("sit"), FAILED, "is_playing")
        self.assertEqual(self.fake.calls[-1][0], "action/stop")
        self.assertIsNone(real())

    def test_idle_sway(self):
        # The real dog's body height went from 138 to 161.6 by itself, with autonomy on.
        self.fake.idle_pose = lambda pose: pose | {"body tran_z": 138}
        self.refuses("not in a pose I know")
        self.fake.idle_pose = lambda pose: pose | {"body tran_z": pose["body tran_z"] - 3.2}
        self.check(self.run_words("sit"), DONE, completed=(SIT_DOWN,))
        self.assertEqual(self.fake.unsafe, [])

    def test_moving_by_itself_while_status_says_idle(self):
        self.fake.idle_pose = lambda pose: {k: (v + POSES[LIE][k]) / 2 for k, v in pose.items()}
        self.assertIsNone(self.robot.playing())
        self.refuses("not in a pose I know")

    def test_pose_that_does_not_hold_after_a_move(self):
        self.fake.idle_pose = lambda pose: POSES[STAND]
        self.check(self.run_words("lie down then sit"), FAILED, "did not end in the lie pose")
        self.assertEqual(self.fake.played(), [LIE_DOWN])

    def test_a_dropped_status_check_is_survived(self):
        dropped = []

        def once(path):
            if path == "action/status" and self.fake.played() and not dropped:
                dropped.append(path)
                return "drop"
        self.fake.fault = once
        self.check(self.run_words("sit"), DONE, completed=(SIT_DOWN,))
        self.assertTrue(dropped)

    def test_connection_lost_mid_move(self):
        self.fake.fault = lambda path: "drop" if self.fake.played() else None
        self.check(self.run_words("lie down then stand"), FAILED, "action/status")
        self.assertEqual(self.fake.played(), [LIE_DOWN])
        self.said("STOP NOT CONFIRMED")

    def test_dropped_play_request(self):
        self.fake.fault = lambda path: "drop" if path == "action/play" else None
        self.check(self.run_words("look left"), FAILED, "action/play")
        self.assertEqual(self.fake.played(), [])


if __name__ == "__main__":
    unittest.main()
