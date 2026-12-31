"""Live frames from a webcam through ffmpeg. Always hands out the newest frame."""
import re
import subprocess
import threading
import time

import numpy as np


class CameraError(Exception):
    pass


def parse_cameras(listing):
    """[(index, name)] from ffmpeg's avfoundation device listing."""
    video = listing.partition("video devices:")[2].partition("audio devices:")[0]
    return [(int(i), n.strip()) for i, n in re.findall(r"\[(\d+)\] (.+?)(?:  \[uid:.*)?$", video, re.M)]


def choose(wanted):
    """Lists devices without opening any. wanted is part of a camera's name."""
    out = subprocess.run(["ffmpeg", "-hide_banner", "-f", "avfoundation", "-list_devices", "true", "-i", ""],
                         capture_output=True, text=True, errors="replace", timeout=20).stderr
    found = [(i, n) for i, n in parse_cameras(out) if wanted.lower() in n.lower()]
    if len(found) != 1:
        raise CameraError(f"{len(found)} cameras match {wanted!r}. Available: "
                          + ", ".join(n for _, n in parse_cameras(out)))
    return found[0]


class Camera:
    def __init__(self, source, size=(1280, 720)):
        """source: ffmpeg input arguments."""
        self.size, self._new, self._frame = size, threading.Condition(), None
        self.count, self._ended = 0, False
        self._proc = subprocess.Popen(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", *source, "-an",
             "-vf", f"scale={size[0]}:{size[1]}", "-pix_fmt", "bgr24", "-f", "rawvideo", "-"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self._thread = threading.Thread(target=self._read, daemon=True)
        self._thread.start()

    @classmethod
    def webcam(cls, name="C920", size=(1280, 720), fps=30):
        index, _ = choose(name)
        return cls(["-f", "avfoundation", "-framerate", str(fps), "-video_size", f"{size[0]}x{size[1]}", "-i", f"{index}:none"], size)

    def _read(self):
        width, height = self.size
        while len(data := self._proc.stdout.read(width * height * 3)) == width * height * 3:
            with self._new:
                self._frame = (time.monotonic(), np.frombuffer(data, np.uint8).reshape(height, width, 3))
                self.count += 1
                self._new.notify_all()
        with self._new:
            self._ended = True
            self._new.notify_all()

    def next(self, after=0, timeout=10):
        """(arrival time, frame) newer than the given time. None if the video ended."""
        with self._new:
            ready = self._new.wait_for(lambda: self._ended or (self._frame and self._frame[0] > after), timeout)
            if self._frame and self._frame[0] > after:
                return self._frame
            if self._ended:
                error = self._proc.stderr.read().decode(errors="replace").strip()
                if error or not self.count:
                    raise CameraError(error or "the camera gave no picture")
                return None
            if not ready:
                raise CameraError("no picture. Check System Settings > Privacy & Security > Camera")

    def close(self):
        self._proc.terminate()
        self._proc.wait()
        self._thread.join(2)
        self._proc.stdout.close()
        self._proc.stderr.close()
