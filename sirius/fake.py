"""A pretend robot that speaks enough of the REST API to test against. It moves nothing."""
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ACTIONS = Path(__file__).resolve().parent.parent / "docs/robot/action-list-2.4.5.json"


class FakeRobot:
    def __init__(self, action_seconds=1.0):
        self.action_seconds, self.calls = action_seconds, []
        self.playing_until, self.mode, self.paused = 0, "ground", False
        self.file, self.height, self.gravity = "", 151.5, 10.0
        self.unsafe = []  # moves started while another was cut off, or from the wrong posture
        self.posture = "stand"
        self._lock = threading.Lock()
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                self.reply(fake.get(self.path.removeprefix("/api/v1/").split("?")[0]))

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
                self.reply(fake.post(self.path.removeprefix("/api/v1/"), body))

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
            "battery/status": {"percentage": 0.9, "current": -1.2, "is_charging": True},
            "user/robot-mode": {"robot_mode": self.mode},
            "motor/temperature": dict.fromkeys(("front_left", "front_right", "back_left", "back_right"), 30),
            "action/status": {"is_playing": time.monotonic() < self.playing_until, "file_path": self.file},
            "sensor/imu": {"linear_acceleration": {"x": 0, "y": 0, "z": self.gravity}},
            "transform/status": {"body": {"tran_z": self.height}},
            "action/list": json.loads(ACTIONS.read_text())["data"],
        }.get(path)

    def post(self, path, body):
        with self._lock:
            self.calls.append((path, body))
            if path == "action/play":
                if time.monotonic() < self.playing_until:
                    return {}  # the real robot also says "success" when it ignores a request
                self.file = body["file_path"]
                self.playing_until = time.monotonic() + self.action_seconds
                self._check_posture(self.file.rsplit("/", 1)[-1])
            elif path == "action/stop":
                if time.monotonic() < self.playing_until:
                    self.posture = "interrupted"
                self.playing_until = 0
            elif path == "user/robot-mode":
                self.mode = body["robot_mode"]
            elif path == "behavior/pause":
                self.paused = body["paused"]
            elif path not in ("behavior/random-action", "gait/stop"):
                return None
        return {}

    def _check_posture(self, name):
        parts = name.split("_")
        start = "sleep" if name.startswith("lie_sleep") else parts[0]
        if start != self.posture:
            self.unsafe.append((self.posture, name))
        if "trans" in name:
            self.posture = "sleep" if "_lie_sleep" in name else parts[2]
        elif name.startswith("stand_default_returnPosition"):
            self.posture = "stand"

    def played(self):
        return [b["file_path"].rsplit("/", 1)[-1] for p, b in self.calls if p == "action/play"]

    def close(self):
        self._server.shutdown()
        self._server.server_close()
