"""Record the dog from outside and from its own side, on one clock.

Each recording is stamped with the Mac's clock as its data arrives. The dog's video arrives
late (network and its own software), which combine() corrects: see DOG_DELAY.
Files in a session folder: webcam.mkv, dog.mkv, readings.jsonl, session.json, combined.mp4.
"""
import array
import json
import math
import subprocess
import threading
import time
import wave

from sirius.robot import RobotError
from sirius.speech import choose_microphone, microphones

from .camera import CameraError, choose

VIDEO_PORT = 8080
DOG_DELAY = 0.16  # seconds its video arrives late: 0.12 to 0.19, from two claps seen by both cameras on 2026-12-31
START_LIMIT = 15  # seconds for every source to deliver its first picture


def webcam_source(name, sound=True):
    """ffmpeg input arguments. Opens nothing."""
    video, _ = choose(name)
    audio = choose_microphone(name, microphones())[0] if sound else ":none"
    return ["-f", "avfoundation", "-framerate", "30", "-video_size", "1280x720", "-i", f"{video}{audio}"]


def dog_source(robot, port=VIDEO_PORT):
    return ["-rw_timeout", "5000000", "-f", "mpjpeg", "-i", f"http://{robot.host}:{port}/video_stream"]


class Recording:
    """One ffmpeg process saving one source. It opens one connection and closes it when stopped."""

    def __init__(self, name, source, path, copy=False):
        self.name, self.path, self.pictures = name, path, 0
        codec = ["-c", "copy"] if copy else ["-c:v", "h264_videotoolbox", "-b:v", "8M", "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le"]
        self._errors = open(path.with_suffix(".log"), "w+")
        self._proc = subprocess.Popen(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-progress", "pipe:1", "-stats_period", "0.2",
             "-use_wallclock_as_timestamps", "1", *source,
             "-copyts", *codec, "-flush_packets", "1", str(path)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self._errors, text=True,
            start_new_session=True)  # so Ctrl-C reaches us first and files are finished properly
        self._thread = threading.Thread(target=self._count, daemon=True)
        self._thread.start()

    def _count(self):
        for line in self._proc.stdout:
            if line.startswith("frame="):
                self.pictures = int(line[6:])

    @property
    def running(self):
        return self._proc.poll() is None

    def problem(self):
        self._errors.seek(0)
        lines = self._errors.read().strip().splitlines()
        return lines[-1] if lines else "it stopped without saying why"

    def stop(self):
        if self.running:
            try:
                self._proc.stdin.write("q")
                self._proc.stdin.flush()
                self._proc.wait(5)
            except (OSError, subprocess.TimeoutExpired):
                self._proc.kill()
                self._proc.wait()
        self._thread.join(2)
        for pipe in (self._proc.stdin, self._proc.stdout, self._errors):
            try:
                pipe.close()
            except OSError:
                pass


class Readings:
    """What the dog says about itself, several times a second. Only reads."""

    def __init__(self, robot, path, every=0.1):
        self.robot, self.count, self.errors, self._every = robot, 0, 0, every
        self._stop, self._file = threading.Event(), open(path, "w")
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self):
        while not self._stop.is_set():
            began = time.time()
            row = {}
            try:
                for key, read in (("pose", self.robot.pose), ("playing", self.robot.playing), ("imu", self.robot.imu)):
                    before = time.time()
                    value = read()
                    row[key] = {"wall": round((before + time.time()) / 2, 4), "value": value}
                self.count += 1
            except (RobotError, KeyError, TypeError) as exc:
                row["error"] = str(exc)
                self.errors += 1
            self._file.write(json.dumps(row) + "\n")
            self._file.flush()
            self._stop.wait(max(0, self._every - (time.time() - began)))

    def stop(self):
        self._stop.set()
        self._thread.join(self.robot.timeout * 3 + 1)
        self._file.close()


def make_beep(path, rate=48000, seconds=0.12):
    """A rising chirp, 1 to 4 kHz with a hard start: easy to find in a recording, unlike a steady tone."""
    count = int(rate * seconds)
    tone = [math.sin(2 * math.pi * (1000 + 1500 * i / count) * i / rate) * min(1, (count - i) / 480) for i in range(count)]
    with wave.open(str(path), "wb") as out:
        out.setparams((1, 2, rate, 0, "NONE", ""))
        out.writeframes(array.array("h", (int(26000 * v) for v in tone)).tobytes())


def play(path):
    subprocess.Popen(["afplay", str(path)])


def record(folder, seconds, webcam, robot=None, dog_video=None, log=print, begun=lambda: None, beep=None):
    """Record until the time is up or Ctrl-C. webcam and dog_video are ffmpeg input arguments.

    With a robot, saves its readings. With dog_video too, turns on its vision detection, which its
    video needs, and turns it off again at the end. Nothing else is sent. Returns the session's facts.
    beep is a function that plays a sound file: called 1 s after the start and 1 s before the end, so
    recordings with sound can be lined up, and checked for drift.
    """
    folder.mkdir(parents=True)
    videos, readings, lost, seeing, facts = [], None, [], False, {}
    try:
        videos.append(Recording("webcam", webcam, folder / "webcam.mkv"))
        if dog_video:
            seeing = True  # before asking: a lost answer may still have switched it on
            robot.set_vision(True)
            videos.append(Recording("dog", dog_video, folder / "dog.mkv", copy=True))
        deadline = time.monotonic() + START_LIMIT
        while not all(v.pictures for v in videos):
            for v in videos:
                if not v.running:
                    raise CameraError(f"{v.name}: {v.problem()}")
            if time.monotonic() > deadline:
                raise CameraError("no picture from: " + ", ".join(v.name for v in videos if not v.pictures))
            time.sleep(0.05)
        if robot:
            readings = Readings(robot, folder / "readings.jsonl")
        facts["all_running"] = time.time()
        log("Recording.")
        begun()
        end = time.monotonic() + seconds
        beeps = [end - seconds + 1, end - 1] if beep else []
        if beep:
            make_beep(folder / "beep.wav")
            facts["beeps_asked"] = []
        while time.monotonic() < end:
            for v in videos:
                if not v.running and v.name not in lost:
                    lost.append(v.name)
                    log(f"LOST the {v.name} video: {v.problem()}. The rest goes on.")
            if beeps and time.monotonic() >= beeps[0]:
                beeps.pop(0)
                facts["beeps_asked"].append(time.time())  # the speaker adds its own delay
                beep(folder / "beep.wav")
            time.sleep(0.02)
    except KeyboardInterrupt:
        log("Stopped early.")
    finally:
        for part in [*videos, *([readings] if readings else [])]:
            part.stop()
        if seeing:
            try:
                robot.set_vision(False)
            except RobotError as exc:
                log(f"Could not turn the dog's vision detection off again: {exc}")
    facts |= {"ended": time.time(), "lost": lost, "pictures": {v.name: v.pictures for v in videos},
              "starts": {v.name: start_of(v.path) for v in videos}}
    if readings:
        facts["readings"] = {"good": readings.count, "failed": readings.errors}
    (folder / "session.json").write_text(json.dumps(facts, indent=1))
    return facts


def film_dog(robot, path):
    """Start saving the dog's own video and wait for its first picture. End it with stop_dog()."""
    robot.set_vision(True)
    film = Recording("dog", dog_source(robot), path, copy=True)
    deadline = time.monotonic() + START_LIMIT
    while not film.pictures:
        if not film.running or time.monotonic() > deadline:
            problem = "no picture came" if film.running else film.problem()
            stop_dog(robot, film)
            raise CameraError(f"the dog's camera: {problem}")
        time.sleep(0.05)
    return film


def stop_dog(robot, film):
    film.stop()
    robot.set_vision(False)


def combine_watched(stem, dog):
    """The same for a film made by vision.eyes: its clock times are in stem.jsonl, one line for each picture."""
    with open(f"{stem}.jsonl") as file:
        times = [json.loads(line)["wall"] for line in file]
    if len(times) < 2:
        raise CameraError("the webcam film is too short")
    stretch = (times[-1] - times[0]) / ((len(times) - 1) / 30)  # it was saved as if there were always 30 a second
    folder = dog.parent / f"{dog.stem}_both"
    folder.mkdir()
    dog.rename(folder / "dog.mkv")
    subprocess.run(["ffmpeg", "-v", "error", "-itsscale", f"{stretch:.6f}", "-i", f"{stem}.mp4", "-c", "copy",
                    "-output_ts_offset", f"{times[0]:.3f}", str(folder / "webcam.mkv")], check=True)
    return combine(folder)


def start_of(path):
    """Clock time of a video's first picture."""
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-read_intervals", "%+#1",
                          "-show_entries", "packet=pts_time", "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    try:
        return float(out.stdout.split()[0].strip(","))
    except (IndexError, ValueError):
        raise CameraError(f"{path.name} has no pictures: {out.stderr.strip()}") from None


def combine(folder, dog_delay=DOG_DELAY):
    """Both videos side by side with the webcam's sound, lined up by clock. dog_delay: how late the dog's video arrives."""
    webcam, dog, out = folder / "webcam.mkv", folder / "dog.mkv", folder / "combined.mp4"
    apart = start_of(dog) - dog_delay - start_of(webcam)  # positive: the dog's video starts later
    fit = "setpts=PTS-STARTPTS,fps=30,scale=-2:720,setsar=1"
    trim = lambda skip: f"trim=start={skip:.4f},setpts=PTS-STARTPTS"
    has_sound = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0",
                                str(webcam)], capture_output=True, text=True).stdout.strip()
    # Sound is cut against the webcam's first picture, not its own first sample, to stay in step with it.
    graph = (f"[0:v]{fit},{trim(max(0, apart))}[a];[1:v]{fit},{trim(max(0, -apart))}[b];[a][b]hstack=shortest=1[v]")
    sound = []
    if has_sound:
        first = start_of(webcam) + max(0, apart)
        graph += f";[0:a]atrim=start={first:.4f},asetpts=PTS-{first:.4f}/TB,aresample=async=1000[s]"
        sound = ["-map", "[s]", "-c:a", "aac", "-shortest"]
    result = subprocess.run(["ffmpeg", "-v", "error", "-y", "-copyts", "-i", str(webcam), "-i", str(dog), "-filter_complex", graph,
                             "-map", "[v]", *sound, "-c:v", "h264_videotoolbox", "-b:v", "10M", "-pix_fmt", "yuv420p", str(out)],
                            capture_output=True, text=True)
    if result.returncode:
        raise CameraError(f"could not combine: {result.stderr.strip()[-300:]}")
    return out
