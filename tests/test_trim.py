import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from onboard import rescue, trim

KEEP = ["lvgl_gui_node", "modbus_driver", "robot_behavior_controller_node"]


def entry(name):
    return f'  - package: "p"\n    executable: "x"\n    name: "{name}"\n    cpu_affinity: "0,1"\n\n  # === next ===\n'


GATEWAY = '  - custom_cmd: "nice -n 10 /root/x gateway"\n    name: "picoclaw_gateway"\n    cpu_affinity: "3"\n'
HEAD = '# list\nglobal:\n  log_file: "a.log"\n\nnodes:\n'
LAST = entry(KEEP[2]).replace('    cpu', '    wait_cpu_before: true\n    cpu')
FULL = HEAD + entry(KEEP[0]) + "".join(map(entry, sorted(trim.OFF - {"picoclaw_gateway"}))) + entry(KEEP[1]) + GATEWAY + LAST


class Trim(unittest.TestCase):
    def test_leaves_out_only_the_named_programs(self):
        short = trim.trim(FULL)
        self.assertEqual(trim.names(short), KEEP)
        self.assertEqual(short, HEAD + entry(KEEP[0]) + entry(KEEP[1]) + LAST)

    def test_refuses_a_list_it_does_not_understand(self):
        for text in (FULL.replace('    name: "modbus_driver"\n', ""), FULL.replace("ota_update_node", "updater"), "", "nodes: []\n"):
            with self.assertRaises(ValueError):
                trim.trim(text)

    def start(self, text, everything=False):
        with tempfile.TemporaryDirectory() as name, contextlib.redirect_stderr(io.StringIO()) as said:
            folder = Path(name)
            (folder / "list").write_text(text)
            if everything:
                (folder / "all").touch()
            with mock.patch.multiple(trim, LIST=folder / "list", COPY=folder / "run/copy", EVERYTHING=folder / "all"):
                trim.main()
                trim.main()  # the vendor's service can restart without a reboot
            self.assertEqual((folder / "list").read_text(), text)
            return (folder / "run/copy").read_text(), said.getvalue()

    def test_writes_the_short_list(self):
        copy, said = self.start(FULL)
        self.assertEqual(trim.names(copy), KEEP)
        self.assertIn("starting 3 of 13", said)

    def test_starts_everything_when_asked_or_in_doubt(self):
        self.assertEqual(self.start(FULL, everything=True)[0], FULL)
        odd = FULL.replace("ota_update_node", "updater")
        copy, said = self.start(odd)
        self.assertEqual(copy, odd)
        self.assertIn("starting everything", said)


class Rescue(unittest.TestCase):
    def run_with(self, wifi, running=(), screens=(5,)):
        """wifi: what online() says at each look, 15 s apart. Returns the times at which the program was started."""
        clock, started, looks = [0.0], [], iter(wifi)
        found = {rescue.PROGRAM: list(running), rescue.SCREEN: list(screens)}

        def online():
            try:
                return next(looks)
            except StopIteration:
                raise KeyboardInterrupt from None
        with mock.patch.multiple(rescue, online=online, find=found.get, settings=lambda pid: {"A": "1"}), \
                mock.patch.object(rescue.time, "monotonic", lambda: clock[0]), \
                mock.patch.object(rescue.time, "sleep", lambda s: clock.__setitem__(0, clock[0] + s)), \
                mock.patch.object(rescue.subprocess, "Popen", lambda args, **_: started.append(clock[0])), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.suppress(KeyboardInterrupt):
            rescue.main()
        return started

    def test_starts_the_hotspot_after_five_minutes_without_wifi(self):
        self.assertEqual(self.run_with([False] * 40), [300])

    def test_a_short_gap_does_not_count(self):
        self.assertEqual(self.run_with([True] * 5 + [False] * 19 + [True] + [False] * 19 + [True] * 30), [])

    def test_does_not_start_a_second_one(self):
        self.assertEqual(self.run_with([False] * 40, running=[9]), [])

    def test_keeps_trying_until_it_can(self):
        self.assertEqual(self.run_with([False] * 40, screens=[]), [])


if __name__ == "__main__":
    unittest.main()
