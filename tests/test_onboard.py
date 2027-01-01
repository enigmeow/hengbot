"""The helper that runs on the dog, here as a separate program beside the pretend dog."""
import io
import itertools
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

from onboard.client import Client
from onboard.helper import Helper
from onboard.joints import Wish
from sirius.commands import TRANSITIONS, parse
from sirius.controller import DONE, FAILED, REFUSED, Controller, TurnLeft, TurnRight, WalkBack, WalkForward
from sirius.fake import FakeRobot
from sirius.joints import POSTURES
from sirius.robot import Robot
from sirius.watched import SEEN_AS, Watched
from sirius.poses import SIT, STAND, identify

from .test_controller import SIT_DOWN

STAND_UP = TRANSITIONS[SIT, STAND]


class Link:
    """A write side that can go quiet and then deliver everything late, like the dog's Wi-Fi."""

    def __init__(self, sink):
        self.sink, self.quiet, self.held, self.lock = sink, False, [], threading.Lock()

    def write(self, text):
        with self.lock:
            self.held.append(text)
            if not self.quiet:
                self.release()

    def release(self):
        for text in self.held:
            self.sink.write(text)
        self.held.clear()
        self.sink.flush()

    def flush(self):
        pass

    def close(self):
        self.sink.close()


class OnboardTest(unittest.TestCase):
    def setUp(self):
        self.fake, self.log = FakeRobot(action_seconds=0.3), []
        self.addCleanup(self.fake.close)
        to_read, to_write = os.pipe()
        from_read, from_write = os.pipe()
        self.link = Link(os.fdopen(to_write, "w"))
        source = os.fdopen(to_read)
        self.helper = Helper(Robot("127.0.0.1", self.fake.port), source, os.fdopen(from_write, "w"),
                             poll=0.02, settle=0.1, takeover=0.2, start_grace=0.5)
        self.thread = threading.Thread(target=self.helper.run, daemon=True)
        self.thread.start()
        self.mac = Client(os.fdopen(from_read), self.link, self.log.append)
        self.addCleanup(self.mac.close)
        for _ in range(100):
            if self.mac._state:
                break
            time.sleep(0.02)

    def sit(self, expected="stand"):
        return self.mac.run(parse("sit")[0], None, expected)

    def test_takes_over_and_moves(self):
        self.assertEqual(self.mac.prepare().status, DONE)
        result = self.sit()
        self.assertEqual((result.status, result.completed), (DONE, (SIT_DOWN,)))

    def test_nothing_moves_before_taking_over(self):
        self.assertEqual(self.sit().status, REFUSED)
        self.assertEqual(self.fake.calls, [])

    def test_walks_forwards_until_something_is_in_the_way(self):
        self.mac.prepare()
        self.assertEqual(self.mac.run(WalkForward(0.4)).status, DONE)
        self.assertEqual(self.fake.walking_to, "forward")
        self.fake.ahead = 520
        result = self.mac.run(WalkForward(1))
        self.assertEqual((result.status, self.fake.walking_since), (FAILED, None))
        self.assertIn("in front", result.reason)
        self.assertEqual(self.mac.run(WalkForward(0.4)).status, REFUSED)

    def test_turns_by_degrees(self):
        """tools/watched_session.py: short turns, measured at rest in between, until it faces the right way."""
        from tools.watched_session import face

        class Session:
            run = staticmethod(lambda turn: self.mac.run(turn, None, STAND))
        self.mac.prepare()
        for rate, lag, wanted in ((40, 0.3, 15), (25, 0.2, -20)):
            with self.subTest(wanted):
                self.fake.turn_rate, self.fake.lag, self.fake.heading = rate, lag, 178
                self.assertEqual(face(Session, self.mac, self.log.append, wanted).status, DONE, self.log)
                self.assertLess(abs((self.fake.heading - 178 - wanted + 180) % 360 - 180), 4)
        self.fake.turn_rate = -40
        result = face(Session, self.mac, self.log.append, 15)
        self.assertEqual(result.status, FAILED)
        self.assertIn("wrong way", result.reason)

    def test_works_with_the_camera_check(self):
        self.mac.prepare()
        look = lambda: (SEEN_AS.get(identify(self.fake.pose()), "unsure"), 0.03, None)
        watched = Watched(self.mac, look, self.log.append, patience=2, steady=0.1)
        self.assertEqual([watched.run(parse(w)[0][0]).status for w in ("sit", "stand")], [DONE, DONE], self.log)
        self.assertEqual(self.fake.played(), [SIT_DOWN, STAND_UP])

    def test_a_command_delivered_late_is_refused(self):
        self.mac.prepare()
        self.link.quiet = True
        results = []
        thread = threading.Thread(target=lambda: results.append(self.sit()))
        thread.start()
        time.sleep(1.6)
        with self.link.lock:
            self.link.quiet = False
            self.link.release()
        thread.join(5)
        self.assertEqual(results[0].status, REFUSED)
        self.assertIn("late", results[0].reason)
        self.assertEqual(self.fake.played(), [])

    def test_no_second_step_once_the_mac_goes_quiet(self):
        """Sit happy to lie takes two moves. The first may finish; the second must not start."""
        self.mac.prepare()
        self.fake.put("sit_happy")
        self.fake.action_seconds = 1.5
        thread = threading.Thread(target=lambda: self.mac.run(parse("lie down")[0], None, "sit_happy"), daemon=True)
        thread.start()
        time.sleep(0.6)
        self.link.quiet = True
        time.sleep(3)
        self.assertEqual(len(self.fake.played()), 1)

    def test_walks_back_a_little(self):
        self.mac.prepare()
        self.assertEqual(self.mac.run(WalkBack(0.4)).status, DONE)
        self.assertEqual(self.mac.run(WalkBack(9)).status, REFUSED)
        self.assertEqual((len(self.fake.walked), self.fake.walking_since), (1, None))

    def test_a_late_stop_still_stops(self):
        self.mac.prepare()
        self.fake.action_seconds = 5
        results = []
        thread = threading.Thread(target=lambda: results.append(self.sit()))
        thread.start()
        time.sleep(0.6)
        self.assertTrue(self.mac.stop())
        thread.join(5)
        self.assertEqual(results[0].status, "stopped")
        end = time.monotonic() + 1  # the answer can arrive just before the stop does
        while self.fake.playing_until > time.monotonic() and time.monotonic() < end:
            time.sleep(0.01)
        self.assertLess(self.fake.playing_until, time.monotonic())

    def test_a_lost_connection_ends_the_helper_after_the_move(self):
        self.mac.prepare()
        self.fake.action_seconds = 1
        threading.Thread(target=self.sit, daemon=True).start()
        time.sleep(0.5)
        self.link.close()
        self.thread.join(6)
        self.assertFalse(self.thread.is_alive())
        self.assertEqual(self.fake.played(), [SIT_DOWN])

    def test_bad_input_moves_nothing(self):
        lines = ["nonsense", "[]", "{}", '{"id": 1, "at": 0, "do": "run", "command": "walk", "expected": "stand"}',
                 '{"id": 2, "at": 0, "do": "run", "command": "sit"}', '{"beat": 1, "at": 0}', '{"id": 3, "at": 0, "do": "delete"}']
        out = io.StringIO()
        Helper(Robot("127.0.0.1", self.fake.port), lines, out).run()
        self.assertEqual(self.fake.calls, [])
        self.assertEqual(sum('"refused"' in line for line in out.getvalue().splitlines()), 3)

    def test_reports_tilt_distances_and_current(self):
        self.fake.distances = [[{"distance_mm": 400 - 100 * row, "valid": (row, column) != (3, 1)} for column in range(4)] for row in range(4)]
        time.sleep(0.5)
        state = self.mac.state()
        self.assertEqual([round(g, 3) for g in state["gravity"]], [0, 0, 10])
        self.assertEqual(state["distances"], [[400] * 4, [300] * 4, [200] * 4, [100, None, 100, 100]])
        self.assertEqual(state["current"], -1.2)

    def test_reports_which_way_it_faces(self):
        for degrees in (0, 30, -170):
            self.fake.heading = degrees
            time.sleep(0.5)
            self.assertAlmostEqual(self.mac.state()["heading"], degrees, 3)
        self.fake._imu = lambda: {"linear_acceleration": {"x": 0, "y": 0, "z": 10}}
        time.sleep(0.5)
        self.assertIsNone(self.mac.state()["heading"])  # only for the record, so a missing one stops nothing

    def test_reports_measured_joints_while_they_are_fresh(self):
        folder = tempfile.TemporaryDirectory(dir="/tmp")
        self.addCleanup(folder.cleanup)
        now = self.helper.joints = Path(folder.name) / "now.json"
        joints = POSTURES["sit"] + [2056, 1983]

        def seen():
            time.sleep(0.5)
            state = self.mac.state()
            self.assertNotIn("error", state)
            return state["joints"], state["joints_named"]
        self.assertEqual(seen(), (None, None))  # no reader installed, or not started yet
        wish = Wish(now.with_name("wish"))
        self.addCleanup(wish.socket.close)
        now.write_text(json.dumps({"joints": joints, "at": time.monotonic() + 0.3}))
        self.assertEqual(seen(), (joints, "sit"))
        self.assertTrue(wish.active())
        for text in (json.dumps({"joints": joints, "at": time.monotonic() - 3}), "", "[]", '{"joints": null, "at": 0}'):
            now.write_text(text)
            self.assertEqual(seen(), (None, None), text)

    def test_a_broken_distance_sensor_stops_nothing_and_is_not_asked_again(self):
        asked = []
        self.fake.fault = lambda path: path == "sensor/tof" and (asked.append(path) or "error")
        time.sleep(0.8)
        self.assertEqual((self.mac.state()["distances"], len(asked)), (None, 1))
        self.assertEqual((self.mac.prepare().status, self.sit().status), (DONE, DONE))

    def test_an_old_picture_is_reported_as_old_and_asked_again(self):
        self.fake.distance_age = 5000
        time.sleep(0.6)
        self.assertGreater(self.mac.state()["distances_age"], 4999)
        self.fake.distance_age = 1
        time.sleep(0.6)
        self.assertLess(self.mac.state()["distances_age"], 500)
        self.assertIsNotNone(self.mac.state()["distances"])

    def test_a_slow_distance_sensor_delays_nothing_and_is_not_asked_again(self):
        asked = []
        self.fake.fault = lambda path: path == "sensor/tof" and (asked.append(path) or time.sleep(1.5))
        end, oldest = time.monotonic() + 2.5, 0
        while time.monotonic() < end:
            oldest = max(oldest, time.monotonic() - self.mac._state_at)
            time.sleep(0.02)
        self.assertLess(oldest, 0.6)  # Client.state() calls anything older no answer
        self.assertEqual((self.mac.state()["distances"], len(asked)), (None, 1))

    def test_one_bad_tilt_reading_does_not_hide_the_pose(self):
        good, bad = self.fake._imu, {"linear_acceleration": {"x": math.nan, "y": 0, "z": 8}}
        readings = itertools.count()
        self.fake._imu = lambda: good() if next(readings) % 3 else bad
        for _ in range(40):
            self.mac.state()
            time.sleep(0.03)

    def test_runs_as_a_program(self):
        done = subprocess.run([sys.executable, "-m", "onboard.helper", "--port", str(self.fake.port)], input=json.dumps({"beat": 1, "at": 0}) + "\n",
                              capture_output=True, text=True, timeout=20)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        self.assertIn("helper ready", done.stdout)


class GoingOn(unittest.TestCase):
    """A session that starts with the dog sitting or lying, as the one before left it."""
    TAKEOVER = ("action/stop", "user/robot-mode", "behavior/pause", "behavior/random-action", "gait/stop")

    def setUp(self):
        self.fake = FakeRobot(action_seconds=0.2)
        self.addCleanup(self.fake.close)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.left, self.program = folder.name + "/left.json", "7 100"

    def session(self, *commands, prepare=True, resume=True):
        """One connection. Returns the status of taking over and of each command."""
        to_read, to_write = os.pipe()
        from_read, from_write = os.pipe()
        files = os.fdopen(to_read), os.fdopen(from_write, "w"), os.fdopen(from_read)
        helper = Helper(Robot("127.0.0.1", self.fake.port), files[0], files[1], self.left,
                        lambda: self.program, poll=0.02, settle=0.1, takeover=0.2, start_grace=0.5, weigh=0.2)
        thread = threading.Thread(target=helper.run, daemon=True)
        thread.start()
        self.log, end = [], time.monotonic() + 10
        mac = Client(files[2], os.fdopen(to_write, "w"), self.log.append)
        while not mac.trips:
            self.assertLess(time.monotonic(), end, "no answer")
            time.sleep(0.02)
        said = [mac.prepare(resume=resume).status] if prepare else []
        for words in commands:
            said.append(mac.run(parse(words)[0], None, identify(self.fake.pose())).status)
        mac.close()
        thread.join(10)
        self.assertFalse(thread.is_alive())
        for file in files:
            file.close()
        return said

    def refused(self):
        sent = len(self.fake.calls)
        self.assertEqual(self.session("stand"), [REFUSED, REFUSED])
        self.assertEqual(len(self.fake.calls), sent)

    def test_stands_up_without_taking_over_again(self):
        for low in ("sit", "lie down"):
            with self.subTest(low):
                self.assertEqual(self.session(low), [DONE, DONE])
                self.session(prepare=False)  # only looking changes nothing
                sent = len(self.fake.calls)
                self.assertEqual(self.session("stand"), [DONE, DONE])
                new = [path for path, _ in self.fake.calls[sent:]]
                self.assertEqual(new[0], "action/play")
                self.assertFalse(set(new) & set(self.TAKEOVER))
        self.assertEqual((identify(self.fake.pose()), self.fake.unsafe, self.fake.ignored), (STAND, [], []))

    def test_refuses_if_the_dog_was_never_ours(self):
        self.fake.put(SIT)
        self.refused()

    def test_refuses_if_the_dog_has_changed(self):
        self.session("sit")
        self.fake.put(self.fake.pose() | {"body tran_z": self.fake.pose()["body tran_z"] + 3})
        self.refused()
        self.fake.put(SIT)
        self.refused()  # and it stays refused, even if it looks right again

    def test_refuses_if_the_behaviour_program_was_restarted_or_is_gone(self):
        for program in ("8 200", None):
            self.fake.put(STAND)
            self.program = "7 100"
            self.session("sit")
            self.program = program
            self.refused()

    def test_refuses_a_dog_that_sways(self):
        self.session("sit")
        self.fake.sway, self.fake.sways_when_paused = 3, True
        self.refused()

    def test_refuses_if_it_leans_differently_though_it_reports_the_same_pose(self):
        for degrees in (8, -8):
            with self.subTest(degrees):
                self.fake.put(STAND)
                self.fake.lean = lambda: 0.0
                self.session("sit")
                self.fake.lean = lambda: math.radians(degrees)
                self.refused()

    def test_the_limit_is_5_degrees(self):
        self.session("sit")
        self.fake.lean = lambda: math.radians(4)
        self.assertEqual(self.session("stand", "sit"), [DONE, DONE, DONE])  # noted again, now at 4
        self.fake.lean = lambda: math.radians(10)
        self.refused()

    def test_sessions_without_a_move_do_not_shift_what_it_is_compared_with(self):
        self.session("sit")
        for degrees in (3, 4):
            self.fake.lean = lambda: math.radians(degrees)
            self.assertEqual(self.session(), [DONE])
        self.fake.lean = lambda: math.radians(7)
        self.refused()

    def test_refuses_a_move_that_comes_back_while_the_tilt_is_measured(self):
        def controller():
            return Controller(Robot("127.0.0.1", self.fake.port), lambda text: None, poll=0.02, settle=0.1, takeover=0.2, start_grace=0.5, weigh=0.4)
        first, second, readings = controller(), controller(), itertools.count(1)
        first.prepare()
        self.assertEqual(first.run(parse("sit")[0]).status, DONE)
        left, measure = first.rest(), second.robot.gravity

        def gravity():  # the first reading is the check for a fallen dog, before the tilt is measured
            n = next(readings)
            self.fake.idle_pose = lambda pose: pose | {"body tran_z": pose["body tran_z"] + 4 * (n in (3, 4))}
            return measure()
        second.robot.gravity = gravity
        self.assertFalse(second.resume(left))

    def test_the_mac_refuses_if_the_helper_is_too_old_to_compare_the_tilt(self):
        from_read, from_write = os.pipe()
        source, helper, sent = os.fdopen(from_read), os.fdopen(from_write, "w"), io.StringIO()
        self.addCleanup(source.close)
        self.addCleanup(helper.close)
        mac = Client(source, sent, lambda text: None)
        self.fake.put(SIT)
        helper.write(json.dumps({"state": {"beat": 1, "finished": 0, "pose": self.fake.pose()}}) + "\n")
        helper.flush()
        time.sleep(0.1)
        mac._ask = lambda timeout, **message: self.fail("it asked the old helper, which would go on by the pose alone")
        self.assertEqual(mac.prepare(resume=True).status, REFUSED)
        mac.close()

    def test_a_tilt_that_is_not_a_number_moves_nothing(self):
        self.session("sit")
        sent = len(self.fake.calls)
        self.fake._imu = lambda: {"linear_acceleration": {"x": math.nan, "y": 0, "z": 8}}
        self.assertNotIn(DONE, self.session("stand"))
        self.assertEqual(len(self.fake.calls), sent)

    def test_a_few_jolts_in_the_tilt_do_not_matter(self):
        self.session("sit")
        readings = itertools.count()
        self.fake.lean = lambda: math.radians(0 if next(readings) % 4 else 20)
        self.assertEqual(self.session("stand"), [DONE, DONE])

    def test_refuses_if_a_mode_was_changed(self):
        for name, value in (("mode", "ground"), ("motor_mode", 2)):
            with self.subTest(name):
                self.fake.put(STAND)
                self.fake.motor_mode = 1
                self.session("sit")
                setattr(self.fake, name, value)
                self.refused()

    def test_goes_on_only_for_a_program_that_asks_for_it(self):
        self.session("sit")
        sent = len(self.fake.calls)
        self.assertEqual(self.session("stand", resume=False), [REFUSED, REFUSED])
        self.assertEqual(len(self.fake.calls), sent)
        self.assertEqual(self.session("stand"), [DONE, DONE])  # nothing was tried, so the note is still good

    def test_refuses_a_note_without_the_tilt(self):
        self.session("sit")
        with open(self.left) as file:
            note = json.load(file)
        del note["gravity"]
        with open(self.left, "w") as file:
            json.dump(note, file)
        self.refused()

    def test_too_tired_now_can_try_again_later(self):
        self.session("sit")
        self.fake.charge = 0.1
        self.refused()
        self.fake.charge = 0.9
        self.assertEqual(self.session("stand"), [DONE, DONE])

    def test_a_standing_dog_is_taken_over_as_always(self):
        self.session("sit", "stand")
        sent = len(self.fake.calls)
        self.assertEqual(self.session("sit"), [DONE, DONE])
        self.assertIn("behavior/pause", [path for path, _ in self.fake.calls[sent:]])


class ServiceTest(unittest.TestCase):
    """The boot service: a program that outlives its connections."""

    def setUp(self):
        self.fake = FakeRobot(action_seconds=0.2)
        self.addCleanup(self.fake.close)
        folder = tempfile.TemporaryDirectory(dir="/tmp")  # socket paths must be short
        self.addCleanup(folder.cleanup)
        self.path = folder.name + "/s"
        self.program = subprocess.Popen([sys.executable, "-m", "onboard.helper", "--serve", self.path, "--port", str(self.fake.port)],
                                        stdout=subprocess.PIPE, text=True)
        self.addCleanup(self.program.stdout.close)
        self.addCleanup(self.program.wait)
        self.addCleanup(self.program.kill)
        self.program.stdout.readline()

    def connect(self):
        bridge = subprocess.Popen([sys.executable, "-m", "onboard.bridge", self.path], text=True,
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        self.addCleanup(bridge.stdout.close)
        self.addCleanup(bridge.wait)
        self.addCleanup(bridge.kill)
        mac = Client(bridge.stdout, bridge.stdin, lambda text: None)
        self.addCleanup(mac.close)
        end = time.monotonic() + 10
        while not mac.trips and time.monotonic() < end:
            time.sleep(0.02)
        return mac

    def test_a_helper_that_dies_while_walking_leaves_no_walking_dog(self):
        """One walk command can go on until gait/stop. systemd runs ExecStopPost also after a crash."""
        unit = (Path(__file__).parent.parent / "onboard/sirius-helper.service").read_text()
        after = re.search(r"^ExecStopPost=/bin/sh -c '(.*)'$", unit, re.M).group(1)
        after = after.replace("/run/sirius-helper", str(Path(self.path).parent)).replace(":8088/", f":{self.fake.port}/")
        mac = self.connect()
        self.assertEqual(mac.prepare().status, DONE)
        sent = len(self.fake.calls)
        subprocess.run(["/bin/sh", "-c", after], check=True)
        self.assertEqual(len(self.fake.calls), sent)  # not walking: nothing to stop
        threading.Thread(target=lambda: mac.run(WalkBack(1.4)), daemon=True).start()
        end = time.monotonic() + 8
        while not self.fake.walking_since and time.monotonic() < end:
            time.sleep(0.01)
        self.program.kill()
        self.program.wait()
        self.assertTrue(self.fake.walking_since)
        subprocess.run(["/bin/sh", "-c", after], check=True)
        self.assertIsNone(self.fake.walking_since)

    def test_only_its_owner_can_open_the_socket(self):
        self.assertEqual(os.stat(self.path).st_mode & 0o777, 0o600)

    def test_idle_asks_and_moves_nothing(self):
        asked = []
        self.fake.fault = lambda path: asked.append(path)
        time.sleep(1)
        self.assertEqual((asked, self.fake.calls), ([], []))

    def test_each_connection_has_to_take_over_again(self):
        first = self.connect()
        self.assertEqual(first.prepare().status, DONE)
        first.close()
        second = self.connect()
        self.assertEqual(second.run(parse("sit")[0], None, "stand").status, REFUSED)
        self.assertEqual(self.fake.played(), [])
        self.assertIsNone(self.program.poll())

    def test_a_long_life_leaves_no_files_open(self):
        def files():
            listed = subprocess.run(["lsof", "-a", "-p", str(self.program.pid), "-U"], capture_output=True, text=True)
            return len(listed.stdout.splitlines())
        self.connect().close()
        time.sleep(1)
        before = files()
        for _ in range(3):
            self.connect().close()
        time.sleep(1)
        self.assertGreater(before, 0)
        self.assertEqual(files(), before)
