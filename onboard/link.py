"""Runs on the Mac: opens an SSH login to the dog and connects a Client to the helper there.

Needs paramiko, and SIRIUS_ROBOT_IP, SIRIUS_SSH_USER, SIRIUS_SSH_PORT and SIRIUS_SSH_PASS in .env.

    .venv/bin/python -m onboard.link      print the dog's state for a few seconds; moves nothing
"""
import time
from pathlib import Path

import paramiko

from .client import Client

ROOT = Path(__file__).resolve().parent.parent
KNOWN = ROOT / "private/known_hosts"  # the dog's key, saved at first contact


class _ToDog:
    """The writing side. Closing paramiko's own file twice, which its clean-up does, raises an error."""

    def __init__(self, file):
        self.write, self.flush, self.close, self._file = file.write, file.flush, file.channel.shutdown_write, file


def settings():
    lines = (line.strip() for line in (ROOT / ".env").read_text().splitlines())
    return {k: v.strip("'\"") for k, v in (line.split("=", 1) for line in lines if "=" in line and line[0] != "#")}


def connect(log=print, quiet=False):
    """quiet: keep the dog's radio free meanwhile, see onboard/quiet.py."""
    env, ssh = settings(), paramiko.SSHClient()
    ssh.load_host_keys(str(KNOWN))
    ssh.set_missing_host_key_policy(paramiko.RejectPolicy())
    ssh.connect(env["SIRIUS_ROBOT_IP"], int(env["SIRIUS_SSH_PORT"] or 22), env["SIRIUS_SSH_USER"], env["SIRIUS_SSH_PASS"],
                timeout=15, allow_agent=False, look_for_keys=False)
    ssh.get_transport().set_keepalive(3)
    to_dog, from_dog, _ = ssh.exec_command("cd /opt/hengbot && exec python3 -B -m onboard.bridge" + " --quiet" * quiet)
    client = Client(from_dog, _ToDog(to_dog), log)
    end = time.monotonic() + 40  # logging in took 4 to 9 s, and longer while the dog was still booting
    while client.alive and not client.trips and time.monotonic() < end:
        time.sleep(0.05)
    close = client.close

    def close_both():
        close()
        ssh.close()
        for file in (to_dog, from_dog):  # paramiko's clean-up can flush a buffer that is already gone
            file.flush = lambda: None
    client.close = close_both
    if not client.trips:
        close_both()
        raise ConnectionError("the helper on the dog did not answer")
    return client


def main():
    client = connect()
    time.sleep(8)
    state, trips = client.state(), sorted(client.trips)
    print({k: v for k, v in state.items() if k != "pose"})
    print(f"beat and back: median {trips[len(trips) // 2]:.2f} s, slowest {trips[-1]:.2f} s, of {len(trips)}")
    client.close()


if __name__ == "__main__":
    main()
