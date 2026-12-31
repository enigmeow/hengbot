import array
import math
import shutil
import tempfile
import time
import unittest
import wave
from pathlib import Path

from sirius.speech import RATE, Microphone, SpeechError, choose_microphone, is_speechlike, level, parse_microphones


def tone(seconds, loud=8000):
    return array.array("h", (int(loud * math.sin(i / 5)) for i in range(int(seconds * RATE)))).tobytes()


class Gate(unittest.TestCase):
    def test_gate(self):
        self.assertTrue(is_speechlike(tone(0.5)))
        self.assertFalse(is_speechlike(tone(0.1)))
        self.assertFalse(is_speechlike(tone(1, loud=20)))
        self.assertFalse(is_speechlike(b""))


LISTING = """[AVFoundation indev @ 0x1] AVFoundation video devices:
[AVFoundation indev @ 0x1] [0] HD Pro Webcam C920
[AVFoundation indev @ 0x1] AVFoundation audio devices:
[AVFoundation indev @ 0x1] [0] MacBook Pro Microphone  [uid:BuiltIn]
[AVFoundation indev @ 0x1] [1] HD Pro Webcam C920  [uid:Apple:HD Pro Webcam C920:3] [serial:X]
[AVFoundation indev @ 0x1] [2] Plain Name
"""


class Choosing(unittest.TestCase):
    def test_choose(self):
        found = parse_microphones(LISTING)
        self.assertEqual(found, [(0, "MacBook Pro Microphone"), (1, "HD Pro Webcam C920"), (2, "Plain Name")])
        self.assertEqual(choose_microphone("c920", found), (":1", "HD Pro Webcam C920"))
        self.assertEqual(choose_microphone("default", found)[0], ":default")
        for bad in ("nothing", "pro"):
            with self.assertRaises(SpeechError):
                choose_microphone(bad, found)


@unittest.skipUnless(shutil.which("ffmpeg"), "needs ffmpeg")
class Capture(unittest.TestCase):
    def test_sound_near_the_start_is_kept(self):
        # ffmpeg's "nobuffer" option once silently dropped the first seconds.
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "a.wav"
            with wave.open(str(path), "wb") as w:
                w.setparams((1, 2, RATE, 0, "NONE", None))
                w.writeframes(bytes(RATE) + tone(0.5) + bytes(RATE * 2 * 20))
            mic = Microphone(source=("-re", "-i", str(path)))
            self.addCleanup(mic.close)
            mic.wait_ready(5)
            mic.start()
            time.sleep(1.2)
            pcm = mic.finish()
            mic.start()
            self.assertEqual(level(mic.finish()), 0)  # the same sound is never heard twice
            self.assertTrue(mic.running)
            self.assertGreater(level(pcm), 1000)
