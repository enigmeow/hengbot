"""Runs on the dog as root, as the service sirius-quiet: keeps the radio free while the Mac is using the dog.

The Wi-Fi and Bluetooth share one chip. Two vendor programs keep it busy, and then the dog cannot be reached
for seconds at a time (docs/gotchas.md). "hold" pauses both and switches Bluetooth off for as long as
onboard/bridge.py keeps renewing. systemd runs "restore" however "hold" ends, even if it is killed.
"""
import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

PROGRAMS = ("/network_config_ros/network_config_node", "/bluetooth_controller_py/bluetooth_controller_node")
LEASE = Path("/run/sirius-quiet.lease")
LASTS = 45  # seconds without a renewal


def renew():
    """The clock since boot, because the dog's date can jump."""
    new = LEASE.with_suffix(".new")
    new.write_text(str(time.monotonic()))
    new.replace(LEASE)


def renewed():
    try:
        return 0 <= time.monotonic() - float(LEASE.read_text()) < LASTS
    except (OSError, ValueError):
        return False


def find(program, proc=Path("/proc")):
    """Process numbers of the program itself, not of the "ros2 run" that started it."""
    found = []
    for file in proc.glob("[0-9]*/cmdline"):
        try:
            words = file.read_bytes().decode(errors="replace").split("\0")
        except OSError:  # it has just ended
            continue
        if any(word.endswith(program) for word in words[:2]):
            found.append(int(file.parent.name))
    return found


def bluetooth(want):
    subprocess.run(["hciconfig", "hci0", want], check=True, timeout=5)


def bluetooth_is_up():
    shown = subprocess.run(["hciconfig", "hci0"], capture_output=True, text=True, timeout=5).stdout
    return "UP" in shown.split()


def ready():
    """Tell systemd that the radio is quiet, so "systemctl start" returns only then."""
    if address := os.environ.get("NOTIFY_SOCKET"):
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as link:
            link.sendto(b"READY=1", address.replace("@", "\0", 1) if address[0] == "@" else address)


def hold():
    pids = [find(program) for program in PROGRAMS]
    if any(len(found) > 1 for found in pids):
        sys.exit(f"expected at most one of each program, found {pids}: nothing paused")
    running = [pid for found in pids for pid in found]  # none of them, if onboard/trim.py left them out
    for pid in running:
        os.kill(pid, signal.SIGSTOP)
    bluetooth("down")
    print(f"paused {len(running)} vendor programs, Bluetooth is off", flush=True)
    ready()
    while renewed():
        time.sleep(1)
        if bluetooth_is_up():
            print("Bluetooth had come back, switching it off again", flush=True)
            bluetooth("down")
    print("no renewal from the Mac, ending", flush=True)


def restore():
    """Safe to run at any time. One failure does not stop the rest."""
    failed = []
    for program in PROGRAMS:
        for pid in find(program):
            try:
                os.kill(pid, signal.SIGCONT)
            except OSError as exc:
                failed.append(f"{program}: {exc}")
    for last in (False, True):
        try:
            bluetooth("up")
            break
        except (OSError, subprocess.SubprocessError) as exc:
            if last:
                failed.append(f"Bluetooth: {exc}")
            time.sleep(1)
    print("back to normal" if not failed else f"NOT all back to normal: {failed}", flush=True)
    return bool(failed)


if __name__ == "__main__":
    sys.exit({"hold": hold, "restore": restore}[sys.argv[1]]())
