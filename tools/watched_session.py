"""Run commands on the real dog, one at a time, while the camera has to agree with it.

    .venv/bin/python tools/watched_session.py "lie down" stand
    .venv/bin/python tools/watched_session.py --onboard stand     through the helper on the dog

"center" walks the dog backwards in short steps until it is in the middle of the picture. It needs
--onboard, so that the walk is stopped by the dog itself, and the dog facing the left of the picture.

"forward" is one short step forwards, also with --onboard: the dog's distance sensor must see free space, and the
dog itself ends the step if something comes too close. "forward 1" is a step of 1 second, the longest allowed.

"turn left 10" or "turn right 10", also with --onboard, turns on the spot by about so many degrees, at most 30: a short
turn, stand still, measure, correct. The camera knows the dog only from the side, so do not turn it far from there.

--dog-camera, with --onboard, also saves the dog's own video and puts both side by side. No sound.

It can also start with the dog sitting or lying, if our last session through the helper left it like that.

The dog must be on the floor, unplugged, and with a person within reach. MOVES THE DOG.
"""
import json
import subprocess
import sys
import threading
import time
from pathlib import Path
from statistics import median

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cv2

from sirius.commands import STOP, parse
from sirius.controller import DONE, FAILED, REFUSED, Controller, Result, TurnLeft, TurnRight, WalkBack, WalkForward
from sirius.poses import identify
from sirius.robot import Robot, RobotError, turned
from sirius.watched import SEEN_AS, Watched
from vision.__main__ import EMPTY, FOLDER
from vision.camera import CameraError
from vision.eyes import Eyes
from vision.record import combine_watched, film_dog, stop_dog


def wait_for_rest(robot, eyes, timeout=45, steady=0.8, low=4.0):
    """Wait until the dog and the camera agree for a moment: standing, or longer for sitting and lying, because
    its own behaviour stretches and bows. Returns the pose, or None. Whether we may go on from a low one, where
    our last session left it, is for the helper to say."""
    since, last, end = None, None, time.monotonic() + timeout
    while time.monotonic() < end:
        pose, age, problem = eyes.look()
        try:
            named = identify(robot.pose())
        except RobotError:  # a short silence: wait it out
            named = None
        if named and named == (last or named) and pose == SEEN_AS[named] and age < 0.5 and not problem:
            since, last = since or time.monotonic(), named
            if time.monotonic() - since >= (steady if named == "stand" else low):
                return named
        else:
            since = last = None
        time.sleep(0.05)
    return None


def center(session, eyes, say, middle=0.5, near=0.05, most=5):
    """Backwards is to the right in the picture. Stops if a step does not bring it closer."""
    for step in range(most + 1):
        before = eyes.across()
        if before is None:
            return Result(REFUSED, "The camera does not see the dog")
        say(f"  the dog is at {before:.2f} across the picture")
        if before >= middle - near:
            return Result(DONE)
        if step == most:
            break
        result = session.run(WalkBack(0.8 if step == 0 else 1.2))
        if result.status != DONE:
            return result
        after = eyes.across()
        if after is None or after < before + 0.005:
            return Result(FAILED, f"That step went from {before} to {after}, not towards the middle")
    return Result(FAILED, "Still not in the middle after all steps")


def step_length(words):
    """Seconds of a "forward" or "forward 0.8". None for anything else."""
    name, _, seconds = words.partition(" ")
    try:
        seconds = float(seconds or 0.5)
    except ValueError:
        return None
    return seconds if name == "forward" and 0 < seconds <= WalkForward.most else None


def turn_degrees(words):
    """Degrees of a "turn left 10", left is positive. None for anything else."""
    try:
        turn, side, degrees = words.split(" ")
        way, degrees = {"left": 1, "right": -1}[side], float(degrees)
    except (ValueError, KeyError):
        return None
    return way * degrees if turn == "turn" and 0 < degrees <= 30 else None


def facing(dog, looks=5):
    """Its heading at rest, which is steady then. None if it does not know."""
    seen = []
    for _ in range(looks):
        seen.append(dog.state().get("heading"))
        time.sleep(0.1)
    return None if None in seen else seen[0] + median(turned(seen[0], now) for now in seen)


def face(session, dog, say, wanted, near=3, most=5):
    """Turn on the spot by so many degrees, left is positive. Short turns, and a look at its heading after each."""
    start, seconds = facing(dog), 0.5
    if start is None:
        return Result(REFUSED, "The dog does not know which way it faces")
    so_far = 0
    for step in range(most + 1):
        left = wanted - so_far
        say(f"  turned {so_far:+.1f} of {wanted:+.1f} degrees, left is plus")
        if abs(left) <= near:
            return Result(DONE)
        if step == most:
            break
        way = 1 if left > 0 else -1
        result = session.run((TurnLeft if way > 0 else TurnRight)(seconds))
        if result.status != DONE:
            return result
        if (now := facing(dog)) is None:
            return Result(FAILED, "The dog no longer knows which way it faces")
        got = way * (turned(start, now) - so_far)
        so_far += way * got
        if got < -near:
            return Result(FAILED, f"It turned the wrong way, by {-got:.0f} degrees")
        rest = abs(wanted - so_far)
        seconds = max(0.3, min(TurnLeft.most, seconds * (rest / got if got > 1 else 1.5)))
    return Result(FAILED, f"Still {abs(wanted - so_far):.0f} degrees off after {most} turns")


def forward(session, eyes, say, seconds=0.5, room=0.35):
    """One short step to the left in the picture. Refuses if the dog is too near that edge."""
    before = eyes.across()
    if before is None or before < room:
        return Result(REFUSED, "The camera does not see the dog" if before is None else
                      f"The dog is at {before:.2f} across the picture, too far left to walk forwards. Use center first")
    result = session.run(WalkForward(seconds))
    after = eyes.across()
    say(f"  the dog went from {before:.2f} to {after if after is None else format(after, '.2f')} across the picture")
    if result.status == DONE and (after is None or after > before - 0.005):
        return Result(FAILED, "That step did not go forwards")
    return result


def main():
    onboard, both, wanted = "--onboard" in sys.argv, "--dog-camera" in sys.argv, []
    for words in (a for a in sys.argv[1:] if a not in ("--onboard", "--dog-camera")):
        if (words == "center" or step_length(words) or turn_degrees(words)) and onboard:
            wanted.append(words)
            continue
        commands, note = parse(words)
        if commands == STOP or len(commands) != 1:
            sys.exit(f"one command each: {words!r} {note or ''}")
        wanted += commands
    if not wanted or both and not onboard:
        sys.exit(__doc__)
    stem = FOLDER / time.strftime("watched_%Y%m%d_%H%M%S")
    began, events = time.monotonic(), open(f"{stem}_events.jsonl", "w")

    def say(text):
        print(f"{time.monotonic() - began:6.2f}s {text}", flush=True)
        events.write(json.dumps({"wall": round(time.time(), 3), "event": text.strip()}) + "\n")

    robot, watcher, done = Robot(), Robot(), threading.Event()

    def readings():
        with open(f"{stem}_dog.jsonl", "w") as log:
            while not done.wait(0.08):
                try:
                    state = dog.state() if onboard else {"pose": watcher.pose(), "playing": watcher.playing()}
                    state["named"] = identify(state["pose"])
                    log.write(json.dumps({"wall": round(time.time(), 3), **state}) + "\n")
                except (RobotError, KeyError, TypeError) as exc:
                    log.write(json.dumps({"wall": round(time.time(), 3), "error": str(exc)}) + "\n")

    if onboard:
        from onboard.link import connect
        robot = dog = connect(say, quiet=True)  # ask only the helper, not the API over Wi-Fi
    else:
        dog = Controller(robot, log=say)
    eyes = Eyes(cv2.imread(str(EMPTY)), stem)
    reader, status, film, own = threading.Thread(target=readings), 1, None, Path(f"{stem}_dog_camera.mkv")
    reader.start()
    try:
        if onboard:
            charge, hottest = dog.state()["charge"], dog.state()["hottest"]
        else:
            (charge, _), hottest = robot.battery(), max(robot.temperatures().values())
        say(f"battery {charge:.0%}, hottest leg {hottest} °C")
        if not (rest := wait_for_rest(robot, eyes)):
            say("the dog and the camera did not agree on a pose, so I did nothing")
            return 1
        say(f"starting from: {rest}")
        ready = dog.prepare(resume=True) if onboard else dog.prepare()  # the camera has just agreed with the dog
        if both and ready.status == DONE:  # only now: with its own behaviour on, it might react to faces
            film = film_dog(watcher, own)
            say("the dog's camera is recording")
            time.sleep(1.5)
        if ready.status == DONE if onboard else ready:
            session = Watched(dog, eyes.look, say)
            for command in wanted:
                if command == "center":
                    result = center(session, eyes, say)
                elif isinstance(command, str) and turn_degrees(command):
                    result = face(session, dog, say, turn_degrees(command))
                elif isinstance(command, str):
                    result = forward(session, eyes, say, step_length(command))
                else:
                    result = session.run(command)
                status = result.status != DONE
                if status:
                    say(f"ended: {result.reason}")
                    break
        time.sleep(1.5)
        measured = f", its joints say {dog.state().get('joints_named') or 'nothing'}" if onboard else ""
        say(f"end: the dog says {identify(robot.pose())}, the camera says {eyes.look()[0]}{measured}")
    except BaseException as exc:
        say(f"{type(exc).__name__}: {exc}")
        if onboard or dog.took_over:
            dog.stop()
        raise
    finally:
        done.set()
        reader.join()
        if film:
            try:
                stop_dog(watcher, film)
            except RobotError as exc:
                say(f"could not turn the dog's vision detection off again: {exc}")
        eyes.close()
        if onboard:
            dog.close()
        events.close()
        print(f"{stem}.*")
    if film:
        try:
            print(f"side by side: {combine_watched(stem, own)}")
        except (CameraError, OSError, subprocess.CalledProcessError) as exc:
            print(f"no side-by-side video: {exc}")
    return status


if __name__ == "__main__":
    sys.exit(main())
