"""Runs commands in the background so that stop always gets through.

Rules learned from a fall on 2026-12-31 (docs/verification-log.md):
- Only stop interrupts a move. A new command is refused while one is running.
- The robot answers "success" even when it ignores a play request, so check what is playing.
- Never assume the posture. Before every move, compare the robot's pose with the pose that
  move starts from, and refuse if they differ.
"""
import threading
import time

from .commands import plan
from .poses import STAND, identify, matches, moved
from .robot import RobotError

DEFAULT_TORQUE = 1500  # used only when the robot lists none
MAX_MISSED = 3  # failed status checks in a row before giving up; Wi-Fi drops the odd one
STANDING_HEIGHT = 120  # looser than a pose match, because it sways when idle
HELP = "Switch it off, then on again: it stands up by itself when it starts."


class Controller:
    def __init__(self, robot, log=print, poll=0.1, start_grace=2.0, max_action=90, settle=0.7, takeover=2.0):
        self.robot, self.log = robot, log
        self.poll, self.start_grace, self.max_action, self.settle = poll, start_grace, max_action, settle
        self.base, self.torques = "", {}
        self.takeover = takeover  # longer, to catch a slow sway at its turning point
        self.took_over = False  # we changed its mode or paused its behaviour
        self.ready = False  # and it then stood still, so commands are allowed
        self.epoch = 0  # goes up with every stop
        self._lock = threading.RLock()
        self._cancel = threading.Event()
        self._worker = None

    def prepare(self):
        """Take over from the robot's own behaviour. Returns False, having sent nothing, if it can't."""
        self.ready = False
        self.base, self.torques = self.robot.actions()
        if not self.robot.upright():
            self.log("The dog is not upright. " + HELP)
            return False
        if self.robot.pose()["body tran_z"] < STANDING_HEIGHT:
            # It may be sitting or lying from our last session, or acting on its own: we can't tell.
            # Pausing its behaviour can make it play its own reset, which assumes it is standing.
            self.log("The dog is not standing, so I won't take over. " + HELP)
            return False
        self.took_over = True
        self.robot.stop()
        self.robot.set_mode("desktop")
        self.robot.set_autonomy(False)
        if self._settled(quiet=self.takeover) and matches(self.robot.pose(), STAND):
            self.ready = True
            return True
        self.log("The dog did not settle into its standing pose, so I won't move it. " + HELP)
        return False

    def _settled(self, timeout=10, cancel=None, quiet=None):
        """Wait until nothing is playing and the pose has held still for a moment.

        The pose matters because the robot does not report its own actions as playing.
        """
        quiet = self.settle if quiet is None else quiet
        deadline, since, still = time.monotonic() + timeout, None, None
        while time.monotonic() < deadline and not (cancel and cancel.is_set()):
            now = time.monotonic()
            playing, pose = self.robot.playing(), self.robot.pose()
            if playing or still is None or moved(still, pose):
                since, still = now, pose
            elif now - since >= quiet:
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
        epoch = self.epoch if epoch is None else epoch
        with self._lock:
            if not self.ready:
                self.log("  I have not taken over the dog, so I won't move it.")
                return False
            if self.busy:
                self.log("  Still busy, so I ignored that. Press s to stop it.")
                return False
            if epoch != self.epoch:
                return False
            self._cancel = threading.Event()
            self._worker = threading.Thread(target=self._run, args=(commands, self._cancel), daemon=True)
            self._worker.start()
            return True

    def stop(self):
        """Ask it to stop. True if the robot accepted; it can still move for 2 to 3 seconds."""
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

    def _run(self, commands, cancel):
        try:
            self._wait_until_free(cancel)
            if cancel.is_set():
                return
            posture = identify(self.robot.pose())
            if posture is None:
                self.log("  The dog is not in a pose I know, so I won't move it. " + HELP)
                return
            steps = plan(commands, posture)
            if not steps:
                self.log("  Already there.")
            for step in steps:
                self._step(*step, cancel)
                if cancel.is_set():
                    return
        except RobotError as exc:
            self.log(f"  {exc}. Stopping.")
            self._send_stop()

    def _wait_until_free(self, cancel):
        if not self._settled(cancel=cancel) and not cancel.is_set():
            raise RobotError("The dog is still doing something else")

    def _step(self, name, before, after, cancel):
        if name not in self.torques:
            raise RobotError(f"The robot has no action called {name}")
        self._wait_until_free(cancel)
        if not self.robot.upright():
            raise RobotError("The dog is not upright")
        if not matches(self.robot.pose(), before):
            raise RobotError(f"Refused {name}: it starts from the {before} pose and the dog is not in it")
        if cancel.is_set():
            return
        self.robot.play(f"{self.base}/{name}", self.torques[name] or DEFAULT_TORQUE)
        if self._finished(name, cancel):
            if not self.robot.upright():
                raise RobotError("The dog fell over")
            if not matches(self.robot.pose(), after):
                raise RobotError(f"{name} did not end in the {after} pose")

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
