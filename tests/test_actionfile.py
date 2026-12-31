import base64
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from sirius import actionfile
from sirius.poses import LEGS, identify
from sirius.robot import Unreachable


def motion(height):
    foot = {"x": 80.0, "y": 70.0, "z": 0.0}
    return {"cmd": "Play_Keyframe", "time": 10, "Body": {"tran_z": height, "pitch": 0.0},
            "FootPoint": {leg: foot for leg in LEGS}, "Head": {"pitch": 0.0, "yaw": 0.0}}


def led(red):
    return {"head_led": [[red, 0, 0]], "body_led": []}


AUDIO = bytes([0x80, 8]) + bytes(170)


def avi(*tracks):
    """Have ffmpeg write the file, so the reader is tested against someone else's writer."""
    with tempfile.TemporaryDirectory() as folder:
        command = ["ffmpeg", "-v", "error"]
        for i, (width, rate, frames) in enumerate(tracks):
            raw = Path(folder, f"{i}.raw")
            raw.write_bytes(b"".join((f if isinstance(f, bytes) else json.dumps(f).encode()).ljust(width) for f in frames))
            command += ["-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{width}x1", "-r", str(rate), "-i", str(raw)]
        for i in range(len(tracks)):
            command += ["-map", str(i)]
        out = Path(folder, "out.avi")
        subprocess.run([*command, "-c:v", "rawvideo", str(out)], check=True)
        return out.read_bytes()


@unittest.skipUnless(shutil.which("ffmpeg"), "needs ffmpeg")
class ActionFile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.heights = [150.0, 140.5, 131.25]
        cls.motion = (500, 100, [motion(h) for h in cls.heights])
        cls.plain = avi(cls.motion, (200, 100, [led(r) for r in (1, 2, 3)]))

    def test_reads_motion_and_lights(self):
        tracks = actionfile.decode(self.plain)
        self.assertEqual(list(tracks), ["motion", "led"])
        self.assertEqual([p["body tran_z"] for p in actionfile.poses(tracks)], self.heights)
        self.assertEqual([f["head_led"][0][0] for f in tracks["led"]["frames"]], [1, 2, 3])
        self.assertEqual(tracks["motion"]["fps"], 100)

    def test_audio_moves_the_other_tracks_along(self):
        # The first packet can be all zeros, which is a gap and not a packet.
        tracks = actionfile.decode(avi(self.motion, (172, 100, [bytes(172), AUDIO, AUDIO]), (200, 100, [led(9)] * 3)))
        self.assertEqual(list(tracks), ["motion", "audio", "led"])

    def test_tracks_can_have_their_own_size_and_rate(self):
        wide = (700, 100, [motion(1.0)] * 10)
        tracks = actionfile.decode(avi(wide, (400, 20, [{"eye_upper": {}}] * 2)))
        self.assertEqual((tracks["motion"]["fps"], tracks["eyes"]["fps"]), (100, 20))
        self.assertEqual((len(tracks["motion"]["frames"]), len(tracks["eyes"]["frames"])), (10, 2))

    def test_damaged_files_are_refused(self):
        for data in (b"", b"hello", self.plain[:-50], self.plain[:2000], self.plain.replace(b'"Body"', b'"Body\x01', 1)):
            with self.assertRaises(actionfile.FormatError):
                actionfile.decode(data)

    def test_same_stance_in_turned_axes_is_the_same_pose(self):
        # Both are the standing pose, as written in two of the robot's own files.
        plain = {"Body": {"yaw": 0.0}, "FootPoint": {"FrontLeftLeg": {"x": 79.15, "y": 69.7}, "BackRightLeg": {"x": -79.15, "y": -69.7}}}
        turned = {"Body": {"yaw": -1.5708}, "FootPoint": {"FrontLeftLeg": {"x": 69.7, "y": -79.15}, "BackRightLeg": {"x": -69.7, "y": 79.15}}}
        self.assertLess(actionfile.gap(actionfile.pose(plain), actionfile.pose(turned))[0], 0.01)

    def test_gap_names_the_biggest_difference(self):
        a, b = (actionfile.pose(motion(h)) for h in (150, 40))
        self.assertEqual(actionfile.gap(a, b), (110, "body tran_z"))

    def test_blank_frames_are_kept_as_gaps(self):
        tracks = actionfile.decode(avi(self.motion, (400, 100, [b"", {"eye_upper": {}}, b""])))
        self.assertEqual(tracks["eyes"]["frames"], [None, {"eye_upper": {}}, None])

    def test_download_only_reads(self):
        dog = mock.Mock()
        dog._call.return_value = {"content": base64.b64encode(self.plain).decode()}
        self.assertEqual(actionfile.download(dog, "sit.avi"), self.plain)
        dog._call.assert_called_once_with("GET", "action-file/download?filename=sit.avi")

    def test_download_gives_up_at_once_if_the_dog_is_gone(self):
        dog = mock.Mock()
        dog._call.side_effect = Unreachable("timed out")
        with self.assertRaises(Unreachable):
            actionfile.download(dog, "sit.avi")
        self.assertEqual(dog._call.call_count, 1)


class RealFiles(unittest.TestCase):
    def test_every_move_starts_and_ends_in_a_known_pose(self):
        """Uses the robot's own files, which are not in git. Fetch them first."""
        if any(not (actionfile.FOLDER / n).exists() for n in actionfile.used_actions()):
            self.skipTest("run: python3 -m sirius.actionfile fetch")
        for posture, points in actionfile.meetings().items():
            for label, pose in points:
                self.assertEqual(identify(pose), posture, label)
