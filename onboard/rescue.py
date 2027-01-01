"""Runs on the dog as root, as the service sirius-rescue: the way back in when the home Wi-Fi is gone.

onboard/trim.py leaves out the vendor's network program, which also starts the dog's hotspot. After 5 minutes
without Wi-Fi this starts that program, and it opens the hotspot when it finds no Wi-Fi.
"""
import re
import subprocess
import sys
import time

from .quiet import find

PROGRAM = "/network_config_ros/network_config_node"
SCREEN = "/lvgl_ros2_gui/lvgl_gui_node"  # always running; its settings are used for the network program
START = ["ros2", "run", "network_config_ros", "network_config_node", "--ros-args", "-r", "__node:=network_config_node"]
AFTER, EVERY = 300, 15


def online():
    shown = subprocess.run(["ip", "-4", "addr", "show", "wlan0"], capture_output=True, text=True, timeout=10).stdout
    return bool(re.search(r"\binet \d", shown))


def settings(pid):
    with open(f"/proc/{pid}/environ", "rb") as file:
        return dict(pair.split("=", 1) for pair in file.read().decode().split("\0") if "=" in pair)


def start():
    """True if the network program runs, whoever started it."""
    if find(PROGRAM):
        return True
    screens = find(SCREEN)
    if not screens:
        print("no vendor program to take the settings from, trying again", flush=True)
        return False
    env = settings(screens[0])
    subprocess.Popen(START, env=env, stdin=subprocess.DEVNULL, start_new_session=True)
    print("started the vendor's network program for its hotspot", flush=True)
    return True


def main():
    last = time.monotonic()
    while True:
        try:
            if online():
                last = time.monotonic()
            elif time.monotonic() - last >= AFTER:
                print(f"no Wi-Fi for {AFTER} s", flush=True)
                if start():
                    return  # once per boot; the program keeps running
        except (OSError, subprocess.SubprocessError) as exc:
            print(f"{type(exc).__name__}: {exc}", flush=True)
        time.sleep(EVERY)


if __name__ == "__main__":
    sys.exit(main())
