"""Runs ON THE DOG: does the moves and every check beside the dog's own API.

    python3 -m onboard.helper --serve PATH    wait at a private socket, as the boot service does
    python3 -m onboard.helper                 one session over its own input and output

Messages are one JSON object a line. It opens no network port: the Mac reaches the socket through
an SSH login (onboard/bridge.py). With nobody connected it asks the robot nothing and moves nothing,
and each connection has to take over the dog again. If the last one left the dog sitting or lying, the next
may go on from there, but only if it asks for that and nothing has changed since (Helper._take_over). Standard library only, Python 3.10.

In:  {"beat": n, "at": t}   several times a second, t from the sender's clock
     {"id": n, "at": t, "do": "prepare", "resume": true or false}
     {"id": n, "at": t, "do": "run", "command": name, "expected": posture}
     {"id": n, "at": t, "do": "walk_" and "backward", "forward", "turn-left" or "turn-right", "seconds": s}
                            short; it ends early if the Mac goes quiet or, except backwards, if something is in the way
     {"stop": true}         always obeyed, however late
Out: {"state": {...}}   {"log": text}   {"id": n, "status": ..., "reason": ..., "completed": [...]}
"""
import argparse
import json
import os
import queue
import socket
import sys
import threading
import time
from pathlib import Path

from sirius.commands import COMMANDS
from sirius.controller import DONE, FAILED, REFUSED, STANDING_HEIGHT, Controller, Result, TurnLeft, TurnRight, WalkBack, WalkForward
from sirius.joints import name
from sirius.poses import identify
from sirius.robot import Robot, RobotError, upright

from .joints import ask
from .quiet import find

QUIET = 1.0  # seconds without a fresh beat before new moves are refused
SILENT = 10.0  # seconds without any message before a dead connection is dropped
SLOW = 0.5  # seconds for an answer from the distance sensor, before we stop asking for it
LATE = 1.0  # commands that took this much longer than usual to arrive are refused
WALKS = {"walk_" + walk.direction: walk for walk in (WalkBack, WalkForward, TurnLeft, TurnRight)}
BY_NAME = {c.name: c for c in COMMANDS}
BEHAVIOUR = "/robot_behavior_controller_node"
JOINTS = Path("/run/sirius-joints/now.json")  # written by onboard/joints.py
FRESH = 0.5  # seconds a joint reading may be old


def behaviour():
    """Which run of the vendor's behaviour program this is, or None. A new one would not be paused any more."""
    try:
        pid, = find(BEHAVIOUR)
        return f"{pid} {Path(f'/proc/{pid}/stat').read_text().rsplit(')', 1)[1].split()[19]}"  # when it started
    except (ValueError, OSError, IndexError):
        return None


class Helper:
    def __init__(self, robot, source, sink, left=None, behaviour=behaviour, **timing):
        """left: a file to remember in how a session left the dog."""
        self.left, self.behaviour = left and Path(left), behaviour
        self.going_on = None  # the note we went on from, until the first move
        self.distances = None, None  # and their age in ms
        self.joints = JOINTS
        self.robot, self.source, self.sink = robot, source, sink
        self.out, self.jobs = queue.Queue(200), queue.Queue()
        self.finished = 0  # moves done, so the Mac can tell a new pose from an old one
        self.fastest, self.fresh_at, self.beat, self.ended = None, None, None, threading.Event()
        self.controller = Controller(robot, log=lambda text: self.send({"log": text.strip()}), permit=self.link_problem, **timing)

    def send(self, message, optional=False):
        """Never waits for the network. A full queue means nobody is listening."""
        if optional and self.out.qsize() > 5:
            return
        try:
            self.out.put_nowait(message)
        except queue.Full:
            pass

    def link_problem(self):
        """Why no new move may start, or None. Asked just before every single move."""
        if self.ended.is_set():
            return "The connection to the Mac has ended"
        if self.fresh_at is None or time.monotonic() - self.fresh_at > QUIET:
            return "The Mac has gone quiet"
        return None

    def lateness(self, sent_at):
        """How much longer than the fastest message so far this one took. Needs no matching clocks."""
        took = time.monotonic() - sent_at
        self.fastest = took if self.fastest is None else min(self.fastest, took)
        return took - self.fastest

    def _write(self):
        while (message := self.out.get()) is not None:
            try:
                self.sink.write(json.dumps(message) + "\n")
                self.sink.flush()
            except (OSError, ValueError):
                self.ended.set()
                return

    def _measured(self):
        """The measured joints and the pose they show, or None and None. Only for the record."""
        ask(self.joints.with_name("wish"))
        try:
            data = json.loads(self.joints.read_text())
            joints = data["joints"] if time.monotonic() - data["at"] < FRESH else None
            return {"joints": joints, "joints_named": name(joints)}
        except (OSError, ValueError, KeyError, TypeError):
            return {"joints": None, "joints_named": None}

    def _watch(self):
        battery, asked = None, 0
        while not self.ended.wait(0.2):
            state = {"beat": self.beat, "finished": self.finished, **dict(zip(("distances", "distances_age"), self.distances)), **self._measured()}  # before reading the pose
            try:
                pose = self.robot.pose()
                gravity, heading = self.robot.attitude()
                state |= {"pose": pose, "named": identify(pose), "playing": self.robot.playing(), "upright": upright(gravity),
                          "gravity": gravity, "heading": heading}
                if time.monotonic() - asked > 2:
                    charge, current = self.robot.power()
                    battery, asked = {"charge": charge, "current": current, "hottest": max(self.robot.temperatures().values())}, time.monotonic()
                state |= battery or {}
            except (RobotError, KeyError, TypeError, ValueError) as exc:
                state["error"] = str(exc)
            self.send({"state": state}, optional=True)

    def _feel(self):
        """The distance sensor, only for the record. Apart from the rest, so that a slow answer delays nothing."""
        began = time.monotonic()
        while time.monotonic() - began < SLOW and not self.ended.wait(0.2):
            began = time.monotonic()
            try:
                self.distances = self.robot.distances()
            except (RobotError, KeyError, TypeError, ValueError):
                break
        self.distances = None, None  # not asked again in this session

    def _work(self):
        while (job := self.jobs.get()) is not None:
            message, epoch = job
            try:
                result = self._do(message, epoch)
            except (RobotError, KeyError, TypeError) as exc:
                result = Result(FAILED, str(exc))
            self.finished += 1
            if result.completed or result.status not in (DONE, REFUSED):
                self.going_on = None  # it moved, or may have
            self.send({"id": message.get("id"), "status": result.status, "reason": result.reason,
                       "completed": list(result.completed), "finished": self.finished})

    def _do(self, message, epoch):
        if problem := self.link_problem():
            return Result(REFUSED, problem)
        if message.get("do") == "prepare":
            return Result(DONE) if self._take_over(message.get("resume") is True) else Result(REFUSED, "I could not take over the dog")
        if walk := WALKS.get(message.get("do")):
            walking = self.left and self.left.with_name("walking")  # for ExecStopPost in sirius-helper.service
            if walking:
                walking.touch()
            try:
                return self.controller.run(walk(float(message["seconds"])), epoch, "stand")
            finally:
                if walking:
                    walking.unlink(missing_ok=True)
        command = BY_NAME.get(message.get("command"))
        if message.get("do") != "run" or command is None or not message.get("expected"):
            return Result(REFUSED, "I don't know that request")
        return self.controller.run([command], epoch, message["expected"])

    def _take_over(self, resume):
        low = self.robot.pose()["body tran_z"] < STANDING_HEIGHT
        if not low:
            self._forget()
        if not (low and resume and self.left):
            ready = self.controller.prepare()  # refuses a low dog, having sent nothing
            if ready:
                self._forget()
            return ready
        if not self.controller.fit():
            return False
        try:
            left = json.loads(self.left.read_text())
        except (OSError, ValueError):
            left = None
        self._forget()  # one try: if the dog has changed, its own behaviour may be awake
        if left and left["behaviour"] and left["behaviour"] == self.behaviour():
            ready = self.controller.resume(left)
            self.going_on = left if ready else None
            return ready
        return self.controller.prepare()  # refuses, and says why

    def _forget(self):
        if self.left:
            self.left.unlink(missing_ok=True)

    def _remember(self):
        """If this session had the dog and it rests in a pose we know, let the next one go on from there."""
        try:
            if self.going_on:  # nothing moved: keep what we compared with, so that small changes can't add up
                self.left.write_text(json.dumps(self.going_on))
            elif self.left and (rest := self.controller.rest()):
                self.left.write_text(json.dumps({**rest, "behaviour": self.behaviour()}))
        except (RobotError, OSError, KeyError, TypeError) as exc:
            print(f"could not remember the pose: {exc!r}", file=sys.stderr, flush=True)

    def _hear(self, message):
        if message.get("stop"):
            self.jobs_cleared()
            threading.Thread(target=self.controller.stop, daemon=True).start()
            return
        late = self.lateness(message["at"])
        if "beat" in message:
            self.beat = message["beat"]
            if late < LATE:
                self.fresh_at = time.monotonic()
        elif late > LATE:
            self.send({"id": message.get("id"), "status": REFUSED, "reason": f"That arrived {late:.1f} s late", "completed": []})
        else:
            self.jobs.put((message, self.controller.epoch))

    def jobs_cleared(self):
        while True:
            try:
                message, _ = self.jobs.get_nowait()
            except queue.Empty:
                return
            self.send({"id": message.get("id"), "status": REFUSED, "reason": "There was a stop", "completed": []})

    def run(self):
        writer, worker = threading.Thread(target=self._write, daemon=True), threading.Thread(target=self._work, daemon=True)
        watcher, feeler = threading.Thread(target=self._watch, daemon=True), threading.Thread(target=self._feel, daemon=True)
        for thread in (writer, worker, watcher, feeler):
            thread.start()
        self.send({"log": "helper ready"})
        try:
            for line in self.source:
                try:
                    self._hear(json.loads(line))
                except (ValueError, KeyError, TypeError, AttributeError) as exc:
                    self.send({"log": f"ignored a bad line: {exc!r}"})
        except OSError:  # dropped, or silent for too long
            pass
        # The Mac is gone. A move already playing is short and safer to finish; nothing new starts.
        self.ended.set()
        self.jobs_cleared()
        self.jobs.put(None)
        worker.join(100)
        self._remember()
        self.out.put(None) if not self.out.full() else None
        writer.join(2)


def serve(path, port, sessions=None):
    """One connection at a time, for ever. Only this user and root can open the socket."""
    if os.path.exists(path):
        os.unlink(path)
    with socket.socket(socket.AF_UNIX) as server:
        old = os.umask(0o177)
        try:
            server.bind(path)
        finally:
            os.umask(old)
        server.listen(1)
        print("waiting for the Mac", flush=True)
        while sessions is None or sessions > 0:
            connection, _ = server.accept()
            print("connected", flush=True)
            connection.settimeout(SILENT)
            with connection, connection.makefile("r") as source:
                sink = connection.makefile("w")
                try:
                    Helper(Robot("127.0.0.1", port), source, sink, Path(path).with_name("left.json")).run()
                finally:
                    try:
                        sink.close()  # or every session would leave a file open
                    except OSError:
                        pass
            print("disconnected", flush=True)
            sessions = sessions and sessions - 1


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--serve", metavar="PATH")
    parser.add_argument("--port", type=int, default=8088)
    args = parser.parse_args()
    if args.serve:
        serve(args.serve, args.port)
    else:
        Helper(Robot("127.0.0.1", args.port), sys.stdin, sys.stdout).run()


if __name__ == "__main__":
    main()
