"""Download and read the robot's action files. Never plays or uploads anything.

An action is an AVI whose "video" streams are one pixel tall: each frame is a line
of JSON padded with spaces. Format worked out by explorations360:
https://github.com/PHCsubOceana/sirius-dev-kit (docs/PUBLICATION_ACTION_FORMAT_EN.md)

    python3 -m sirius.actionfile fetch     download the actions our program uses
    python3 -m sirius.actionfile show FILE...
    python3 -m sirius.actionfile check     do poses match where one move follows another?
"""
import argparse
import base64
import json
import os
import struct
import sys
from pathlib import Path
from urllib.parse import urlencode

from .commands import COMMANDS, TRANSITIONS
from .poses import flatten
from .robot import DEFAULT_HOST, Robot, RobotError, Unreachable

FOLDER = Path(__file__).resolve().parent.parent / "action_files"  # the vendor's files: not in git


class FormatError(Exception):
    pass


def _chunks(data, start, end):
    """Yield (id, body start, body end), going into lists."""
    while start + 8 <= end:
        name, size = data[start:start + 4], struct.unpack_from("<I", data, start + 4)[0]
        body = start + 8
        if body + size > end:
            raise FormatError("the file is cut short")
        if name == b"LIST":
            yield from _chunks(data, body + 4, body + size)
        else:
            yield name, body, body + size
        start = body + size + (size & 1)


def _kind(frame):
    """Tell a track by its contents: the stream number means nothing."""
    if len(frame) > 12 and frame[0] >> 6 == 2 and frame[1] & 0x7F in (0, 8):
        return "audio"
    try:
        keys = set(json.loads(frame))
    except (ValueError, TypeError):
        return None
    if keys & {"FootPoint", "Body"}:
        return "motion"
    if keys & {"head_led", "body_led"}:
        return "led"
    return "eyes" if any(k.startswith("eye_") for k in keys) else None


def decode(data):
    """Return {track: {"fps": number, "frames": list}}. Audio frames stay as bytes."""
    if data[:4] != b"RIFF" or data[8:12] != b"AVI ":
        raise FormatError("not an AVI file")
    rates, streams = [], {}
    end = 8 + struct.unpack_from("<I", data, 4)[0]
    if end > len(data):
        raise FormatError("the file is cut short")
    for name, start, stop in _chunks(data, 12, end):
        if name == b"strh":
            scale, rate = struct.unpack_from("<II", data, start + 20)
            rates.append(rate / scale if scale else 0)
        elif name[:2].isdigit() and name[2:] in (b"dc", b"db"):
            streams.setdefault(int(name[:2]), []).append(data[start:stop])
    tracks = {}
    for number, frames in sorted(streams.items()):
        kind = next((k for k in map(_kind, frames) if k), None) or f"unknown {number}"
        if kind in tracks:
            raise FormatError(f"two {kind} tracks")
        if kind in ("motion", "led", "eyes"):
            try:
                # Some frames are blank, meaning no change.
                frames = [json.loads(f) if f.strip(b" \0") else None for f in frames]
            except ValueError as exc:
                raise FormatError(f"bad JSON in the {kind} track: {exc}") from exc
        tracks[kind] = {"fps": rates[number] if number < len(rates) else 0, "frames": frames}
    if not tracks:
        raise FormatError("no tracks")
    return tracks


def pose(frame):
    """One motion frame as {name: number}."""
    return flatten(frame.get("Body", {}), frame.get("FootPoint", {}), frame.get("Head"))


def poses(tracks):
    if "motion" not in tracks:
        raise FormatError("no motion track")
    return [pose(f) for f in tracks["motion"]["frames"] if f]


def used_actions():
    return sorted({*TRANSITIONS.values(), *(c.action for c in COMMANDS if c.action)})


def _find_file(value):
    """The base64 field in a download reply, whatever it is called."""
    if isinstance(value, dict):
        value = list(value.values())
    if isinstance(value, list):
        return next((found for v in value if (found := _find_file(v))), None)
    if isinstance(value, str) and value.startswith("UklGR"):  # "RIFF" in base64
        return base64.b64decode(value)
    return None


def download(robot, name):
    """Fetch one action file. Only sends a GET. The robot wants a bare name, not a path."""
    found = _find_file(robot._call("GET", "action-file/download?" + urlencode({"filename": name})))
    if not found:
        raise RobotError(f"no file in the reply for {name}")
    return found


def fetch(robot, folder=FOLDER, names=None):
    _, torques = robot.actions()
    folder.mkdir(exist_ok=True)
    failed = 0
    for name in names or used_actions():
        target = folder / name
        if target.exists():
            print(f"have   {name}")
            continue
        try:
            if name not in torques:
                raise RobotError("the robot does not list it")
            data = download(robot, name)
            decode(data)
        except Unreachable:
            raise
        except (RobotError, FormatError) as exc:
            failed += 1
            print(f"FAILED {name}: {exc}")
            continue
        target.write_bytes(data)
        print(f"saved  {name}  {len(data):,} bytes")
    return failed


def show(path):
    tracks = decode(Path(path).read_bytes())
    print(Path(path).name)
    for kind, track in tracks.items():
        print(f"  {kind:7} {len(track['frames'])} frames at {track['fps']:g} per second")
    frames = poses(tracks)
    print(f"  {'':22}{'start':>9}{'end':>9}{'lowest':>9}{'highest':>9}{'max step':>9}")
    for key in frames[0]:
        values = [f[key] for f in frames if key in f]
        step = max((abs(b - a) for a, b in zip(values, values[1:])), default=0)
        print(f"  {key:22}{values[0]:9.2f}{values[-1]:9.2f}{min(values):9.2f}{max(values):9.2f}{step:9.2f}")


def meetings(folder=FOLDER):
    """{posture: [(label, pose)]} for every point where a move begins or ends in it."""
    result = {}

    def add(posture, label, name, index):
        path = folder / name
        if path.exists():
            result.setdefault(posture, []).append((label, poses(decode(path.read_bytes()))[index]))
    for (before, after), name in TRANSITIONS.items():
        add(before, f"start of {before} to {after}", name, 0)
        add(after, f"end of {before} to {after}", name, -1)
    for command in COMMANDS:
        if command.action:
            add(command.posture, f"start of {command.name}", command.action, 0)
            add(command.posture, f"end of {command.name}", command.action, -1)
    return result


def gap(a, b):
    """The biggest difference between two poses, as (size, name)."""
    return max(((abs(a[k] - b[k]), k) for k in a.keys() & b.keys()), default=(0, "nothing"))


def check(folder=FOLDER):
    missing = [n for n in used_actions() if not (folder / n).exists()]
    if missing:
        print(f"Missing {len(missing)} of {len(used_actions())} files. Run fetch first.")
    for posture, points in meetings(folder).items():
        ends = [p for p in points if p[0].startswith("end")]
        starts = [p for p in points if p[0].startswith("start")]
        pairs = sorted(((*gap(a, b), x, y) for x, a in ends for y, b in starts), reverse=True)
        print(f"\n{posture}: {len(pairs)} ways one move can follow another. Biggest jumps:")
        for size, key, x, y in pairs[:5]:
            print(f"  {size:8.2f}  {key:20} {x} -> {y}")
    return len(missing)


def main():
    parser = argparse.ArgumentParser(prog="sirius.actionfile", description="Read the robot's action files. Moves nothing.")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("fetch")
    p.add_argument("--host", default=os.environ.get("SIRIUS_HOST", DEFAULT_HOST))
    p.add_argument("--interface")
    sub.add_parser("show").add_argument("files", nargs="+")
    sub.add_parser("check")
    args = parser.parse_args()
    try:
        if args.command == "fetch":
            return fetch(Robot(args.host, interface=args.interface, timeout=20)) and 1
        if args.command == "check":
            return check() and 1
        for path in args.files:
            show(path)
    except (RobotError, FormatError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
