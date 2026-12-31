"""Runs commands in the background so that stop always gets through.

Rules learned from a fall on 2026-12-31 (docs/verification-log.md):
- Only stop interrupts a move. A new command is refused while one is running.
- The robot answers "success" even when it ignores a play request, so check what is playing.
- Never move from an unknown posture, and never reset automatically.
"""
import threading
import time

from .commands import RESET, STAND, plan
from .robot import RobotError

DEFAULT_TORQUE = 1500  # used only when the robot lists none
MAX_MISSED = 3  # failed status checks in a row before giving up; Wi-Fi drops the odd one
STANDING_HEIGHT = 120


class Controller:
    def __init__(self, robot, log=print, poll=0.1, start_grace=2.0, max_action=90, settle=0.7):
        self.robot, self.log = robot, log
        self.poll, self.start_grace, self.max_action, self.settle = poll, start_grace, max_action, settle
        self.posture = None  # None means unknown, and then nothing moves
        self.base, self.torques = "", {}
        self.epoch = 0  # goes up with every stop
        self._lock = threading.RLock()
        self._cancel = threading.Event()
        self._worker = None

    def prepare(self):
        """Stop the robot acting on its own, keep it in place, and see if it is standing."""
        self.base, self.torques = self.robot.actions()
        self.robot.stop()
        self.robot.set_mode("desktop")
        self.robot.set_autonomy(False)  # the robot may answer this with its own reset action
        if self._settled() and self.robot.upright() and self.robot.body_height() > STANDING_HEIGHT:
            self.posture = STAND

    def _settled(self, timeout=10, cancel=None):
        """Wait until nothing has been playing for a moment."""
        deadline, quiet_since = time.monotonic() + timeout, None
        while time.monotonic() < deadline and not (cancel and cancel.is_set()):
            now = time.monotonic()
            if self.robot.playing():
                quiet_since = None
            elif quiet_since is None:
                quiet_since = now
            elif now - quiet_since >= self.settle:
                return True
            time.sleep(self.poll)
        return False

    @property
    def busy(self):
        return self._worker is not None and self._worker.is_alive()

    def submit(self, commands, epoch=None):
        """Start commands if the dog is free. Returns True if started.

        Pass the epoch from when the user spoke, so a stop since then wins.
        """
        if self.posture is None and not self.busy:
            self.log("  I don't know what position the dog is in, so I won't move it. "
                     "Set it upright on the floor, then use reset (r).")
            return False
        return self._start(lambda: plan(commands, self.posture), epoch)

    def reset(self):
        """Stand the dog up from an unknown position. Only call this when the user asks."""
        return self._start(lambda: [(RESET, STAND)], None)

    def _start(self, make_steps, epoch):
        epoch = self.epoch if epoch is None else epoch
        with self._lock:
            if self.busy:
                self.log("  Still busy, so I ignored that. Press s to stop it.")
                return False
            if epoch != self.epoch:
                return False
            steps = make_steps()
            if not steps:
                self.log("  Already there.")
                return False
            self._cancel = threading.Event()
            self._worker = threading.Thread(target=self._run, args=(steps, self._cancel), daemon=True)
            self._worker.start()
            return True

    def stop(self):
        """Stop now. Returns True if the robot confirmed it."""
        self.epoch += 1
        self._cancel.set()
        ok = self._send_stop()  # at once, without waiting for the lock
        with self._lock:
            self._cancel.set()  # may be a newer command than the one above
            worker = self._worker
            if worker and worker.is_alive():
                worker.join(self.robot.timeout * 3 + 1)
                ok = self._send_stop() and not worker.is_alive()  # in case a play crossed with the first stop
        return ok

    def _send_stop(self):
        try:
            self.robot.stop()
            return True
        except RobotError as exc:
            self.log(f"  STOP NOT CONFIRMED: {exc}. Hold its power button or pick it up, keeping clear of the legs.")
            return False

    def wait(self, timeout=None):
        if self._worker:
            self._worker.join(timeout)

    def _run(self, steps, cancel):
        try:
            for name, posture_after in steps:
                self._step(name, posture_after, cancel)
                if cancel.is_set():
                    return
        except RobotError as exc:
            self.posture = None
            self.log(f"  {exc}. Stopping.")
            self._send_stop()

    def _step(self, name, posture_after, cancel):
        if name not in self.torques:
            raise RobotError(f"The robot has no action called {name}")
        if not self._settled(cancel=cancel):
            if cancel.is_set():
                return
            raise RobotError("The dog is still doing something else")
        if not self.robot.upright():
            raise RobotError("The dog is not upright")
        if cancel.is_set():
            return
        self.posture = None  # stays unknown unless this finishes
        self.robot.play(f"{self.base}/{name}", self.torques[name] or DEFAULT_TORQUE)
        if self._finished(name, cancel):
            if not self.robot.upright():
                raise RobotError("The dog fell over")
            self.posture = posture_after

    def _finished(self, name, cancel):
        """Wait for this action to start and end. False if cancelled."""
        started, seen, missed = time.monotonic(), False, 0
        while not cancel.wait(self.poll):
            elapsed = time.monotonic() - started
            try:
                playing = self.robot.playing()
                missed = 0
            except RobotError:
                missed += 1
                if missed >= MAX_MISSED:
                    raise
                continue
            if playing == name:
                seen = True
            elif playing:
                raise RobotError(f"The dog is playing {playing} instead of {name}")
            elif seen:
                return True
            elif elapsed > self.start_grace:
                raise RobotError(f"The dog did not start {name}")
            if elapsed > self.max_action:
                raise RobotError(f"{name} ran too long")
        return False
