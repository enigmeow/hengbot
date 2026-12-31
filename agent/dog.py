"""Everything Claude can do to the dog. The rules are enforced here, not in the prompt.

- Three tools. A move is one of the names in sirius.commands, and goes through Controller.run,
  so every pose, battery and temperature check applies.
- The user confirms each move, after seeing every step in it.
- Anything but success ends the request. Nothing is retried, and only the user can start again.
"""
import json
import math

from sirius.commands import COMMANDS, plan
from sirius.controller import DONE, HELP, STOPPED, Controller
from sirius.fake import FakeRobot
from sirius.poses import identify
from sirius.robot import Robot, RobotError

MAX_MOVES = 3  # per request
MAX_QUESTIONS = 3  # per move, if the dog keeps changing its pose
BY_NAME = {c.name: c for c in COMMANDS}
STOP_SENT = "The dog accepted the stop. It can keep moving for 2 to 3 seconds."
STOPPED_REQUEST = "There was a stop. If the dog was moving, it can keep moving for 2 to 3 seconds."
STOP_LOST = "STOP NOT CONFIRMED. Switch the dog off or pick it up."
STATE_NOTE = ("The posture is the one the dog is commanded to hold, not a measurement. "
              "The dog does not report actions it starts on its own.")


def _tool(name, description, properties=None):
    properties = properties or {}
    return {"name": name, "description": description, "strict": True,
            "input_schema": {"type": "object", "properties": properties, "required": list(properties), "additionalProperties": False}}


TOOLS = [
    _tool("get_state", "Read the dog's commanded posture, battery and leg temperatures. Moves nothing."),
    _tool("do_command", "Ask the user to approve one command, and do it if they say yes. It changes posture first if it has to, "
          "so there is no need to ask for that separately. Returns when the move has ended.",
          {"name": {"type": "string", "enum": list(BY_NAME)}}),
    _tool("stop", "Ask the dog to stop. This ends the current request."),
]


def simulated(log, action_seconds=2.0, **timing):
    """A pretend dog and its controller. There is deliberately no way to name a real one."""
    fake = FakeRobot(action_seconds)
    return fake, Controller(Robot("127.0.0.1", fake.port), log=log, **timing)


class Dog:
    def __init__(self, controller, confirm):
        """confirm(question) must return True for yes. Anything else is a no."""
        self.controller, self.robot, self.confirm = controller, controller.robot, confirm
        self.ready = controller.prepare()
        self.ended, self.epoch, self.moves = "There is no request", None, 0

    def new_request(self):
        self.epoch, self.moves = self.controller.epoch, 0
        self.ended = "" if self.ready else "I could not take over the dog, so nothing will move. The reason was given when the program started."

    def check_stop(self):
        """End the request if there has been a stop since it began."""
        if not self.ended and self.controller.epoch != self.epoch:
            self.ended = STOPPED_REQUEST
        return self.ended

    def use(self, tool, given):
        """Run a tool for Claude. Returns (text, whether it is an error)."""
        if self.check_stop():
            return f"Not run. This request is over: {self.ended}", True
        if tool == "get_state" and given == {}:
            return self._state()
        if tool == "stop" and given == {}:
            self.ended = STOP_SENT if self.controller.stop() else STOP_LOST
            return self.ended, False
        if tool == "do_command" and isinstance(given, dict) and set(given) == {"name"}:
            name = given["name"]
            if isinstance(name, str) and name in BY_NAME:
                return self._move(BY_NAME[name])
        return "Not run. There is no such tool or command.", True

    def _state(self):
        try:
            charge, charging = self.robot.battery()
            state = {"commanded_posture": identify(self.robot.pose()) or "unknown", "upright": self.robot.upright(),
                     "battery_percent": math.floor(charge * 100), "charging": charging,
                     "leg_temperatures_c": self.robot.temperatures(), "note": STATE_NOTE}
        except (RobotError, KeyError, TypeError, ValueError) as exc:
            return f"Could not read the dog: {exc}", True
        return json.dumps(state), False

    def _end(self, reason):
        self.ended = reason
        return reason, True

    def _move(self, command):
        if self.moves >= MAX_MOVES:
            return self._end(f"The limit is {MAX_MOVES} moves for one request.")
        self.moves += 1
        try:
            posture = self._agree(command)
        except RobotError as exc:
            return self._end(f"Could not read the dog: {exc}")
        if self.check_stop():
            return self.ended, True
        if not posture:
            return "The dog is already in that posture, so nothing moved.", False
        result = self.controller.run([command], self.epoch, posture)
        if result.status == STOPPED:
            return self._end(STOPPED_REQUEST)
        if result.status != DONE:
            return self._end(f"{command.name} was {result.status}: {result.reason}")
        return f"{command.name}: done.", False

    def _agree(self, command):
        """The posture the user approved the steps from, or None if there are no steps or the request has ended."""
        approved = None
        for asked in range(MAX_QUESTIONS + 1):
            posture = identify(self.robot.pose())
            if posture is None:
                self._end("The dog is not in a pose I know. " + HELP)
                return None
            steps = plan([command], posture)
            if not steps:
                return None
            if steps == approved:
                return posture
            if asked == MAX_QUESTIONS:
                break
            if self.confirm(describe(command, steps)) is not True:
                if not self.check_stop():
                    self._end("You did not say yes, so nothing moved.")
                return None
            if self.check_stop():
                return None
            approved = steps
        self._end("The dog keeps changing its pose, so I gave up.")
        return None


def describe(command, steps):
    """The question for the user, built only from our own tables."""
    parts = [command.name if name == command.action else f"{before} to {after}".replace("_", " ") for name, before, after in steps]
    return f"Move the dog? {command.name}: {', then '.join(parts)}"
