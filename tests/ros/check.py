"""Runs in the container of this folder: does onboard/joints.py read along, as a user without rights?"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, "/repo")
from sirius.joints import name

NOW, WISH, FREEZE = Path("/run/sirius-joints/now.json"), Path("/run/sirius-joints/wish"), Path("/tmp/freeze")
ENV = {**os.environ, "RMW_IMPLEMENTATION": "rmw_cyclonedds_cpp", "ROS_LOG_DIR": "/run/sirius-joints", "HOME": "/run/sirius-joints"}
failed = []


def check(what, good, seen=""):
    print("ok  " if good else "FAIL", what, seen, flush=True)
    good or failed.append(what)


def age():
    return time.monotonic() - json.loads(NOW.read_text())["at"]


def wait(seconds, asking=True):
    """Returns how much of a core the reader used meanwhile. The one who asks is another user, as on the dog."""
    def used():
        return sum(map(int, Path(f"/proc/{reader.pid}/stat").read_text().rsplit(")", 1)[1].split()[11:13])) / os.sysconf("SC_CLK_TCK")
    global asker
    if asking and not asker:
        asker = user(5678, "-c", f"import time; from onboard.joints import ask\nwhile True: ask('{WISH}'); time.sleep(0.2)")
    elif asker and not asking:
        asker = asker.kill()
    before = used()
    time.sleep(seconds)
    return (used() - before) / seconds


def user(number, *arguments):
    return subprocess.Popen(["setpriv", f"--reuid={number}", f"--regid={number}", "--clear-groups", "python3", "-B", *arguments],
                            env=ENV, cwd="/repo")


asker = None
NOW.parent.mkdir()
os.chown(NOW.parent, 1234, 1234)
motor = subprocess.Popen(["python3", str(Path(__file__).with_name("motor.py"))], env=ENV)
reader = user(1234, "-m", "onboard.joints", str(NOW), str(WISH))
try:
    wait(3, asking=False)
    check("idle while nobody asks", wait(3, asking=False) < 0.01 and not NOW.exists())
    wait(2)
    check("reads when asked", NOW.exists())
    check("cheap", (used := wait(5)) < 0.05, f"{used:.1%} of a core here")
    ages, seen, end = [], set(), time.monotonic() + 5
    while time.monotonic() < end:  # json.loads would fail on half a file
        data = json.loads(NOW.read_text())
        ages.append(time.monotonic() - data["at"])
        seen.add(data["at"])
        time.sleep(0.003)
    check("ten new readings a second", len(seen) >= 35, f"{len(seen) / 5:.1f}")
    check("fresh", max(ages) < 0.4, f"oldest {max(ages) * 1000:.0f} ms")
    check("the right numbers", name(data["joints"]) == "stand")
    FREEZE.touch()
    wait(1.5)
    check("a frozen motor program shows", age() > 1, f"{age():.1f} s old")
    FREEZE.unlink()
    wait(0.6)
    check("and recovers", age() < 0.4)
    wait(7, asking=False)
    check("stops when nobody asks any more", not NOW.exists() and reader.poll() is None)
finally:
    reader.terminate()
    motor.kill()
sys.exit(bool(failed))
