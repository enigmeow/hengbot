"""A pretend robot that speaks enough of the REST API to test against. It moves nothing."""
import json
import math
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .commands import TRANSITIONS
from .poses import LEGS, POSES, SIT_HAPPY, STAND, identify, matches

ACTIONS = Path(__file__).resolve().parent.parent / "docs/robot/action-list-2.4.5.json"


class FakeRobot:
    def __init__(self, action_seconds=1.0):
        self.action_seconds, self.calls = action_seconds, []
        self.playing_until, self.mode, self.paused = 0, "ground", False
        self.file, self.gravity = "", 10.0
        self.lean = lambda: 0.0  # radians its body really leans beyond what it was told
        self.ahead, self.floor = 2047, 220  # mm its distance sensor sees: something in front of it, and the floor
        self.walking_to, self.pace = None, 300  # mm a second
        self.heading, self.turn_rate = 0.0, 40  # degrees, left is positive, and degrees a second. The rate is a guess
        self.swing = 5  # degrees its heading goes to and fro while the legs move, as seen on 2027-01-01
        self.lag = 0  # seconds the legs move before it gets anywhere. About 0.5 on the real one, which then does 80 mm a second
        self.distances, self.distance_age = None, 1  # to answer with exactly these, and how old they are in ms
        self.picture, self.pictured = None, 0
        self.every, self.pictures = 0.086, 0  # seconds between new pictures, measured 2027-01-01; some took 0.24
        self.narrow = False  # the thing in front fills one column only
        self.coast = 0.1  # seconds it still moves after gait/stop. A guess, never measured
        self.cancel_seconds = 0  # the real robot can take 2 to 3 seconds to stop
        self.sway = 0  # moves on its own by this much while its status says idle, until paused
        self.sways_when_paused = False
        self.seeing = False  # vision detection, which its video needs
        self.walking_since, self.walked = None, []  # seconds of each walk
        self.motor_mode, self.walk_delay = 1, 0.2  # the legs start this long after the command
        self.resets, self.reset_seconds, self.resetting = 0, 0.3, 0  # the real reset takes about 2.8 s
        self.unsafe = []  # moves that started from the wrong pose
        self.ignored = []  # moves requested while another was running
        # Faults, all off. Tests turn them on.
        self.charge, self.current = 0.9, -1.2
        self.legs = dict.fromkeys(("front_left", "front_right", "back_left", "back_right"), 30)
        self.idle_pose = lambda pose: pose  # its own movement, which the real status does not report
        self.fault = lambda path: None  # "error" to answer with one, "drop" to hang up
        self.put(STAND)
        self._lock = threading.Lock()
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                path = self.path.removeprefix("/api/v1/").split("?")[0]
                self.answer(path, lambda: fake.get(path))

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
                path = self.path.removeprefix("/api/v1/")
                self.answer(path, lambda: fake.post(path, body))

            def answer(self, path, respond):
                fault = fake.fault(path)
                if fault != "drop":  # a dropped request never arrives
                    self.reply(None if fault else respond())

            def reply(self, data):
                body = json.dumps({"success": data is not None, "data": data,
                                   "message": "Success" if data is not None else "not found"}).encode()
                self.send_response(200 if data is not None else 404)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._server.daemon_threads = True
        self.port = self._server.server_address[1]
        threading.Thread(target=self._server.serve_forever, daemon=True).start()

    def get(self, path):
        return {
            "system/ping": {},
            "battery/status": {"percentage": self.charge, "current": self.current, "is_charging": True},
            "user/robot-mode": {"robot_mode": self.mode},
            "motor/temperature": self.legs,
            "motor/mode": {"current_mode": self.motor_mode},
            "action/status": {"is_playing": time.monotonic() < self.playing_until, "file_path": self.file},
            "sensor/imu": self._imu(),
            "sensor/tof": self._tof(),
            "transform/status": self._transform(),
            "action/list": json.loads(ACTIONS.read_text())["data"],
        }.get(path)

    def post(self, path, body):
        with self._lock:
            self.calls.append((path, body))
            if path == "action/play":
                if time.monotonic() < self.playing_until:
                    self.ignored.append(body["file_path"])
                    return {}  # the real robot also says "success" when it ignores a request
                self.file = body["file_path"]
                self._begin(self.file.rsplit("/", 1)[-1])
            elif path in ("gait/move/backward", "gait/move/forward", "gait/move/turn-left", "gait/move/turn-right"):
                self.walking_to = path.rsplit("/", 1)[-1]
                if self.motor_mode != 1:  # the real robot plays its reset move instead of walking
                    self.motor_mode, self.resets = 1, self.resets + 1
                    # Then it walks as told, until gait/stop: one command was enough for 1.3 s on 2027-01-01.
                    self.resetting = self.walking_since = time.monotonic() + self.reset_seconds
                else:
                    self.walking_since = self.walking_since or time.monotonic()
            elif path == "gait/stop":
                if self.walking_since:
                    self.ahead, self.heading = self._ahead(self.coast), self._facing(self.coast)
                    self.walked.append(max(0, time.monotonic() - self.walking_since))
                    if time.monotonic() < self.resetting:
                        self.unsafe.append(("reset", "stopped"))
                self.walking_since = None
            elif path == "action/stop":
                self.playing_until = min(self.playing_until, time.monotonic() + self.cancel_seconds)
            elif path == "user/robot-mode":
                self.mode = body["robot_mode"]
            elif path == "vision/detection":
                self.seeing = body["enabled"]
            elif path == "behavior/pause":
                self.paused = body["paused"]
            elif path not in ("behavior/random-action",):
                return None
        return {}

    def put(self, pose):
        """Place it in a posture or pose, settled."""
        self.start = self.end = POSES.get(pose, pose) if isinstance(pose, str) else pose
        self.playing_until, self.began = 0, 0

    def pose(self):
        """Moves steadily from start to end, and stays where a stop left it."""
        done = (min(time.monotonic(), self.playing_until) - self.began) / self.action_seconds if self.began else 1
        done = max(0, min(1, done))
        pose = {k: v + (self.end[k] - v) * done for k, v in self.start.items()}
        if self.walking_since and time.monotonic() - self.walking_since > self.walk_delay:
            pose["body tran_z"] += 15 * math.sin(time.monotonic() * 12)
        if self.sway and (self.sways_when_paused or not self.paused):
            pose["body tran_z"] += self.sway * math.sin(time.monotonic() * 20)
        return pose if time.monotonic() < self.playing_until else self.idle_pose(pose)

    def _transform(self):
        pose, feet = self.pose(), {}
        for leg in LEGS:
            side = ("front" if "Front" in leg else "back") + ("_left" if "Left" in leg else "_right")
            feet[side] = {axis: pose[f"{leg} {axis}"] for axis in "xyz"}
        return {"body": {k[5:]: v for k, v in pose.items() if k.startswith("body ")}, "head": {}, "foot_points": feet}

    def _under_way(self, more=0):
        """Seconds it has been getting somewhere."""
        return max(0, time.monotonic() - self.walking_since - self.walk_delay - self.lag + more) if self.walking_since else 0

    def _ahead(self, more=0):
        """Where the thing in front is by now."""
        way = {"forward": 1, "backward": -1}.get(self.walking_to, 0)
        return self.ahead - self.pace * self._under_way(more) * way if self.ahead < 2047 else 2047

    def _facing(self, more=0):
        """Its heading by now, without the swinging, from -180 to 180 as the real one reports it."""
        way = {"turn-left": 1, "turn-right": -1}.get(self.walking_to, 0)
        return (self.heading + self.turn_rate * self._under_way(more) * way + 180) % 360 - 180

    def _distances(self):
        """As the real one did with a box: a thing in front fills every row, also where the floor was."""
        ahead = max(11, min(2047, round(self._ahead())))
        jump = round(25 * math.sin(time.monotonic() * 9)) if self.walking_since and self.floor < 2047 else 0
        background = [[2047] * 4] * 3 + [[2047, self.floor + jump, self.floor + jump, 2047]]
        return [[{"distance_mm": ahead if ahead < 2047 and (column == 1 or not self.narrow) else background[row][column], "valid": True}
                 for column in range(4)] for row in range(4)]

    def _tof(self):
        now = time.monotonic()
        if now - self.pictured > self.every:
            self.picture, self.pictured, self.pictures = self._distances(), now, self.pictures + 1
            for row in self.picture:
                for cell in row:
                    if cell["distance_mm"] < 2047:
                        cell["distance_mm"] += self.pictures % 2  # the real one never repeats itself exactly
        # As on the real dog, the age is that of the message. It does not grow when the sensor itself is stuck.
        return {"distances_2d": self.distances or self.picture, "data_age_ms": self.distance_age}

    def _imu(self):
        pitch = self.pose()["body pitch"] + self.lean()
        swing = self.swing * math.sin(time.monotonic() * 13) if self._under_way() else 0  # two steps take about 0.47 s
        half = math.radians(self._facing() + swing) / 2
        return {"linear_acceleration": {"x": self.gravity * math.sin(pitch), "y": 0, "z": self.gravity * math.cos(pitch)},
                "orientation": {"w": math.cos(half), "x": 0, "y": 0, "z": math.sin(half)}}

    def _begin(self, name):
        pair = next((pair for pair, file in TRANSITIONS.items() if file == name), None)
        begin, end = pair or (SIT_HAPPY if name.startswith("sit_happy") else name.split("_")[0],) * 2
        now = self.pose()
        if not matches(now, begin):
            self.unsafe.append((identify(now), name))
        self.start, self.end, self.began = now, POSES[end], time.monotonic()
        self.playing_until = self.began + self.action_seconds

    def played(self):
        return [b["file_path"].rsplit("/", 1)[-1] for p, b in self.calls if p == "action/play"]

    def close(self):
        self._server.shutdown()
        self._server.server_close()
