"""Restart the real dog while the camera films it, and note what happens when.

    .venv/bin/python tools/watched_reboot.py              RESTARTS THE DOG, which moves by itself afterwards
    .venv/bin/python tools/watched_reboot.py --only-film  10 seconds of film, restarts nothing

The dog must be on the floor, unplugged, and with a person within reach. Writes recordings/reboot_*.mp4 and a list
of events beside it.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cv2
import paramiko

from onboard.link import KNOWN, connect, settings
from sirius.poses import identify
from sirius.robot import RobotError
from vision.__main__ import EMPTY, FOLDER
from vision.eyes import Eyes

LONGEST, MORE = 300, 6  # seconds: give up after this, and how long to go on filming once it stands
RESTART = """C=$(curl -s --max-time 5 http://127.0.0.1:8088/api/v1/battery/status | grep -oE '"current":[-0-9.]+' | cut -d: -f2)
awk "BEGIN{exit !($C < -0.1)}" || { echo "not clearly on battery: $C A"; exit 1; }
sync; (sleep 3; systemctl reboot) >/dev/null 2>&1 </dev/null & echo ok"""


def restart():
    env, ssh = settings(), paramiko.SSHClient()
    ssh.load_host_keys(str(KNOWN))
    ssh.set_missing_host_key_policy(paramiko.RejectPolicy())
    ssh.connect(env["SIRIUS_ROBOT_IP"], int(env["SIRIUS_SSH_PORT"] or 22), env["SIRIUS_SSH_USER"],
                env["SIRIUS_SSH_PASS"], timeout=15, allow_agent=False, look_for_keys=False)
    try:
        said = ssh.exec_command(RESTART, timeout=30)[1].read().decode().strip()
    finally:
        ssh.close()
    if said != "ok":
        sys.exit(f"not restarted, {said or 'no answer'}")


def answers(ip):
    return subprocess.run(["ping", "-c1", "-t1", ip], capture_output=True).returncode == 0


def main():
    only_film, ip = "--only-film" in sys.argv, settings()["SIRIUS_ROBOT_IP"]
    stem = FOLDER / time.strftime("reboot_%Y%m%d_%H%M%S")
    began, events = time.monotonic(), open(f"{stem}_events.jsonl", "w")

    def say(text):
        print(f"{time.monotonic() - began:6.1f}s {text}", flush=True)
        events.write(json.dumps({"wall": round(time.time(), 3), "event": text}) + "\n")
        events.flush()

    eyes, dog, seen = Eyes(cv2.imread(str(EMPTY)), stem), None, None
    online, was_off, stood = True, False, None
    try:
        time.sleep(3)
        if not only_film:
            subprocess.run(["say", "The dog is restarting. Please stay beside it."])
            restart()
            say("restart asked for")
        last_dog = None
        while time.monotonic() - began < (10 if only_film else LONGEST):
            pose, _, problem = eyes.look()
            if (pose, problem) != seen:
                seen = pose, problem
                say(f"camera: {pose}" + (f" ({problem})" if problem else ""))
            if only_film:
                time.sleep(0.2)
                continue
            if (now := answers(ip)) != online:
                online, was_off = now, was_off or not now
                say("the dog answers pings" if now else "the dog is off the network")
            if online and was_off and dog is None:
                try:
                    dog = connect(lambda text: None)
                    say("our helper answers")
                except (OSError, paramiko.SSHException):
                    pass
            if dog:
                try:
                    named = identify(dog.pose()) or "a pose we do not know"
                except RobotError:
                    named = "no reading"
                if named != last_dog:
                    last_dog = named
                    say(f"dog: {named}")
                if named == "stand" and pose == "standing":
                    stood = stood or time.monotonic()
                if stood and time.monotonic() - stood > MORE:  # it does not keep still: its own behaviour is on
                    say("it stands again")
                    return 0
            time.sleep(0.3)
        say("end of film" if only_film else "gave up waiting for it to stand")
        return not only_film
    finally:
        if dog:
            dog.close()
        eyes.close()
        events.close()
        print(f"{stem}.*")


if __name__ == "__main__":
    sys.exit(main())
