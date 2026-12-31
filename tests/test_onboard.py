"""The helper that runs on the dog, here as a separate program beside the pretend dog."""
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest

from onboard.client import Client
from onboard.helper import Helper
from sirius.commands import TRANSITIONS, parse
from sirius.controller import DONE, REFUSED, WalkBack
from sirius.fake import FakeRobot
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

    def test_runs_as_a_program(self):
        done = subprocess.run([sys.executable, "-m", "onboard.helper", "--port", str(self.fake.port)], input=json.dumps({"beat": 1, "at": 0}) + "\n",
                              capture_output=True, text=True, timeout=20)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        self.assertIn("helper ready", done.stdout)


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
