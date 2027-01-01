"""The combined recorder, with pretend cameras and the pretend dog. Never opens a real camera or microphone."""
import json
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

try:
    import cv2
    import numpy as np
except ModuleNotFoundError as exc:
    raise unittest.SkipTest(str(exc))

from sirius.fake import FakeRobot
from sirius.robot import Robot
from vision import record as module
from vision.camera import CameraError
from vision.record import combine, dog_source, record

TONE = ["-f", "lavfi", "-i", "testsrc=r=30:s=320x240,realtime[out0];sine=r=48000,arealtime[out1]"]


class Stream:
    """Sends pictures like the dog's camera: black, but white from one moment on the clock."""

    def __init__(self, delay=0.0, last=1e9):
        self.white_at, self.open, self.most = float("inf"), 0, 0
        stream = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                stream.open += 1
                stream.most = max(stream.most, stream.open)
                self.send_response(200)
                self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=--jpgboundary")
                self.end_headers()
                try:
                    for i in range(int(min(last, 1e6))):
                        shade = 255 if time.time() - delay >= stream.white_at else 0
                        data = cv2.imencode(".jpg", np.full((240, 320, 3), shade, np.uint8))[1].tobytes()
                        self.wfile.write(b"--jpgboundary\r\nContent-Type: image/jpeg\r\nContent-Length: %d\r\n\r\n%s\r\n" % (len(data), data))
                        time.sleep(1 / 30)
                except OSError:
                    pass
                finally:
                    stream.open -= 1

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.source = dog_source(Robot("127.0.0.1"), self.server.server_port)

    def close(self):
        self.server.shutdown()
        self.server.server_close()


class RecordTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder, self.log = Path(temp.name) / "session", []
        self.fake = FakeRobot()
        self.addCleanup(self.fake.close)
        self.robot = Robot("127.0.0.1", self.fake.port)

    def stream(self, **options):
        stream = Stream(**options)
        self.addCleanup(stream.close)
        return stream

    def flash(self, delay):
        """Seconds between the flash on the left and on the right of the combined video."""
        near, dog = self.stream(), self.stream(delay=delay)

        def begun():
            near.white_at = dog.white_at = time.time() + 1
        record(self.folder, 2.5, near.source, self.robot, dog.source, self.log.append, begun)
        left, right = self.flashes(combine(self.folder, 0))
        return round(right - left, 3)  # whole pictures: 3 of them are 0.1 s, not a bit more

    def flashes(self, path):
        """Seconds until the left and the right half turn white."""
        video = cv2.VideoCapture(str(path))
        found = [None, None]
        i = 0
        while (got := video.read())[0]:
            half = got[1].shape[1] // 2
            for side, part in enumerate((got[1][:, :half], got[1][:, half:])):
                if found[side] is None and part.mean() > 128:
                    found[side] = i
            i += 1
        self.assertNotIn(None, found)
        return found[0] / 30, found[1] / 30

    def test_lines_up_with_a_film_made_while_it_moves(self):
        """That film has its clock times in a list beside it, and here it lost a third of its pictures."""
        dog, stem, own = self.stream(), self.folder.parent / "watched", self.folder.parent / "own.mkv"
        with mock.patch.object(module, "dog_source", lambda robot: dog.source):
            film = module.film_dog(self.robot, own)
        out = cv2.VideoWriter(f"{stem}.mp4", cv2.VideoWriter_fourcc(*"mp4v"), 30, (320, 240))
        flash, end = time.time() + 1, time.time() + 2.5
        dog.white_at = flash
        with open(f"{stem}.jsonl", "w") as log:
            while (now := time.time()) < end:
                out.write(np.full((240, 320, 3), 255 if now >= flash else 0, np.uint8))
                log.write(json.dumps({"wall": now}) + "\n")
                time.sleep(0.05)
        out.release()
        module.stop_dog(self.robot, film)
        with mock.patch.object(module, "combine", lambda folder: combine(folder, 0)):
            left, right = self.flashes(module.combine_watched(stem, own))
        self.assertAlmostEqual(left, right, delta=0.15)

    def test_no_picture_from_the_dog_switches_everything_off(self):
        with mock.patch.object(module, "dog_source", lambda robot: ["-f", "mpjpeg", "-i", "http://127.0.0.1:9/"]):
            with self.assertRaises(CameraError):
                module.film_dog(self.robot, self.folder.parent / "own.mkv")

    def test_both_videos_line_up(self):
        self.assertAlmostEqual(self.flash(0), 0, delta=0.1)

    def test_a_late_dog_video_shows_as_late(self):
        self.assertAlmostEqual(self.flash(0.5), 0.5, delta=0.1)

    def test_only_switches_vision_on_and_off_and_closes_its_connection(self):
        dog = self.stream()
        facts = record(self.folder, 1, TONE, self.robot, dog.source, self.log.append)
        self.assertEqual(self.fake.calls, [("vision/detection", {"enabled": True}), ("vision/detection", {"enabled": False})])
        time.sleep(0.3)
        self.assertEqual((dog.most, dog.open), (1, 0))
        rows = [json.loads(line) for line in (self.folder / "readings.jsonl").read_text().splitlines()]
        self.assertGreater(len(rows), 4)
        self.assertTrue(facts["all_running"] <= rows[0]["pose"]["wall"] <= facts["ended"])

    def test_readings_alone_send_nothing(self):
        record(self.folder, 0.5, TONE, self.robot, log=self.log.append)
        self.assertEqual(self.fake.calls, [])

    def test_sound_is_kept(self):
        record(self.folder, 1, TONE, self.robot, self.stream().source, self.log.append)
        import subprocess
        out = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(combine(self.folder)), "-af", "volumedetect", "-vn", "-f", "null", "-"],
                             capture_output=True, text=True).stderr
        self.assertGreater(float(out.split("mean_volume:")[1].split()[0]), -40)

    def test_a_missing_dog_video_stops_everything(self):
        with self.assertRaises(CameraError):
            record(self.folder, 1, TONE, self.robot, dog_source(self.robot, 1), self.log.append)
        self.assertFalse(self.fake.seeing)

    def test_losing_the_dog_video_keeps_the_webcam(self):
        facts = record(self.folder, 2.5, TONE, self.robot, self.stream(last=30).source, self.log.append)
        self.assertEqual(facts["lost"], ["dog"])
        self.assertGreater(facts["pictures"]["webcam"], 50)

    def test_beeps_near_the_start_and_the_end(self):
        played = []
        facts = record(self.folder, 3, TONE, log=self.log.append, beep=lambda path: played.append(path.stat().st_size))
        self.assertEqual(len(played), 2)
        self.assertGreater(played[0], 10000)
        self.assertAlmostEqual(facts["beeps_asked"][0] - facts["all_running"], 1, delta=0.15)
        self.assertAlmostEqual(facts["beeps_asked"][1] - facts["all_running"], 2, delta=0.15)

    def test_ctrl_c_finishes_the_files(self):
        def begun():
            raise KeyboardInterrupt
        facts = record(self.folder, 9, TONE, log=self.log.append, begun=begun)
        self.assertGreater(facts["starts"]["webcam"], time.time() - 60)
