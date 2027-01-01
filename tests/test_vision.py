import subprocess
import tempfile
import time
import unittest
from pathlib import Path

try:
    import cv2
    import numpy as np
except ImportError:
    raise unittest.SkipTest("needs OpenCV: see docs/vision-plan.md")

from sirius.poses import LIE, SIT, STAND
from vision.camera import Camera, CameraError, parse_cameras
from vision.markers import BODY, FLOOR, find, measure
from vision.outline import CHANGED, Finder, Motion
from vision.pose import LYING, SITTING, STANDING, UNSURE, Pose, name
from vision.rings import find_rings
from vision.scene import SIZE, draw
from vision.states import FALLEN, MOVING, NOT_VISIBLE, OTHER, Watcher

LISTING = """[AVFoundation indev @ 0x1] AVFoundation video devices:
[AVFoundation indev @ 0x1] [0] HD Pro Webcam C920  [uid:X]
[AVFoundation indev @ 0x1] [1] Capture screen 0
[AVFoundation indev @ 0x1] AVFoundation audio devices:
[AVFoundation indev @ 0x1] [0] HD Pro Webcam C920
"""


def look(**scene):
    return measure(find(draw(**scene)), 50)


class Measuring(unittest.TestCase):
    def check(self, height, tilt, **more):
        sight = look(height=height, tilt=tilt, **more)
        self.assertIsNotNone(sight, (height, tilt, more))
        self.assertAlmostEqual(sight.height, height, delta=4)
        self.assertAlmostEqual((sight.tilt - tilt + 180) % 360 - 180, 0, delta=2)

    def test_height_and_tilt(self):
        for height, tilt in ((160, 0), (80, 35), (40, 0), (100, -30), (100, 90), (100, 175)):
            self.check(height, tilt)

    def test_crooked_camera_makes_no_difference(self):
        for roll in (-8, 8):
            self.check(120, 20, camera_roll=roll)

    def test_noise_blur_and_distance(self):
        self.check(160, 10, noise=15, blur=1.5)
        self.check(160, 10, px_per_mm=0.8)

    def test_both_markers_are_needed(self):
        for hidden in (FLOOR, BODY):
            self.assertIsNone(look(height=100, hide=(hidden,)))


class Naming(unittest.TestCase):
    def setUp(self):
        self.now, self.dog = 100.0, Watcher(160)

    def feed(self, seconds, start, end=None, hide=()):
        """Draw frames at 15 a second, moving from start to end (height, tilt). Returns the states seen."""
        end, states, count = end or start, [], max(1, round(seconds * 15))
        for i in range(count):
            part = i / count
            height, tilt = (a + (b - a) * part for a, b in zip(start, end))
            self.now += 1 / 15
            states.append(self.dog.update(self.now, look(height=height, tilt=tilt, hide=hide)))
        return states

    def test_the_three_resting_poses(self):
        for pose, name in (((160, 0), STAND), ((78, 35), SIT), ((39, 0), LIE), ((100, 0), OTHER)):
            self.dog = Watcher(160)
            self.assertEqual(self.feed(1, pose)[-1], name)

    def test_lying_down_is_seen_as_movement_then_lying(self):
        self.feed(1, (160, 0))
        self.assertIn(MOVING, self.feed(0.9, (160, 0), (39, 0)))
        self.assertEqual(self.feed(1, (39, 0))[-1], LIE)

    def test_tipping_over_is_a_fall(self):
        self.feed(1, (160, 0))
        self.assertEqual(self.feed(0.6, (60, 85))[-1], FALLEN)

    def test_hidden_dog_is_never_reported_as_still_standing(self):
        self.feed(1, (160, 0))
        self.assertEqual(self.feed(0.6, (160, 0), hide=(BODY,))[-1], NOT_VISIBLE)

    def test_one_missed_frame_changes_nothing(self):
        self.feed(1, (160, 0))
        self.feed(0.06, (160, 0), hide=(BODY,))
        self.assertEqual(self.feed(0.2, (160, 0)), [STAND] * 3)


class Reading(unittest.TestCase):
    def test_camera_names(self):
        self.assertEqual(parse_cameras(LISTING), [(0, "HD Pro Webcam C920"), (1, "Capture screen 0")])

    def test_reads_a_video_and_notices_the_end(self):
        with tempfile.TemporaryDirectory() as folder:
            cv2.imwrite(str(Path(folder, "a.png")), draw(height=120, tilt=20))
            camera = Camera(["-re", "-loop", "1", "-framerate", "20", "-t", "0.5", "-i", str(Path(folder, "a.png"))], SIZE)
            seen = 0
            sights = []
            while got := camera.next(seen):
                seen, frame = got
                sights.append(measure(find(frame), 50))
            camera.close()
        self.assertGreater(len(sights), 3)
        self.assertAlmostEqual(sights[-1].height, 120, delta=4)

    def test_broken_camera_is_an_error(self):
        camera = Camera(["-i", "/nonexistent"], SIZE)
        with self.assertRaises(CameraError):
            camera.next()
        camera.close()


def room(dog=True, x=0, y=0, turn=0, legs=False, rings=((-100, 10), (110, 10)), light=1.0, grain=4, bump=0, lamp=False):
    """A pretend side view: white cloth, dark mat, a red thing on the wall, and a dark dog with red rings."""
    pattern = np.random.default_rng(7)
    frame = np.full((720, 1280, 3), 170, np.uint8)
    for _ in range(60):  # folds and clutter
        a, b = pattern.integers(0, (1280, 430), (2, 2))
        cv2.line(frame, tuple(map(int, a)), tuple(map(int, b)), (int(pattern.integers(90, 160)),) * 3, 4)
    cv2.circle(frame, (150, 200), 18, (60, 60, 190), 5)  # not the dog's
    frame[430:] = 52
    for _ in range(40):
        a = pattern.integers((0, 440), (1280, 720))
        cv2.circle(frame, tuple(map(int, a)), 5, (75, 75, 75), -1)
    if dog:
        spin = cv2.getRotationMatrix2D((600 + x, 470 + y), turn, 1)
        at = lambda px, py: tuple(int(v) for v in spin @ (600 + x + px, 470 + y + py, 1))
        body = np.array([at(*p) for p in ((-190, -140), (-130, -150), (-110, -50), (160, -40), (170, 50), (-120, 60), (-200, 0))])
        cv2.fillPoly(frame, [body], (12, 12, 12))
        for foot in (((-100, 40), (-110, 190)), ((130, 40), (140, 190))) if legs else ():
            cv2.line(frame, at(*foot[0]), at(*foot[1]), (12, 12, 12), 26)
        for ring in rings:
            cv2.circle(frame, at(*ring), 17, (105, 105, 170), 5)
    if bump:
        frame = cv2.warpAffine(frame, np.float32([[1, 0, bump], [0, 1, 0]]), SIZE, borderMode=cv2.BORDER_REPLICATE)
    frame = frame * light + np.random.default_rng().normal(0, grain, frame.shape)
    if lamp:
        frame[:, :900] += 90
    return np.clip(frame, 0, 255).astype(np.uint8)


class Outline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.finder = Finder(room(dog=False, grain=0))

    def test_empty_mat_has_no_dog(self):
        for light in (0.7, 1, 1.3):
            self.assertIsNone(self.finder.find(room(dog=False, light=light)))
            self.assertIsNone(self.finder.problem)

    def test_finds_the_dog_where_it_is(self):
        for light, x in ((0.7, 0), (1, 200), (1.3, -100)):
            dog = self.finder.find(room(x=x, light=light))
            self.assertAlmostEqual(dog.left, 400 + x, delta=12)
            self.assertAlmostEqual(dog.top, 320, delta=12)
            self.assertAlmostEqual(dog.width, 370, delta=20)

    def test_a_changed_picture_is_a_problem_not_an_empty_mat(self):
        self.assertIsNone(self.finder.find(room(dog=False, lamp=True)))
        self.assertEqual(self.finder.problem, CHANGED)

    def test_notices_a_bumped_camera_but_not_a_moving_dog(self):
        for bump in (15, 40):
            self.assertTrue(self.finder.camera_moved(room(bump=bump)), bump)
        for x in (-150, 0, 250):
            self.assertFalse(self.finder.camera_moved(room(x=x, light=0.8)), x)

    def test_corrects_a_small_bump(self):
        finder = Finder(room(dog=False, grain=0))
        for bump in (4, -3, 0):
            self.assertFalse(finder.camera_moved(room(bump=bump)))
            self.assertAlmostEqual(finder.shift[0], bump, delta=0.6)
            self.assertIsNone(finder.find(room(dog=False, bump=bump)))
            self.assertAlmostEqual(finder.find(room(bump=bump)).left, 400 + bump, delta=12)

    def test_rings_give_the_tilt_and_ignore_other_red_things(self):
        for turn in (0, 30, -30):
            frame = room(turn=-turn)  # OpenCV turns the other way
            rings = find_rings(frame, self.finder.find(frame))
            self.assertAlmostEqual(rings.tilt, turn, delta=2)
            self.assertAlmostEqual(rings.spacing, 210, delta=5)

    def test_a_lit_eye_is_not_a_leg_ring(self):
        frame = room(rings=((-160, -80), (-100, 10), (110, 10)))
        self.assertAlmostEqual(find_rings(frame, self.finder.find(frame)).tilt, 0, delta=2)

    def test_never_guesses_from_one_or_too_many_rings(self):
        for rings in ((), ((-100, 10),), ((-160, -80), (-100, 10)), ((-160, -80), (-100, 10), (0, 10), (110, 10))):
            frame = room(rings=rings)
            self.assertIsNone(find_rings(frame, self.finder.find(frame)))

    def test_names_the_poses(self):
        for words, given in ((LYING, {}), (STANDING, {"y": -150, "legs": True}), (SITTING, {"y": -60, "turn": -58, "legs": True}),
                            (UNSURE, {"y": -60, "turn": 58, "legs": True})):
            self.assertEqual(name(self.finder.find(room(**given))), words)

    def test_an_arm_from_above_makes_the_pose_unsure(self):
        frame = room()
        cv2.line(frame, (600, 0), (600, 450), (60, 90, 60), 90)
        self.assertEqual(name(self.finder.find(frame)), UNSURE)
        self.assertEqual(name(None), UNSURE)

    def test_a_pose_must_last_a_moment(self):
        pose, dog = Pose(), self.finder.find(room())
        self.assertEqual([pose.update(at, dog) for at in (0, 0.2, 0.35)], [UNSURE, UNSURE, LYING])
        self.assertEqual([pose.update(0.4, None), pose.update(0.5, dog)], [UNSURE, UNSURE])

    def test_motion(self):
        def run(step):
            motion = Motion()
            return [motion.update(i / 15, self.finder.find(room(y=-step * i))) for i in range(8)]
        self.assertEqual((run(0)[0], run(0)[-1], run(6)[-1]), (None, False, True))
        self.assertIsNone(Motion().update(1, None))

    def test_uneven_light_is_not_motion(self):
        motion, answers = Motion(), []
        for i in range(8):
            frame = room().astype(np.float32)
            frame[560:, :700] *= 0.6 if i % 2 else 0.55  # a shadow on the mat, next to the dog
            answers.append(motion.update(i / 15, self.finder.find(np.clip(frame, 0, 255).astype(np.uint8))))
        self.assertNotIn(True, answers)


class LiveEyes(unittest.TestCase):
    def test_sees_the_pose_and_says_when_the_camera_stops(self):
        import tempfile
        from vision.eyes import Eyes

        class Pretend:
            size, left = SIZE, 25

            def next(self, after=0, timeout=10):
                time.sleep(0.03)
                self.left -= 1
                return (time.monotonic(), room()) if self.left > 0 else None

            def close(self):
                pass
        with tempfile.TemporaryDirectory() as folder:
            eyes = Eyes(room(dog=False, grain=0), folder + "/x", Pretend(), warm_up=0)
            seen = set()
            for _ in range(400):
                seen.add(eyes.look()[0])
                if eyes.look()[2] == "the camera stopped":
                    break
                time.sleep(0.01)
            eyes.close()
        self.assertEqual((seen, eyes.look()[2]), ({UNSURE, LYING}, "the camera stopped"))


class NearMisses(unittest.TestCase):
    """Measurements from the real dog that were close to the wrong name: (tall, shape, slope)."""

    def test_names(self):
        from unittest import mock
        import vision.pose as pose

        for tall, shape, angle, wanted in ((0.469, 0.71, 8.1, STANDING), (0.467, 0.64, 8.1, UNSURE), (0.458, 0.647, 6.6, UNSURE),
                                           (0.447, 0.545, 30, LYING), (0.317, 0.713, 18, LYING), (0.406, 0.541, 26, LYING),
                                           (0.472, 0.909, 46.0, SITTING), (0.436, 0.835, 53.5, SITTING), (0.544, 0.698, 16.6, UNSURE), (0.547, 0.701, 33, UNSURE),
                                           (0.583, 0.968, 11.7, STANDING)):  # the second of these was a lying dog, too close
            dog = mock.Mock(top=100, height=tall * 720, width=tall * 720 / shape, mask=np.zeros((360, 640), np.uint8))
            with self.subTest(tall=tall, shape=shape), mock.patch.object(pose, "slope", return_value=angle):
                self.assertEqual(name(dog), wanted)


class StepForward(unittest.TestCase):
    """tools/watched_session.py: "forward" is to the left in the picture."""

    def step(self, *across):
        from sirius.controller import DONE, Result
        from tools.watched_session import forward
        places, self.walks = list(across), []

        class Eyes:
            def across(self):
                return places.pop(0) if len(places) > 1 else places[0]

        class Session:
            def run(_, walk):
                self.walks.append(walk)
                return Result(DONE)
        return forward(Session(), Eyes(), lambda text: None).status

    def test_one_short_step(self):
        self.assertEqual(self.step(0.6, 0.5), "done")
        self.assertEqual([(w.direction, w.seconds) for w in self.walks], [("forward", 0.5)])

    def test_its_length_can_be_given(self):
        from tools.watched_session import step_length
        self.assertEqual([step_length(w) for w in ("forward", "forward 0.8", "forward 1")], [0.5, 0.8, 1])
        for words in ("forward 1.1", "forward 0", "forward nan", "forward far", "forward 1 1", "sit", "center"):
            self.assertIsNone(step_length(words), words)

    def test_turns_are_given_in_degrees(self):
        from tools.watched_session import turn_degrees
        self.assertEqual([turn_degrees(w) for w in ("turn left 10", "turn right 7.5")], [10, -7.5])
        for words in ("turn left", "turn left 31", "turn left 0", "turn left nan", "turn right -5", "turn back 5", "forward 1"):
            self.assertIsNone(turn_degrees(words), words)

    def test_refuses_near_the_edge_or_unseen(self):
        for place in (0.3, None):
            self.assertEqual(self.step(place), "refused")
            self.assertEqual(self.walks, [])

    def test_going_the_wrong_way_is_a_failure(self):
        self.assertEqual(self.step(0.5, 0.58), "failed")
