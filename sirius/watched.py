"""Moves the dog only while an outside camera agrees with what the dog says about itself.

The camera can only refuse. It never starts a move, and it does not replace a person within reach.
"""
import time

from .controller import DONE, FAILED, REFUSED, Result, WalkBack
from .poses import identify
from .robot import Unreachable

SEEN_AS = {"stand": "standing", "sit": "sitting", "sit_happy": "sitting", "lie": "lying"}


class Watched:
    def __init__(self, controller, look, log=print, patience=4.0, steady=0.7):
        """look() returns (pose name, seconds since that picture, problem or None)."""
        self.controller, self.look, self.log = controller, look, log
        self.patience, self.steady = patience, steady
        self.over = None  # why no more moves are allowed

    def _agrees(self, posture):
        """Wait for the camera to see this posture without a break. Returns "" or what it saw instead."""
        wanted, since, end, seen = SEEN_AS[posture], None, time.monotonic() + self.patience, "nothing yet"
        while time.monotonic() < end:
            pose, age, problem = self.look()
            seen = problem or (f"no new picture for {age:.1f} s" if age > 0.5 else pose)
            now = time.monotonic()
            if seen != wanted:
                since = None
            elif since is None:
                since = now
            elif now - since >= self.steady:
                return ""
            time.sleep(0.05)
        return seen

    def _link(self, checks=10, limit=0.4, tries=5):
        """True once the dog has answered this many times in a row quickly. A stop is only as fast as the link."""
        for _ in range(tries):
            for _ in range(checks):
                began = time.monotonic()
                try:
                    self.controller.robot.ping()
                except Unreachable:
                    break
                if time.monotonic() - began > limit:
                    break
                time.sleep(0.05)
            else:
                return True
        return False

    def run(self, command):
        """Do one command or WalkBack. Anything but done ends the session."""
        if self.over:
            return Result(REFUSED, f"This session is over: {self.over}")
        epoch = self.controller.epoch
        result = self._run(command, epoch)
        if result.status != DONE:
            self.over = result.reason or result.status
        name = f"walk back {command.seconds} s" if isinstance(command, WalkBack) else command.name
        self.log(f"  {name}: {result.status}{', ' + result.reason if result.reason else ''}")
        return result

    def _run(self, command, epoch):
        if not self._link():
            return Result(REFUSED, "The connection to the dog is too slow or unreliable")
        before = identify(self.controller.robot.pose())
        if before is None:
            return Result(REFUSED, "The dog is not in a pose I know")
        if seen := self._agrees(before):
            return Result(REFUSED, f"The dog says {before}, but the camera says {seen}")
        result = self.controller.run(command if isinstance(command, WalkBack) else [command], epoch, before)
        if result.status != DONE:
            return result
        after = identify(self.controller.robot.pose())
        if after is None:
            return Result(FAILED, "It ended in a pose I don't know", result.completed)
        if seen := self._agrees(after):
            return Result(FAILED, f"The dog says {after}, but the camera says {seen}", result.completed)
        return result
