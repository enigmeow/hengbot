"""Runs commands in the background so that stop always gets through.

Rules learned from a fall on 2026-12-31 (docs/verification-log.md):
- Only stop interrupts a move. A new command is refused while one is running.
- The robot answers "success" even when it ignores a play request, so check what is playing.
- Never assume the posture. Before every move, compare the robot's pose with the pose that
  move starts from, and refuse if they differ.
"""
import math
import threading
import time
from dataclasses import dataclass
from statistics import median

from .commands import plan
from .poses import STAND, identify, matches, moved
from .robot import RobotError, Unreachable, turned, upright

DEFAULT_TORQUE = 1500  # used only when the robot lists none
MAX_MISSED = 3  # failed status checks in a row before giving up; Wi-Fi drops the odd one
MIN_CHARGE = 0.3
LEG_SENSORS = ("front_left", "front_right", "back_left", "back_right")
MAX_LEG_TEMP = 55  # °C. Our own cautious limit, not the vendor's; the hottest seen is 46
MAX_TILTED = 5  # degrees between two medians; single readings were up to 7 off in tilt and 10 in roll
STANDING_HEIGHT = 120  # looser than a pose match, because it sways when idle
HELP = "Switch it off, then on again: it stands up by itself when it starts."
# Walking forwards, all in mm from its distance sensor, which reads 5 to 10 cm more than the distance from its nose.
# Seen on 2027-01-01 while it stood and walked: the upper two rows were steady, the lower two followed its swaying.
CLEAR = 450  # nothing nearer than this in the upper two rows, unless for an instant: single readings stray
CLOSE = 350  # nor nearer than this, not even once
LOW = 100  # nor nearer than this in the lower two, which see the floor at 129 and more
FLOOR = 1000  # the middle of the lowest row must see something nearer than this
OLD = 200  # ms a message may be old, with the time the answer took
STUCK = 0.5  # seconds the same picture may stay. New ones came every 0.09 s, 0.24 at worst, and never repeated exactly
STRAY = 0.25  # seconds a single stray picture can stay
HANGS = 0.5  # seconds one round of checks may take while it walks
NOSE = 250  # as CLEAR, for turning on the spot: it may turn away from what it must not walk into
NOSE_CLOSE = 150  # as CLOSE, for the same
MAX_TURN = 45  # degrees in one turn. While the legs move its heading also swings by about 5 to each side
WALK_SPEED = 0.45  # a fraction; owners report 0.10 marches in place and 0.45 walks
WALK_RESEND = 0.3
WALK_START = 2.5  # seconds for the legs to start moving; the robot accepts walks it then ignores
DONE, REFUSED, FAILED, STOPPED = "done", "refused", "failed", "stopped"


def _between(a, b):
    """Degrees between two directions."""
    return math.degrees(math.acos(max(-1, min(1, sum(x * y for x, y in zip(a, b)) / (math.hypot(*a) * math.hypot(*b) or 1)))))


def _in_the_way(rows, clear=CLEAR, close=CLOSE):
    """Why not to walk forwards, or with smaller limits why not to turn, from one picture of its distance sensor, and how many seconds that must last to count.
    ("", 0) if the way is free."""
    if len(rows) != 4 or any(len(row) != 4 or None in row for row in rows):
        return "its distance sensor has no full picture", 0
    near, low = min(rows[0] + rows[1]), min(rows[2] + rows[3])
    if near >= close and low < LOW:
        return f"something low is right in front, {low} mm from its distance sensor", 0
    if near < clear:
        return f"something is in front, {near} mm from its distance sensor", 0 if near < close else STRAY
    # Only good for not starting at an edge. It sees the floor just ahead of its feet, so while walking this is too late.
    return ("it sees no floor in front", 0.3) if min(rows[3][1:3]) > FLOOR else ("", 0)


class Refused(RobotError):
    """A check said no, so the move was never sent."""


@dataclass(frozen=True)
class Result:
    """How some commands ended. REFUSED means the next move was not sent; earlier ones may have run."""
    status: str
    reason: str = ""
    completed: tuple = ()  # action files that finished, in order


@dataclass(frozen=True)
class Walk:
    """A short walk from standing: one of the classes below. Give it to run() in place of a list of commands."""
    seconds: float  # counted from when the legs are seen to move, but never more than `late` longer in all
    clear = close = None  # how much room its distance sensor must see. None: nobody looks

    @property
    def name(self):
        return "walk " + self.direction


class WalkBack(Walk):
    direction, most, late = "backward", 1.5, WALK_START


class WalkForward(Walk):
    """Only while its distance sensor sees free space."""
    direction, most, late, clear, close = "forward", 1.0, 0.5, CLEAR, CLOSE


class Turn(Walk):
    """On the spot, until the time is up or it has turned by MAX_TURN. Measure at rest how far it came."""
    most, late, clear, close = 1.0, 0.5, NOSE, NOSE_CLOSE

    @property
    def name(self):
        return self.direction.replace("-", " ")


class TurnLeft(Turn):
    direction = "turn-left"


class TurnRight(Turn):
    direction = "turn-right"


class _Job:
    """One submission: its thread, its cancel flag and, at the end, its result."""
    def __init__(self, target, commands, expected):
        self.expected = expected
        self.cancel, self.completed, self.result = threading.Event(), [], None
        self.thread = threading.Thread(target=target, args=(commands, self), daemon=True)

    def finish(self, status, reason=""):
        self.result = Result(status, reason, tuple(self.completed))


class Controller:
    def __init__(self, robot, log=print, poll=0.1, start_grace=2.0, max_action=90, settle=0.7, takeover=2.0, weigh=1.5, reset=3.2, permit=None):
        """permit() is asked just before every move, and returns a reason to refuse it, or None."""
        self.permit = permit or (lambda: None)
        self.robot, self.log = robot, log
        self.poll, self.start_grace, self.max_action, self.settle = poll, start_grace, max_action, settle
        self.base, self.torques = "", {}
        self.takeover = takeover  # longer, to catch a slow sway at its turning point
        self.reset = reset  # seconds for its reset move, which took 2.8 twice. Then it walks until it is stopped
        self.weigh = weigh  # seconds of tilt readings behind one answer, because single ones jump
        self.took_over = False  # we changed its mode or paused its behaviour
        self._picture = None  # the last one of its distance sensor, and since when
        self.ready = False  # and it then stood still, so commands are allowed
        self.epoch = 0  # goes up with every stop
        self._lock = threading.RLock()
        self._cancel = threading.Event()
        self._job = None

    def fit(self):
        """Is the dog able to move at all? Only reads."""
        try:  # before sending anything: pausing it would also pause the lie-down it does itself on low battery
            self._check_battery()
            self._check_legs()
        except Refused as exc:
            self.log(f"{exc}. I left the dog alone.")
            return False
        if not self.robot.upright():
            self.log("The dog is not upright. " + HELP)
            return False
        return True

    def rest(self):
        """How the dog rests now, for a later resume(). None if it is not ours or not at rest in a pose we know."""
        if not (self.ready and self._settled(timeout=5) and self.robot.upright()):
            return None
        now = self._stance()
        return now if now and identify(now["pose"]) else None

    def resume(self, left):
        """Go on after our last session, which left the dog sitting or lying as rest() said.

        Sends nothing, because taking over again could set off the robot's own reset. Returns False if the dog is
        not exactly as we left it: then its own behaviour may be awake, or someone has moved it. It cannot notice
        a dog that was moved or turned while level, so the caller must look at the dog as well.
        """
        self.ready = False
        self.base, self.torques = self.robot.actions()
        if not self.fit():
            return False
        if changed := self._changed(left):
            self.log(f"The dog is not as we left it ({changed}), so I won't move it. " + HELP)
            return False
        self.took_over = self.ready = True
        return True

    def _changed(self, left):
        """What is different from rest()'s answer, or None."""
        if not self._settled(quiet=self.takeover) or not (now := self._stance()):
            return "it does not keep still"
        if identify(left.get("pose") or {}) is None or moved(left["pose"], now["pose"]):
            return "its pose"
        if not left.get("gravity"):
            return "its tilt was not noted"
        if (tilted := _between(left["gravity"], now["gravity"])) > MAX_TILTED:
            return f"it leans {tilted:.0f} degrees differently"
        return next((f"its {name} mode" for name in ("robot", "motor") if left.get(name) != now[name]), None)

    def _stance(self):
        """Measure for a moment how it rests. None if it moved meanwhile."""
        felt, pose, end = [], self.robot.pose(), time.monotonic() + self.weigh
        while time.monotonic() < end or len(felt) < 5:
            felt.append(self.robot.gravity())
            if self.robot.playing() or moved(pose, self.robot.pose()):
                return None
            time.sleep(self.poll)
        return {"pose": pose, "gravity": [median(axis) for axis in zip(*felt)], "robot": self.robot.mode(), "motor": self.robot.motor_mode()}

    def prepare(self):
        """Take over from the robot's own behaviour. Returns False, having sent nothing, if it can't."""
        self.ready = False
        self.base, self.torques = self.robot.actions()
        if not self.fit():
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
        deadline, since, still, missed = time.monotonic() + timeout, None, None, 0
        while time.monotonic() < deadline and not (cancel and cancel.is_set()):
            now = time.monotonic()
            try:
                playing, pose = self.robot.playing(), self.robot.pose()
                missed = 0
            except Unreachable:  # its Wi-Fi can go quiet for about 4 s
                missed, still = missed + 1, None  # it may have moved unseen, so start again
                if missed >= MAX_MISSED:
                    raise
                deadline = max(deadline, time.monotonic() + quiet + 2)
                continue
            if playing or still is None or moved(still, pose):
                since, still = now, pose
            elif now - since >= quiet:
                return True
            time.sleep(self.poll)
        return False

    @property
    def busy(self):
        return self._job is not None and self._job.thread.is_alive()

    def submit(self, commands, epoch=None):
        """Start commands if the dog is free. Returns True if started.

        Pass the epoch from when the user spoke, so a stop since then wins.
        """
        return isinstance(self._start(commands, epoch), _Job)

    def run(self, commands, epoch=None, expected=None):
        """Like submit, but wait for the end and return a Result.

        Pass the posture the user approved the move from, to refuse if the dog has left it since.
        """
        job = self._start(commands, epoch, expected)
        if isinstance(job, Result):
            return job
        job.thread.join()
        return job.result

    def _start(self, commands, epoch, expected=None):
        """The new _Job, or a Result saying why there is none."""
        epoch = self.epoch if epoch is None else epoch
        with self._lock:
            if not self.ready:
                self.log("  I have not taken over the dog, so I won't move it.")
                return Result(REFUSED, "I have not taken over the dog")
            if self.busy:
                self.log("  Still busy, so I ignored that. Press s to stop it.")
                return Result(REFUSED, "Still busy with an earlier command")
            if epoch != self.epoch:
                return Result(REFUSED, "There was a stop after this was asked for")
            self._job = _Job(self._run, commands, expected)
            self._cancel = self._job.cancel
            self._job.thread.start()
            return self._job

    def stop(self):
        """Ask it to stop. True if the robot accepted; it can still move for 2 to 3 seconds."""
        self.epoch += 1
        self._cancel.set()
        ok = self._send_stop()  # at once, without waiting for the lock
        with self._lock:
            self._cancel.set()  # may be a newer command than the one above
            worker = self._job and self._job.thread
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
        """The latest command's Result, or None if it is still going or there was none."""
        if self._job:
            self._job.thread.join(timeout)
            return self._job.result

    def _run(self, commands, job):
        try:
            job.finish(*self._steps(commands, job))
        except RobotError as exc:
            refused = isinstance(exc, Refused)
            job.finish(STOPPED if refused and job.cancel.is_set() else REFUSED if refused else FAILED, str(exc))
            self.log(f"  {exc}. Stopping.")
            self._send_stop()
        except Exception as exc:
            job.finish(FAILED, f"Unexpected error: {exc!r}")
            self._send_stop()
            raise

    def _steps(self, commands, job):
        """Do the commands. Returns the status and reason."""
        self._wait_until_free(job.cancel)
        if job.cancel.is_set():
            return STOPPED,
        posture = identify(self.robot.pose())
        if posture is None:
            reason = "The dog is not in a pose I know, so I won't move it. " + HELP
            self.log("  " + reason)
            return REFUSED, reason
        if job.expected is not None and posture != job.expected:
            reason = f"The dog changed from {job.expected} to {posture} by itself, so I won't move it"
            self.log("  " + reason)
            return REFUSED, reason
        if isinstance(commands, Walk):
            return self._walk(commands, posture, job.cancel)
        steps = plan(commands, posture)
        if not steps:
            self.log("  Already there.")
            return DONE, "Already there"
        for step in steps:
            if self._step(*step, job.cancel):
                job.completed.append(step[0])
            if job.cancel.is_set():
                return STOPPED,
        return DONE,

    def _wait_until_free(self, cancel):
        if not self._settled(cancel=cancel) and not cancel.is_set():
            raise Refused("The dog is still doing something else")

    # Anything unreadable, missing or not a number refuses the move.
    def _check_battery(self):
        """Not a substitute for unplugging it: at full charge the current can be near 0, which looks unplugged."""
        try:
            charge, charging = self.robot.battery()
            enough = charge >= MIN_CHARGE
        except (RobotError, KeyError, TypeError) as exc:
            raise Refused(f"Could not read the battery, so I won't move it ({exc})") from exc
        if charging:
            raise Refused("The dog is charging. Unplug it before it moves")
        if not enough:
            raise Refused(f"Battery is at {charge:.0%} and needs {MIN_CHARGE:.0%} to move" + self._rest())

    def _check_legs(self):
        try:
            temps = self.robot.temperatures()
            hot = [f"{leg} {temps[leg]} °C" for leg in LEG_SENSORS if not temps[leg] < MAX_LEG_TEMP]
        except (RobotError, KeyError, TypeError) as exc:
            raise Refused(f"Could not read every leg temperature, so I won't move it ({exc})") from exc
        if hot:
            raise Refused(f"Too hot to move, the limit is {MAX_LEG_TEMP} °C: {', '.join(hot)}" + self._rest())

    def _rest(self):
        """What to do about a tired dog. Once we have taken over, it won't lie down by itself."""
        return ". Support the dog and switch it off, because its own behaviour is paused" if self.took_over else ""

    def _step(self, name, before, after, cancel):
        """Play one move. True if it finished, False if stopped."""
        if name not in self.torques:
            raise Refused(f"The robot has no action called {name}")
        if not self._may_start(name, before, cancel):
            return False
        self.robot.play(f"{self.base}/{name}", self.torques[name] or DEFAULT_TORQUE)
        if not self._finished(name, cancel):
            return False
        if self._fell():
            raise RobotError("The dog fell over")
        if not matches(self.robot.pose(), after):
            raise RobotError(f"{name} did not end in the {after} pose")
        return True

    def _may_start(self, name, before, cancel):
        """Every check before a move. True to go, False if stopped, and raises Refused if a check says no."""
        self._wait_until_free(cancel)
        if not cancel.is_set():
            self._check_battery()
        if not cancel.is_set():
            self._check_legs()
        if cancel.is_set():
            return False
        if not self.robot.upright():
            raise Refused("The dog is not upright")
        if not matches(self.robot.pose(), before):
            raise Refused(f"Refused {name}: it starts from the {before} pose and the dog is not in it")
        if problem := self.permit():
            raise Refused(problem)
        return not cancel.is_set()

    def _look_ahead(self, walk):
        """As _in_the_way, from a new picture."""
        began = time.monotonic()
        try:
            rows, age = self.robot.distances(timeout=0.2)
            now = time.monotonic()
            age += (now - began) * 1000
            if not age < OLD:
                return f"its distance sensor shows an old picture, {age:.0f} ms", 0
            if self._picture is None or rows != self._picture[0]:  # its age is only that of the message
                self._picture = rows, now
            why, lasting = _in_the_way(rows, walk.clear, walk.close)
            if not why and now - self._picture[1] > STUCK:
                return "its distance sensor keeps showing the same picture", 0
            return why, lasting
        except (RobotError, KeyError, TypeError, ValueError) as exc:
            return f"its distance sensor does not answer ({exc})", 0

    def _check_ahead(self, walk):
        """Refuse a walk forwards or a turn unless there is room for it."""
        if walk.clear:
            looks, self._picture = [], None
            for _ in range(7):  # longer than STUCK
                looks.append(self._look_ahead(walk))
                time.sleep(0.1)
            sure = [why for why, lasting in looks if why and not lasting]
            unsure = [why for why, lasting in looks if why and lasting]
            if sure or len(unsure) >= 3:
                raise Refused(f"I won't {walk.name}: " + (sure or unsure)[0])

    def _walk(self, walk, posture, cancel):
        if posture != STAND or not 0 < walk.seconds <= walk.most:
            return REFUSED, f"I only {walk.name} from standing, for up to {walk.most} s"
        if not self._may_start("a walk", STAND, cancel):
            return STOPPED,
        self._check_ahead(walk)
        reason = ""
        try:
            self.robot.set_mode("ground")
            if not self._may_start("a walk", STAND, cancel):  # the mode change may have moved it
                return STOPPED,
            if not self.robot.walking_ready():
                self.log("  Its motors are not in walking mode, so it plays its reset move first.")
                self.robot.walk("backward", WALK_SPEED)  # never forwards: nobody looks ahead meanwhile
                cancel.wait(self.reset)  # not sooner: a stop would interrupt it
                self.robot.stop()
                if not self._may_start("a walk", STAND, cancel):
                    return STOPPED,
                if not self.robot.walking_ready():
                    raise Refused("Its motors did not change to walking mode")
            self._check_ahead(walk)  # again, because the reset takes seconds
            reason = self._guarded(walk, cancel)
        finally:
            self._end_walk()
        if cancel.is_set():
            return STOPPED,
        if self._fell():
            raise RobotError("The dog fell over")
        if not self._settled() or not matches(self.robot.pose(), STAND):
            raise RobotError("The walk did not end in the stand pose")
        return (FAILED, reason + ", so I ended the walk") if reason else (DONE,)

    def _guarded(self, walk, cancel):
        """_keep_walking, and a second thread that stops the dog if an answer hangs. It would not stop by itself: on
        2027-01-01 it walked on for 1.3 s after a single command, until gait/stop."""
        self._round, self._hung, over = time.monotonic(), False, threading.Event()

        def guard():
            while not over.wait(0.05):
                if self._hung or time.monotonic() - self._round > HANGS:
                    self._hung = True  # and no walk command is sent any more
                    try:
                        self.robot.stop()
                    except RobotError:
                        pass  # again in a moment
        thread = threading.Thread(target=guard, daemon=True)
        thread.start()
        try:
            return self._keep_walking(walk, cancel)
        finally:
            over.set()
            thread.join(1)

    def _keep_walking(self, walk, cancel):
        """Walk for this long once the legs move. Returns why it ended early, or ""."""
        faced = self.robot.attitude()[1]
        if isinstance(walk, Turn) and faced is None:
            return "Its sense of direction does not answer"
        still, began, moving, sent, tipped = self.robot.pose(), time.monotonic(), None, 0, 0
        doubt = None  # since when it has seen something that must last to count
        while not cancel.is_set():
            self._round = now = time.monotonic()
            if self._hung:
                return "An answer took too long"
            late = now - began >= walk.seconds + walk.late
            if moving and (now - moving >= walk.seconds or late):
                return ""
            if not moving and (now - began >= WALK_START or late):
                return "The dog took the command but its legs did not move"
            if walk.clear:
                problem, lasting = self._look_ahead(walk)
                doubt = (doubt or time.monotonic()) if problem else None
                if problem and time.monotonic() - doubt >= lasting:
                    return problem
            if now - sent >= WALK_RESEND and not self._hung:
                self.robot.walk(walk.direction, WALK_SPEED)
                sent = now
            gravity, facing = self.robot.attitude()
            tipped = 0 if upright(gravity) else tipped + 1
            if tipped >= 3:
                return "The dog tipped over"
            if isinstance(walk, Turn) and facing is not None and abs(turned(faced, facing)) > MAX_TURN:
                return f"It turned by more than {MAX_TURN} degrees"
            if problem := self.permit():
                return problem
            if not moving and moved(still, self.robot.pose()):
                moving = time.monotonic()
            cancel.wait(0.05)
        return ""

    def _end_walk(self, tries=5):
        for attempt in range(tries):
            try:
                self.robot.stop()
                self.robot.set_mode("desktop")
                return
            except RobotError:
                if attempt == tries - 1:
                    raise

    def _fell(self, checks=5, gap=0.1):
        """Not upright in every check. One bad reading can be just the jolt of landing, as on 2026-12-31."""
        for i in range(checks):
            if i:
                time.sleep(gap)
            if self.robot.upright():
                return False
        return True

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
