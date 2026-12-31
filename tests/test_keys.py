import time
import unittest
from unittest import mock

from sirius import keys


class Typed:
    """Feeds key presses at set times."""

    def __init__(self, *events):
        self.start, self.events = time.monotonic(), sorted(events)

    def get(self, timeout=None):
        now = time.monotonic()
        due = self.start + self.events[0][0] if self.events else float("inf")
        if due > now + (timeout or 0):
            time.sleep(timeout or 0)
            return None
        time.sleep(max(0, due - now))
        return self.events.pop(0)[1]


def repeats(start, end):
    return [(start + i * 0.03, " ") for i in range(int((end - start) / 0.03))]


class HoldToTalk(unittest.TestCase):
    def test_held_key_seen_only_through_repeats_is_one_recording(self):
        typed = Typed(*repeats(0.4, 1.2))
        with mock.patch.object(keys, "space_held", lambda: False):
            self.assertIsNone(keys.wait_for_end(typed))
        self.assertEqual(typed.events, [])  # nothing left to start another one
        self.assertGreater(time.monotonic() - typed.start, 1.2)

    def test_late_repeats_after_release_are_swallowed(self):
        typed = Typed(*repeats(0.1, 0.7))
        with mock.patch.object(keys, "space_held", lambda: time.monotonic() - typed.start < 0.5):
            self.assertIsNone(keys.wait_for_end(typed))
        self.assertEqual(typed.events, [])

    def test_tap_to_start_and_tap_to_end(self):
        typed = Typed((1.0, " "))
        with mock.patch.object(keys, "space_held", lambda: False):
            self.assertIsNone(keys.wait_for_end(typed))
        self.assertLess(time.monotonic() - typed.start, 1.5)

    def test_stop_key_works_while_recording(self):
        for held in (True, False):
            for events in ([(0.2, "s")], repeats(0.1, 0.5) + [(0.5, "s")]):
                with mock.patch.object(keys, "space_held", lambda: held):
                    self.assertEqual(keys.wait_for_end(Typed(*events)), "s")
