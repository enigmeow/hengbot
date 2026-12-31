"""Microphone capture (ffmpeg) and local speech-to-text (whisper.cpp). Nothing leaves this Mac."""
import array
import json
import os
import re
import shutil
import socket
import subprocess
import threading
import time
import urllib.error
import urllib.request
import uuid
import wave
from collections import deque
from io import BytesIO
from pathlib import Path

RATE = 16000
CHUNK = 640  # 20 ms of 16-bit mono
MODELS = Path(os.environ.get("WHISPER_MODELS", "~/.cache/whisper.cpp")).expanduser()
PROMPT = "Commands for a robot dog: sit, stand up, lie down, look left, look right, wave, dance, shake, stop."
MIN_SECONDS = 0.25
MIN_LEVEL = 60  # loudest 100 ms, RMS out of 32768; below this Whisper invents words


class SpeechError(Exception):
    pass


def level(pcm):
    """RMS of the loudest 100 ms."""
    samples = array.array("h", pcm[: len(pcm) // 2 * 2])
    size = RATE // 10
    windows = [samples[i:i + size] for i in range(0, len(samples), size)]
    return max(((sum(s * s for s in w) / len(w)) ** 0.5 for w in windows if w), default=0)


def is_speechlike(pcm):
    return len(pcm) / 2 / RATE >= MIN_SECONDS and level(pcm) >= MIN_LEVEL


def parse_microphones(listing):
    """[(index, name)] from ffmpeg's avfoundation device listing."""
    audio = listing.partition("audio devices:")[2]
    return [(int(i), name.strip()) for i, name in re.findall(r"\] \[(\d+)\] (.+?)(?:  \[uid:.*)?$", audio, re.M)]


def microphones():
    if not shutil.which("ffmpeg"):
        raise SpeechError("ffmpeg is not installed (brew install ffmpeg)")
    result = subprocess.run(["ffmpeg", "-hide_banner", "-f", "avfoundation", "-list_devices", "true", "-i", ""],
                            capture_output=True, text=True, errors="replace", timeout=20)
    return parse_microphones(result.stderr)


def choose_microphone(wanted, available):
    """Return (ffmpeg input, name). wanted is part of a name, or "default" for the macOS input."""
    if wanted.lower() == "default":
        return ":default", "the macOS default input"
    matches = [(i, name) for i, name in available if wanted.lower() in name.lower()]
    if len(matches) != 1:
        problem = "No microphone matches" if not matches else "More than one microphone matches"
        raise SpeechError(f"{problem} {wanted!r}. Available: " + ", ".join(name for _, name in available))
    return f":{matches[0][0]}", matches[0][1]


class Microphone:
    """Keeps the mic open and a short buffer, so the first word is not cut off."""

    def __init__(self, source, preroll=0.3):
        if not shutil.which("ffmpeg"):
            raise SpeechError("ffmpeg is not installed (brew install ffmpeg)")
        self._recent = deque(maxlen=max(1, int(preroll * RATE * 2 / CHUNK)))
        self._recording, self._lock, self._alive = None, threading.Lock(), threading.Event()
        self._proc = subprocess.Popen(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", *source,
             "-ar", str(RATE), "-ac", "1", "-f", "s16le", "-flush_packets", "1", "-"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self._reader = threading.Thread(target=self._read, daemon=True)
        self._reader.start()

    def _read(self):
        while chunk := self._proc.stdout.read(CHUNK):
            self._alive.set()
            with self._lock:
                self._recent.append(chunk)
                if self._recording is not None:
                    self._recording.append(chunk)

    def wait_ready(self, timeout=30):
        """Wait for sound to arrive. The first run may be waiting for macOS permission."""
        deadline = time.monotonic() + timeout
        while not self._alive.wait(0.1):
            if self._proc.poll() is not None:
                raise SpeechError("microphone failed: " + self._proc.stderr.read().decode(errors="replace").strip())
            if time.monotonic() > deadline:
                raise SpeechError("no sound from the microphone. Check System Settings > Privacy & Security > Microphone")

    @property
    def running(self):
        return self._proc.poll() is None

    def start(self):
        with self._lock:
            self._recording = list(self._recent)

    def finish(self):
        with self._lock:
            self._recent.clear()  # so the same words can never be heard twice
            pcm, self._recording = b"".join(self._recording or []), None
        return pcm

    def close(self):
        self._proc.terminate()
        self._proc.wait()
        self._reader.join(1)
        self._proc.stdout.close()
        self._proc.stderr.close()


class Whisper:
    """Runs whisper-server on localhost with the model kept loaded."""

    def __init__(self, model="small"):
        path = MODELS / f"ggml-{model}.bin"
        if not shutil.which("whisper-server"):
            raise SpeechError("whisper-server is not installed (brew install whisper-cpp)")
        if not path.exists():
            raise SpeechError(f"no model at {path}")
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            self.port = s.getsockname()[1]
        self._proc = subprocess.Popen(
            ["whisper-server", "-m", str(path), "-l", "en", "--host", "127.0.0.1", "--port", str(self.port)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            self._wait_ready()
            self.transcribe(b"\0" * RATE * 2)  # warm up, so the first command is not slow
        except BaseException:
            self.close()
            raise

    def _wait_ready(self, timeout=60):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if self._proc.poll() is not None:
                raise SpeechError("whisper-server stopped while starting")
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{self.port}/", timeout=1).close()
                return
            except OSError:
                time.sleep(0.1)
        raise SpeechError("whisper-server did not start")

    def transcribe(self, pcm):
        wav = BytesIO()
        with wave.open(wav, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(RATE)
            w.writeframes(pcm)
        mark = uuid.uuid4().hex
        body = b"".join(
            f'--{mark}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
            for k, v in {"response_format": "json", "temperature": "0", "prompt": PROMPT}.items())
        body += (f'--{mark}\r\nContent-Disposition: form-data; name="file"; filename="a.wav"\r\n'
                 "Content-Type: audio/wav\r\n\r\n").encode() + wav.getvalue() + f"\r\n--{mark}--\r\n".encode()
        request = urllib.request.Request(f"http://127.0.0.1:{self.port}/inference", body,
                                         {"Content-Type": f"multipart/form-data; boundary={mark}"})
        try:
            with urllib.request.urlopen(request, timeout=20) as reply:
                return " ".join(json.loads(reply.read())["text"].split())
        except (OSError, ValueError, KeyError) as exc:
            raise SpeechError(f"speech recognition failed: {exc}") from exc

    def close(self):
        self._proc.terminate()
        try:
            self._proc.wait(5)
        except subprocess.TimeoutExpired:
            self._proc.kill()
            self._proc.wait()
