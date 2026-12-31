"""Watch the dog. Never moves it, and sends it nothing except with record --dog-camera.

    .venv/bin/python -m vision photo            take one picture
    .venv/bin/python -m vision background       save the empty mat, first
    .venv/bin/python -m vision watch            follow and record the dog; q to quit
    .venv/bin/python -m vision record           webcam with sound; --dog-camera, --dog-readings
    .venv/bin/python -m vision combine FOLDER   both videos side by side
    .venv/bin/python -m vision sheet            printed markers, only for checking accuracy
    .venv/bin/python -m vision markers          live view with them; press r when it stands
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

import cv2
import numpy as np

from sirius.robot import DEFAULT_HOST, Robot, RobotError
from sirius.speech import SpeechError

from .camera import Camera, CameraError
from .markers import BODY, FLOOR, find, measure, picture
from .outline import MOVED, Finder, Motion
from .pose import Pose
from .record import DOG_DELAY, combine, dog_source, play, record, webcam_source
from .rings import find_rings
from .states import Watcher

FOLDER = Path(__file__).resolve().parent.parent / "recordings"  # not in git
EMPTY = FOLDER / "empty_mat.png"


def sheet(args):
    """One US Letter page at 300 dots an inch, with both markers at their true size."""
    dots = 300 / 25.4
    page = np.full((3300, 2550), 255, np.uint8)
    side = round(args.marker_mm * dots)
    for marker, name, top in ((BODY, "1 BODY: left side of the dog, this way up", 300), (FLOOR, "0 FLOOR: standing on the floor, this way up", 1700)):
        art = picture(marker, side)
        left = (page.shape[1] - art.shape[1]) // 2
        page[top:top + art.shape[0], left:left + art.shape[1]] = art
        cv2.rectangle(page, (left, top), (left + art.shape[1], top + art.shape[0]), 190, 2)  # cut here
        cv2.putText(page, name, (300, top - 50), cv2.FONT_HERSHEY_SIMPLEX, 1.8, 0, 4)
    cv2.putText(page, f"Print at 100%. Each black square must measure {args.marker_mm:g} mm.", (300, 3150), cv2.FONT_HERSHEY_SIMPLEX, 1.5, 0, 3)
    FOLDER.mkdir(exist_ok=True)
    path = FOLDER / "markers.png"
    cv2.imwrite(str(path), page)
    subprocess.run(["sips", "-s", "dpiWidth", "300", "-s", "dpiHeight", "300", str(path)], check=True, capture_output=True)
    print(f"{path}\nPrint at 100%, cut along the grey lines, and keep the white border.")


def photo(args):
    camera = Camera.webcam(args.camera)
    try:
        seen, frame = camera.next()
        ready = seen + 1.5  # the first pictures are nearly black
        while seen < ready:
            seen, frame = camera.next(seen)
        FOLDER.mkdir(exist_ok=True)
        path = FOLDER / time.strftime("photo_%Y%m%d_%H%M%S.jpg")
        cv2.imwrite(str(path), frame)
        print(path, "markers seen:", sorted(find(frame)))
    finally:
        camera.close()


def markers(args):
    camera = Camera.webcam(args.camera)
    FOLDER.mkdir(exist_ok=True)
    stem = FOLDER / time.strftime("watch_%Y%m%d_%H%M%S")
    video = cv2.VideoWriter(f"{stem}.mp4", cv2.VideoWriter_fourcc(*"mp4v"), 30, camera.size) if args.record else None
    watcher, seen, frames, start, last = None, 0, 0, time.monotonic(), None
    try:
        with open(f"{stem}.jsonl", "w") as log:
            while got := camera.next(seen):
                seen, frame = got
                frames += 1
                found = find(frame)
                sight = measure(found, args.marker_mm)
                state = watcher.update(seen, sight) if watcher else "press r while it stands"
                log.write(json.dumps({"t": round(seen - start, 3), "wall": round(time.time(), 3), "state": state if watcher else None,
                                      "sight": vars(sight) if sight else None}) + "\n")
                if state != last:
                    print(f"{seen - start:7.2f}s  {state}", flush=True)
                    last = state
                if video:
                    video.write(frame)
                view = frame.copy()
                for corners in found.values():
                    cv2.polylines(view, [corners.astype(int)], True, (0, 255, 0), 3)
                text = f"{state}  " + (f"{sight.height:.0f} mm  {sight.tilt:+.0f} deg" if sight else "markers not seen")
                cv2.putText(view, text, (20, 45), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (0, 0, 255), 3)
                cv2.imshow("dog", view)
                key = cv2.waitKey(1) & 0xFF
                if key == ord("q"):
                    break
                if key == ord("r"):
                    if sight:
                        watcher = Watcher(sight.height)
                        print(f"standing height set to {sight.height:.0f} mm")
                    else:
                        print("Both markers must be visible first.")
    finally:
        camera.close()
        if video:
            video.release()
        cv2.destroyAllWindows()
        took = time.monotonic() - start
        print(f"{frames} frames handled of {camera.count}, {frames / took:.0f} a second. Log: {stem}.jsonl")


def background(args):
    """Save a picture of the empty mat, averaged over a second to remove grain."""
    camera = Camera.webcam(args.camera)
    try:
        seen, frame = camera.next()
        ready, total, count = seen + 1.5, np.zeros(frame.shape, np.float64), 0
        while count < 30:
            seen, frame = camera.next(seen)
            if seen >= ready:
                total, count = total + frame, count + 1
    finally:
        camera.close()
    FOLDER.mkdir(exist_ok=True)
    cv2.imwrite(str(EMPTY), (total / count).round().astype(np.uint8))
    print(f"{EMPTY}\nDon't touch the camera, the background or the lights now.")


def watch(args):
    """Follow the dog live and write down what is seen."""
    empty = cv2.imread(str(EMPTY))
    if empty is None:
        raise CameraError("no picture of the empty mat. Clear the mat, then run: python -m vision background")
    finder, motion, pose = Finder(empty), Motion(), Pose()
    camera = Camera.webcam(args.camera)
    stem = FOLDER / time.strftime("watch_%Y%m%d_%H%M%S")
    video, seen, frames, last, checked, moved = None, 0, 0, None, 0, False
    try:
        first, _ = camera.next()
        while camera.next(seen)[0] < first + 1.5:  # the first pictures are nearly black
            seen = camera.next(seen)[0]
        start = time.monotonic()
        if not args.no_video:
            video = cv2.VideoWriter(f"{stem}.mp4", cv2.VideoWriter_fourcc(*"mp4v"), 30, camera.size)
        with open(f"{stem}.jsonl", "w") as log:
            while (got := camera.next(seen)) and (not args.seconds or time.monotonic() - start < args.seconds):
                seen, frame = got
                frames += 1
                if seen - checked > 1:
                    checked, moved = seen, finder.camera_moved(frame)
                dog = finder.find(frame)
                rings = find_rings(frame, dog) if dog else None
                moving, posture = motion.update(seen, dog), pose.update(seen, dog)
                state = MOVED if moved else finder.problem or (
                    "no dog seen" if not dog else f"{posture}, " + {True: "moving", False: "still", None: "looking"}[moving])
                log.write(json.dumps({
                    "t": round(seen - start, 3), "wall": round(time.time(), 3), "state": state, "pose": posture,
                    "box": [dog.left, dog.top, dog.width, dog.height] if dog else None, "area": dog.area if dog else None,
                    "front": rings.front if rings else None, "back": rings.back if rings else None,
                    "tilt": round(rings.tilt, 1) if rings else None}) + "\n")
                if state != last:
                    print(f"{seen - start:7.2f}s  {state}", flush=True)
                    last = state
                if video:
                    video.write(frame)
                if not args.no_window:
                    cv2.imshow("dog", drawn(frame, dog, rings, state))
                    if cv2.waitKey(1) & 0xFF == ord("q"):
                        break
        cv2.imwrite(f"{stem}.jpg", drawn(frame, dog, rings, state))
        took = seen - start
        print(f"{frames} frames in {took:.1f} s, {frames / took:.0f} a second. Log and pictures: {stem}.*")
    finally:
        camera.close()
        if video:
            video.release()
        cv2.destroyAllWindows()


def drawn(frame, dog, rings, state):
    view = frame.copy()
    if dog:
        cv2.drawContours(view, dog.contours, -1, (0, 255, 0), 2)
    if rings:
        front, back = (tuple(int(v) for v in p) for p in (rings.front, rings.back))
        cv2.line(view, front, back, (0, 255, 255), 2)
        for p in (front, back):
            cv2.circle(view, p, 24, (255, 0, 255), 2)
    text = state + (f"  tilt {rings.tilt:+.0f}" if rings else "")
    cv2.putText(view, text, (20, 45), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (0, 0, 255), 3)
    return view


def record_all(args):
    robot = Robot(args.host) if args.dog_camera or args.dog_readings else None
    if robot:
        robot.ping()
    source = webcam_source(args.camera, not args.no_sound)
    folder = FOLDER / time.strftime("session_%Y%m%d_%H%M%S")
    print(f"Recording the webcam{'' if args.no_sound else ' and its microphone'}"
          f"{', the dog camera' if args.dog_camera else ''}{', the dog readings' if robot else ''} for {args.seconds:g} s.")
    facts = record(folder, args.seconds, source, robot, dog_source(robot) if args.dog_camera else None,
                   begun=lambda: args.cue and subprocess.Popen(["say", args.cue]), beep=play if args.beep else None)
    print(json.dumps(facts, indent=1), folder, sep="\n")
    if args.dog_camera:
        print(combine(folder))


def main():
    options = argparse.ArgumentParser(add_help=False)
    options.add_argument("--camera", default="C920", help="part of the camera's name")
    options.add_argument("--marker-mm", type=float, default=50, help="side of the black square, measured on the print")
    parser = argparse.ArgumentParser(prog="vision", description="Watch the dog with a camera. Never moves it.")
    sub = parser.add_subparsers(required=True)
    sub.add_parser("sheet", parents=[options]).set_defaults(run=sheet)
    sub.add_parser("photo", parents=[options]).set_defaults(run=photo)
    sub.add_parser("background", parents=[options]).set_defaults(run=background)
    p = sub.add_parser("watch", parents=[options])
    p.add_argument("--seconds", type=float, help="stop after this long")
    p.add_argument("--no-window", action="store_true")
    p.add_argument("--no-video", action="store_true", help="keep only the log and the last picture")
    p.set_defaults(run=watch)
    p = sub.add_parser("markers", parents=[options])
    p.add_argument("--record", action="store_true", help="save the video too")
    p.set_defaults(run=markers)
    p = sub.add_parser("record", parents=[options])
    p.add_argument("--seconds", type=float, default=30)
    p.add_argument("--no-sound", action="store_true")
    p.add_argument("--dog-camera", action="store_true", help="also its own video and readings; turns its vision detection on, then off")
    p.add_argument("--dog-readings", action="store_true", help="also its readings; sends nothing")
    p.add_argument("--host", default=DEFAULT_HOST)
    p.add_argument("--cue", help="words to say out loud once everything is recording")
    p.add_argument("--beep", action="store_true", help="play a beep near the start and the end, to line up sound recordings")
    p.set_defaults(run=record_all)
    p = sub.add_parser("combine")
    p.add_argument("folder", type=Path)
    p.add_argument("--dog-delay", type=float, default=DOG_DELAY, help="seconds the dog's video arrives late")
    p.set_defaults(run=lambda a: print(combine(a.folder, a.dog_delay)))
    args = parser.parse_args()
    try:
        args.run(args)
    except (CameraError, RobotError, SpeechError) as exc:
        sys.exit(f"Error: {exc}")


if __name__ == "__main__":
    main()
