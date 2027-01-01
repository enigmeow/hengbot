import os
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from onboard import bridge, quiet

NET, BLUE = quiet.PROGRAMS
REAL = {
    10: ["/usr/bin/python3", "/opt/ros/humble/bin/ros2", "run", "network_config_ros", "network_config_node"],
    11: ["/root/install/network_config_ros/lib" + NET, "--ros-args"],
    12: ["/usr/bin/python3", "/opt/ros/humble/bin/ros2", "run", "bluetooth_controller_py", "bluetooth_controller_node"],
    13: ["python3", "/root/install/bluetooth_controller_py/lib" + BLUE, "--ros-args"],
    14: ["grep", "-r", "x" + NET],
}


class Quiet(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder, self.did, self.up = Path(folder.name), [], True
        self.programs(REAL)
        find = quiet.find
        for name, new in (("LEASE", self.folder / "lease"), ("bluetooth", self.bluetooth),
                          ("bluetooth_is_up", lambda: self.up), ("find", lambda p: find(p, self.folder))):
            self.patch(quiet, name, new)
        self.patch(quiet.os, "kill", lambda pid, sig: self.did.append((pid, sig)))
        self.patch(quiet.time, "sleep", lambda s: None)

    def patch(self, where, name, new):
        patcher = mock.patch.object(where, name, new)
        patcher.start()
        self.addCleanup(patcher.stop)

    def programs(self, wanted):
        for pid, words in wanted.items():
            (self.folder / str(pid)).mkdir(exist_ok=True)
            (self.folder / str(pid) / "cmdline").write_bytes("\0".join(words).encode() + b"\0")

    def bluetooth(self, want):
        self.did.append(want)
        self.up = want == "up"

    def test_finds_the_programs_and_not_their_starters(self):
        self.assertEqual([quiet.find(NET), quiet.find(BLUE)], [[11], [13]])

    def test_pauses_both_before_bluetooth_goes_off(self):
        quiet.hold()  # never renewed, so it ends at once
        self.assertEqual(self.did, [(11, signal.SIGSTOP), (13, signal.SIGSTOP), "down"])

    def test_changes_nothing_if_a_program_runs_twice(self):
        self.programs({20: REAL[13]})
        with self.assertRaises(SystemExit):
            quiet.hold()
        self.assertEqual(self.did, [])

    def test_works_without_the_programs_that_are_switched_off(self):
        (self.folder / "11" / "cmdline").unlink()
        quiet.hold()
        self.assertEqual(self.did, [(13, signal.SIGSTOP), "down"])

    def test_switches_bluetooth_off_again_if_it_comes_back(self):
        answers = iter([True, True, False])
        self.patch(quiet, "renewed", lambda: next(answers))
        back = iter([True, False])
        self.patch(quiet, "bluetooth_is_up", lambda: next(back))
        quiet.hold()
        self.assertEqual(self.did[2:], ["down", "down"])

    def test_restore_wakes_both_then_bluetooth_and_can_run_twice(self):
        for _ in range(2):
            self.did.clear()
            self.assertFalse(quiet.restore())
            self.assertEqual(self.did, [(11, signal.SIGCONT), (13, signal.SIGCONT), "up"])

    def test_restore_goes_on_after_a_failure(self):
        def kill(pid, sig):
            self.did.append(pid)
            raise ProcessLookupError
        self.patch(quiet.os, "kill", kill)
        self.assertTrue(quiet.restore())
        self.assertEqual(self.did, [11, 13, "up"])

    def test_restore_tries_bluetooth_twice(self):
        def fails(times):
            left = iter([True] * times + [False])

            def bluetooth(want):
                if next(left):
                    raise subprocess.CalledProcessError(1, "hciconfig")
            return bluetooth
        self.patch(quiet, "bluetooth", fails(1))
        self.assertFalse(quiet.restore())
        self.patch(quiet, "bluetooth", fails(2))
        self.assertTrue(quiet.restore())

    def test_a_renewal_runs_out(self):
        self.assertFalse(quiet.renewed())
        quiet.renew()
        self.assertTrue(quiet.renewed())
        now = time.monotonic()
        self.patch(quiet.time, "monotonic", lambda: now + quiet.LASTS + 1)
        self.assertFalse(quiet.renewed())
        quiet.LEASE.write_text("")
        self.assertFalse(quiet.renewed())


class Bridge(unittest.TestCase):
    """The real bridge in its own process, with a pretend systemctl and helper."""

    def session(self, systemctl_result, *args):
        import socket
        with tempfile.TemporaryDirectory(dir="/tmp") as name:
            folder = Path(name)
            fake, calls = folder / "systemctl", folder / "calls"
            fake.write_text(f'#!/bin/sh\necho "$@" >> {calls}\n[ "$1" = stop ] || {{ echo nope >&2; exit {systemctl_result}; }}\n')
            fake.chmod(0o755)
            server = socket.socket(socket.AF_UNIX)
            self.addCleanup(server.close)
            server.bind(str(folder / "s"))
            server.listen()

            def echo():
                link, _ = server.accept()
                with link:
                    while data := link.recv(100):
                        link.sendall(data)
            threading.Thread(target=echo, daemon=True).start()
            code = ("import sys; from pathlib import Path; from onboard import bridge, quiet; "
                    f"quiet.LEASE = Path({str(folder / 'lease')!r}); bridge.main({str(folder / 's')!r}, hush={bool(args)})")
            ran = subprocess.run([sys.executable, "-c", code], input="hello\n", capture_output=True, text=True,
                                 timeout=20, env={**os.environ, "PATH": f"{folder}:{os.environ['PATH']}"})
            self.assertEqual(ran.returncode, 0, ran.stderr)
            return ran.stdout.splitlines(), calls.read_text().splitlines() if calls.exists() else []

    def test_quiet_for_the_session_and_ended_after_it(self):
        lines, calls = self.session(0, "--quiet")
        self.assertIn("the radio is quiet", lines[0])
        self.assertEqual(lines[1:], ["hello"])
        self.assertEqual(calls, ["start sirius-quiet", "stop --no-block sirius-quiet"])

    def test_the_session_goes_on_if_it_cannot_be_quieted(self):
        lines, _ = self.session(1, "--quiet")
        self.assertIn("could not quiet the radio, going on without: nope", lines[0])
        self.assertEqual(lines[1:], ["hello"])

    def test_radio_is_quiet_before_the_helper_is_called_and_restored_if_that_fails(self):
        did = []
        with mock.patch.object(bridge, "start_quiet", lambda: did.append("quiet") or True), \
                mock.patch.object(bridge.subprocess, "run", lambda args, **_: did.append(args[1])), \
                self.assertRaises(OSError):
            bridge.main("/nowhere/socket", hush=True)
        self.assertEqual(did, ["quiet", "stop"])

    def test_leaves_the_radio_alone_unless_asked(self):
        self.assertEqual(self.session(0), (["hello"], []))


if __name__ == "__main__":
    unittest.main()
