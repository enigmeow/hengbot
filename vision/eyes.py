"""The live camera view as something other code can ask: what is the dog doing now? Sends nothing."""
import json
import threading
import time

import cv2

from .camera import Camera, CameraError
from .outline import MOVED, Finder, Motion
from .pose import UNSURE, Pose


class Eyes:
    def __init__(self, empty, stem, camera=None, warm_up=1.5):
        """Saves stem.mp4 and stem.jsonl while it runs."""
        self._finder, self._motion, self._pose = Finder(empty), Motion(), Pose()
        self._latest, self._problem = (UNSURE, None, time.monotonic()), "the camera is starting"
        self._camera, self._stem, self._warm_up = camera or Camera.webcam(), stem, warm_up
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def look(self):
        """(pose name, seconds since that picture, problem or None)"""
        pose, _, at = self._latest
        return pose, time.monotonic() - at, self._problem

    @property
    def moving(self):
        return self._latest[1]

    def _run(self):
        video = cv2.VideoWriter(f"{self._stem}.mp4", cv2.VideoWriter_fourcc(*"mp4v"), 30, self._camera.size)
        seen, first, checked, moved = 0, None, 0, False
        try:
            with open(f"{self._stem}.jsonl", "w") as log:
                while not self._stop.is_set() and (got := self._camera.next(seen)):
                    seen, frame = got
                    first = first or seen
                    if seen < first + self._warm_up:
                        continue
                    if seen - checked > 1:
                        checked, moved = seen, self._finder.camera_moved(frame)
                    dog = self._finder.find(frame)
                    pose, moving = self._pose.update(seen, dog), self._motion.update(seen, dog)
                    self._latest = pose, moving, seen
                    self._problem = MOVED if moved else self._finder.problem
                    video.write(frame)
                    log.write(json.dumps({"wall": round(time.time() - (time.monotonic() - seen), 3), "pose": pose,
                                          "moving": moving, "problem": self._problem}) + "\n")
        except (CameraError, cv2.error) as exc:
            self._problem = f"the camera failed: {exc}"
        finally:
            video.release()
            if not self._stop.is_set():
                self._problem = self._problem or "the camera stopped"

    def close(self):
        self._stop.set()
        self._thread.join(12)
        self._camera.close()
