"""Runs on the Mac: talks to the helper on the dog. Fits where sirius.watched expects a controller."""
import itertools
import json
import threading
import time

from sirius.controller import FAILED, REFUSED, STANDING_HEIGHT, Result, Walk
from sirius.robot import Unreachable


class Client:
    def __init__(self, source, sink, log=print):
        """source: lines from the helper. sink: file to write to."""
        self._source, self._sink, self.log = source, sink, log
        self._ids, self._lock, self._new = itertools.count(1), threading.Lock(), threading.Condition()
        self._results, self._state, self._state_at, self._sent = {}, None, 0, {}
        self._finished = 0  # moves done, as of the last result
        self.epoch, self.trips, self.alive, self._closing = 0, [], True, threading.Event()
        self.robot = self  # so sirius.watched can ask for pose() and ping()
        for target in (self._read, self._beat):
            threading.Thread(target=target, daemon=True).start()

    def _send(self, message):
        try:
            with self._lock:
                self._sink.write(json.dumps({**message, "at": time.monotonic()}) + "\n")
                self._sink.flush()
        except (OSError, ValueError) as exc:
            self._lost()
            raise Unreachable(f"the helper is gone: {exc}") from exc

    def _lost(self):
        with self._new:
            self.alive = False
            self._new.notify_all()

    def _beat(self):
        for n in itertools.count(1):
            if self._closing.wait(0.2):
                return
            self._sent[n] = time.monotonic()
            self._sent.pop(n - 500, None)
            try:
                self._send({"beat": n})
            except Unreachable:
                return

    def _read(self):
        try:
            for line in self._source:
                try:
                    message = json.loads(line)
                except ValueError:
                    self.log(f"  dog: {line.strip()[:200]}")
                    continue
                with self._new:
                    if "state" in message:
                        self._state, self._state_at = message["state"], time.monotonic()
                        if sent := self._sent.get(message["state"].get("beat")):
                            self.trips.append(self._state_at - sent)
                    elif "id" in message:
                        self._results[message["id"]] = message
                    self._new.notify_all()
                if "log" in message:
                    self.log(f"  dog: {message['log']}")
        except (OSError, ValueError):
            pass
        self._lost()

    def _ask(self, timeout, **message):
        number = next(self._ids)
        try:
            self._send({"id": number, **message})
        except Unreachable as exc:
            return Result(FAILED, str(exc))
        with self._new:
            self._new.wait_for(lambda: number in self._results or not self.alive, timeout)
            got = self._results.pop(number, None)
            self._finished = max(self._finished, (got or {}).get("finished", 0))
        if got is None:
            return Result(FAILED, "No answer from the helper, so I don't know what the dog did")
        return Result(got["status"], got["reason"], tuple(got["completed"]))

    def state(self, newest=0.6):
        """The dog's latest state, read after the last move ended. Raises Unreachable if there is none this new."""
        with self._new:
            self._new.wait_for(lambda: not self.alive or (self._state or {}).get("finished", -1) >= self._finished, 2)
            if self._state and self._state.get("finished", -1) < self._finished:
                raise Unreachable("no reading from the dog since its last move")
            age = time.monotonic() - self._state_at
            if not self.alive or self._state is None or age > newest:
                raise Unreachable("nothing new from the helper" + (f" for {age:.1f} s" if self._state else ""))
            if "error" in self._state:
                raise Unreachable(self._state["error"])
            return self._state

    # What sirius.watched uses
    def pose(self):
        return self.state()["pose"]

    def ping(self):
        self.state()

    def prepare(self, resume=False):
        """resume: if the dog sits or lies as our last session left it, go on from there. Only for a program that has
        also looked at the dog, because the dog cannot tell if it was moved or turned while level."""
        try:
            state = self.state()
        except Unreachable as exc:
            return Result(FAILED, str(exc))
        if "gravity" not in state and state["pose"]["body tran_z"] < STANDING_HEIGHT:
            return Result(REFUSED, "The helper on the dog is too old to check how the dog rests. Update it, or restart the dog")
        return self._ask(40, do="prepare", resume=resume)

    def run(self, commands, epoch=None, expected=None):
        if epoch is not None and epoch != self.epoch:
            return Result("refused", "There was a stop after this was asked for")
        if isinstance(commands, Walk):
            return self._ask(60, do="walk_" + commands.direction, seconds=commands.seconds)
        command, = commands
        return self._ask(120, do="run", command=command.name, expected=expected)

    def stop(self):
        """Ask for a stop. True only means it was sent."""
        self.epoch += 1
        try:
            self._send({"stop": True})
            return True
        except Unreachable:
            return False

    def close(self):
        self._closing.set()
        try:
            self._sink.close()
        except OSError:
            pass
