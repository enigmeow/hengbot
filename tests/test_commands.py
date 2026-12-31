import json
import unittest

from sirius.commands import COMMANDS, LIE, RESET, SIT, SLEEP, STAND, STOP, TRANSITIONS, parse, plan, route
from sirius.fake import ACTIONS

ON_ROBOT = {a["file"] for a in json.loads(ACTIONS.read_text())["data"]["actions"]}


def names(text):
    found, _ = parse(text)
    return found if found == STOP else [c.name for c in found]


class Actions(unittest.TestCase):
    def test_every_file_exists_on_the_robot(self):
        files = {RESET, *TRANSITIONS.values(), *(c.action for c in COMMANDS if c.action)}
        self.assertEqual(files - ON_ROBOT, set())

    def test_actions_start_from_their_posture(self):
        for c in COMMANDS:
            if c.action:
                self.assertTrue(c.action.startswith(c.posture + "_"), c.name)

    def test_every_posture_reaches_every_other(self):
        postures = {p for pair in TRANSITIONS for p in pair}
        for a in postures:
            for b in postures:
                route(a, b)


class Parsing(unittest.TestCase):
    def test_simple(self):
        self.assertEqual(names("Sit down, please."), ["sit"])
        self.assertEqual(names("Look to the left!"), ["look left"])
        self.assertEqual(names("Shake."), ["shake right"])
        self.assertEqual(names("Wave hello"), ["wave"])
        self.assertEqual(names("Shake your left paw"), ["shake left"])

    def test_every_phrase_means_its_command(self):
        for c in COMMANDS:
            for phrase in c.phrases:
                self.assertEqual(names(phrase), [c.name], phrase)

    def test_sequence_keeps_spoken_order(self):
        self.assertEqual(names("Do a little dance, then lie down."), ["dance", "lie down"])

    def test_stop_wins(self):
        self.assertEqual(names("dance no stop"), STOP)
        self.assertEqual(names("don't stop"), STOP)  # when in doubt, stop

    def test_not_commands(self):
        for text in ("", "Thank you.", "situation", "Don't sit", "Don’t dance", "[BLANK_AUDIO]", "(dance music)", "sit " * 5, "word " * 30,
                     "Walk forward", "turn left"):
            self.assertEqual(names(text), [], text)


class Planning(unittest.TestCase):
    def files(self, text, posture):
        return [f for f, _ in plan(parse(text)[0], posture)]

    def test_unknown_posture_is_refused(self):
        with self.assertRaises(ValueError):
            self.files("sit", None)

    def test_already_there(self):
        self.assertEqual(self.files("sit", SIT), [])

    def test_goes_through_standing(self):
        self.assertEqual(self.files("dance", SLEEP)[0], TRANSITIONS[SLEEP, STAND])
        self.assertEqual(plan(parse("sit then lie down")[0], STAND)[-1][1], LIE)
