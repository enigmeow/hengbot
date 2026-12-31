"""Moves need the camera to agree. The camera here is pretend, and follows the pretend dog."""
from sirius.commands import parse
from sirius.controller import DONE, FAILED, REFUSED
from sirius.poses import LIE, identify
from sirius.robot import Unreachable
from sirius.watched import SEEN_AS, Watched

from .test_controller import GET_UP, LIE_DOWN, ControllerTest


class WatchedTest(ControllerTest):
    def setUp(self):
        super().setUp()
        self.view = lambda: (SEEN_AS.get(identify(self.fake.pose()), "unsure"), 0.03, None)
        self.watched = Watched(self.dog, lambda: self.view(), self.log.append, patience=0.6, steady=0.1)

    def do(self, words):
        return self.watched.run(parse(words)[0][0])

    def test_moves_while_they_agree(self):
        self.assertEqual([self.do("lie down").status, self.do("stand").status], [DONE, DONE])
        self.assertEqual(self.fake.played(), [LIE_DOWN, GET_UP])

    def test_refuses_when_the_camera_sees_another_pose(self):
        """The likely cause of the fall: the program thought the dog was lying, but it was standing."""
        self.fake.put(LIE)
        self.view = lambda: ("standing", 0.03, None)
        result = self.do("stand")
        self.assertEqual(result.status, REFUSED)
        self.assertIn("camera says standing", result.reason)
        self.assertEqual(self.fake.played(), [])

    def test_refuses_an_unsure_old_or_broken_view(self):
        for view in (("unsure", 0.03, None), ("standing", 2.0, None), ("standing", 0.03, "the camera has moved")):
            self.view, self.watched.over = (lambda v=view: v), None
            self.assertEqual(self.do("lie down").status, REFUSED, view)
        self.assertEqual(self.fake.played(), [])

    def test_a_disagreement_afterwards_ends_the_session(self):
        self.view = lambda: ("standing", 0.03, None)
        self.assertEqual(self.do("lie down").status, FAILED)
        self.assertEqual(self.do("stand").status, REFUSED)
        self.assertEqual(self.fake.played(), [LIE_DOWN])

    def test_nothing_runs_after_a_refusal(self):
        self.fake.charge = 0.1
        self.assertEqual(self.do("lie down").status, REFUSED)
        self.fake.charge = 0.9
        self.assertEqual(self.do("lie down").status, REFUSED)
        self.assertEqual(self.fake.played(), [])

    def test_refuses_on_an_unreliable_connection(self):
        def ping():
            raise Unreachable("timed out")
        self.robot.ping = ping
        self.assertEqual(self.do("lie down").status, REFUSED)
        self.assertEqual(self.fake.played(), [])

    def quiet(self, times):
        """The dog misses this many answers in a row while the program waits for it to hold still."""
        real, left = self.robot.playing, [times]

        def playing():
            if left[0]:
                left[0] -= 1
                raise Unreachable("timed out")
            return real()
        self.robot.playing = playing

    def test_one_missed_answer_only_costs_time(self):
        self.quiet(1)
        self.assertEqual(self.do("lie down").status, DONE)

    def test_a_longer_silence_moves_nothing(self):
        self.quiet(99)
        self.assertNotEqual(self.do("lie down").status, DONE)
        self.assertEqual(self.fake.played(), [])
