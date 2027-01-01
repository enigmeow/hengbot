"""Runs on the dog inside an SSH login: joins that login to the helper's private socket.

With --quiet it also keeps the radio free (onboard/quiet.py) for as long as the Mac keeps sending.
"""
import os
import socket
import subprocess
import sys
import threading
import time

from . import quiet


def start_quiet():
    """The session goes on without it: a noisy link is no worse than before."""
    try:
        quiet.renew()
        ran = subprocess.run(["systemctl", "start", "sirius-quiet"], capture_output=True, text=True, timeout=15)
        problem = ran.stderr.strip().split("\n")[0] if ran.returncode else None
    except (OSError, subprocess.SubprocessError) as exc:
        problem = exc
    text = f"could not quiet the radio, going on without: {problem}" if problem else \
        "the radio is quiet: Bluetooth and Wi-Fi setup from the phone are off until the session ends"
    os.write(1, f"{text}\n".encode())
    return not problem


def main(path="/run/sirius-helper/helper.sock", hush=False):
    try:
        # First, because the helper hangs up on a connection that stays silent for 10 s.
        join(path, hush and start_quiet())
    finally:
        if hush:
            subprocess.run(["systemctl", "stop", "--no-block", "sirius-quiet"], capture_output=True, timeout=10)


def join(path, hushed):
    link = socket.socket(socket.AF_UNIX)
    link.connect(path)

    def inward():
        last = time.monotonic()
        while data := os.read(0, 65536):
            link.sendall(data)
            if hushed and time.monotonic() - last > 5:
                last = time.monotonic()
                try:
                    quiet.renew()
                except OSError:
                    pass  # it runs out by itself
        link.shutdown(socket.SHUT_WR)

    threading.Thread(target=inward, daemon=True).start()
    while data := link.recv(65536):
        os.write(1, data)


if __name__ == "__main__":
    main(*(a for a in sys.argv[1:] if a != "--quiet"), hush="--quiet" in sys.argv)
