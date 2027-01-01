"""REST client for the robot (firmware 2.4.5, port 8088). Payloads: docs/rest-api.md."""
import http.client
import json
import math
import socket
import sys

from .poses import flatten

DEFAULT_HOST = "192.168.2.152"
IP_BOUND_IF = 25  # macOS: send through one interface, even if a VPN holds the route


class RobotError(Exception):
    pass


class Unreachable(RobotError):
    """No usable answer, as opposed to the robot answering with an error."""


def upright(gravity):
    """False on its side or back: only past about 66 degrees."""
    return gravity[2] > 4


def _heading(turned):
    """Degrees around the upright axis, from a quaternion, or None."""
    try:
        w, x, y, z = (turned[k] for k in "wxyz")
        heading = math.degrees(math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z)))
        return heading if math.isfinite(heading) else None
    except (KeyError, TypeError, ValueError):
        return None


def turned(before, after):
    """Degrees from one heading to another, the short way round. Left is positive."""
    return (after - before + 180) % 360 - 180


class Robot:
    def __init__(self, host=DEFAULT_HOST, port=8088, interface=None, timeout=4):
        self.host, self.port, self.interface, self.timeout = host, port, interface, timeout

    def _connect(self):
        if self.interface and sys.platform != "darwin":
            raise RobotError("--interface is only supported on macOS")
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            sock.settimeout(self.timeout)
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            if self.interface:
                sock.setsockopt(socket.IPPROTO_IP, IP_BOUND_IF, socket.if_nametoindex(self.interface))
            sock.connect((self.host, self.port))
        except OSError:
            sock.close()
            raise
        conn = http.client.HTTPConnection(self.host, self.port, timeout=self.timeout)
        conn.sock = sock
        return conn

    def _call(self, method, path, body=None):
        # One connection per call, so a stop never queues behind another request.
        conn = None
        try:
            conn = self._connect()
            data = None if body is None else json.dumps(body)
            conn.request(method, "/api/v1/" + path, data, {"Content-Type": "application/json"} if data else {})
            reply = json.loads(conn.getresponse().read())
        except (OSError, http.client.HTTPException, ValueError) as exc:
            raise Unreachable(f"{method} {path}: {exc or type(exc).__name__}") from exc
        finally:
            if conn:
                conn.close()
        if not isinstance(reply, dict) or not reply.get("success"):
            message = reply.get("message") if isinstance(reply, dict) else reply
            raise RobotError(f"{method} {path}: robot said {message!r}")
        return reply.get("data") or {}

    # Reading
    def ping(self):
        self._call("GET", "system/ping")

    def battery(self):
        """(fraction 0-1, charging). The robot's own charging flag is wrong, so use the current."""
        charge, current = self.power()
        return charge, current > 0.05

    def power(self):
        """(fraction 0-1, current). The current is above 0 while it charges."""
        data = self._call("GET", "battery/status")
        if not math.isfinite(data["current"]):
            raise RobotError("battery/status: the current is not a number")
        return data["percentage"], data["current"]

    def mode(self):
        return self._call("GET", "user/robot-mode")["robot_mode"]

    def walking_ready(self):
        """True if the motors are in walking mode. If not, the first walk command plays a reset move instead."""
        return self.motor_mode() == 1

    def motor_mode(self):
        return self._call("GET", "motor/mode")["current_mode"]

    def temperatures(self):
        data = self._call("GET", "motor/temperature")
        return {k: v for k, v in data.items() if k.startswith(("front", "back"))}

    def playing(self):
        """Name of the action playing now, or None."""
        data = self._call("GET", "action/status")
        return (data["file_path"].rsplit("/", 1)[-1] or "something unnamed") if data["is_playing"] else None

    def upright(self):
        """False if it is on its side or back."""
        return upright(self.gravity())

    def gravity(self):
        """[x, y, z], measured. About [0, 0, 10] when level. Single readings jump by several degrees."""
        return self.attitude()[0]

    def attitude(self):
        """(gravity, heading): which way it faces, in degrees, or None. Only differences mean something: it has no compass."""
        for _ in range(2):  # one bad reading should not end a session
            data = self.imu()
            felt = [data["linear_acceleration"][axis] for axis in "xyz"]
            if all(map(math.isfinite, felt)):
                return felt, _heading(data.get("orientation"))
        raise RobotError("sensor/imu: the tilt is not a number")

    def distances(self, timeout=None):
        """Its 4x4 distance sensor, and how old that picture is in ms: 4 rows of 4 in mm, None where it has no valid
        reading, 2047 for nothing in range."""
        robot = Robot(self.host, self.port, self.interface, timeout) if timeout else self
        data = robot._call("GET", "sensor/tof")
        return [[cell["distance_mm"] if cell["valid"] else None for cell in row] for row in data["distances_2d"]], data["data_age_ms"]

    def imu(self):
        return self._call("GET", "sensor/imu")

    def pose(self):
        """The pose it is told to hold, not a measurement. See poses.flatten."""
        data = self._call("GET", "transform/status")
        feet = {name.title().replace("_", "") + "Leg": point for name, point in data["foot_points"].items()}
        return flatten(data["body"], feet)

    def actions(self):
        """Return (folder, {file name: listed torque or None})."""
        data = self._call("GET", "action/list?limit=1000")
        return data["action_base_path"], {a["file"]: a.get("torque") for a in data["actions"]}

    # Commanding
    def set_autonomy(self, enabled):
        self._call("POST", "behavior/pause", {"paused": not enabled})
        self._call("POST", "behavior/random-action", {"enabled": enabled})

    def set_vision(self, enabled):
        """Its video stream only sends pictures while this is on. Moves nothing."""
        # Took longer than 4 s to answer on the real dog. A separate client, so stop keeps its short limit.
        Robot(self.host, self.port, self.interface, timeout=20)._call("POST", "vision/detection", {"enabled": enabled})

    def set_mode(self, mode):
        self._call("POST", "user/robot-mode", {"robot_mode": mode})

    def walk(self, direction, speed):
        """"forward", "backward", "turn-left" or "turn-right". Can go on until stop(), or end by itself: resend it, and always stop it."""
        self._call("POST", f"gait/move/{direction}", {"speed": speed})

    def play(self, path, torque):
        """Success only means the request arrived. Check playing() to see if it was accepted."""
        self._call("POST", "action/play", {"file_path": path, "torque": torque})

    def stop(self):
        """Stop actions and walking. Tries both even if one fails."""
        errors = []
        for path in ("gait/stop", "action/stop"):
            try:
                self._call("POST", path, {})
            except RobotError as exc:
                errors.append(str(exc))
        if errors:
            raise RobotError("; ".join(errors))
