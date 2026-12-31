"""Single-key input for the terminal, plus "is the space bar still held?" on macOS."""
import ctypes
import os
import select
import sys
import termios
import time
import tty

SPACE_KEYCODE = 49
FIRST_REPEAT = 0.7  # a second space sooner than this is a key repeat, not a tap
REPEAT_GAP = 0.2  # repeats come faster than this


class Keys:
    def __enter__(self):
        self._fd = sys.stdin.fileno()
        self._saved = termios.tcgetattr(self._fd)
        tty.setcbreak(self._fd)
        return self

    def __exit__(self, *exc):
        termios.tcsetattr(self._fd, termios.TCSADRAIN, self._saved)

    def get(self, timeout=None):
        """Next key, or None on timeout."""
        if not select.select([self._fd], [], [], timeout)[0]:
            return None
        return os.read(self._fd, 1).decode(errors="replace") or "q"  # closed input quits


try:
    _held = ctypes.CDLL(
        "/System/Library/Frameworks/ApplicationServices.framework/ApplicationServices").CGEventSourceKeyState
    _held.restype, _held.argtypes = ctypes.c_bool, [ctypes.c_int32, ctypes.c_uint16]
except (OSError, AttributeError):
    _held = None


def space_held():
    return bool(_held and _held(1, SPACE_KEYCODE))


def wait_for_end(keys, limit=10, tail=0.2):
    """Wait for the end of a recording. Returns the key that cut it short, or None.

    Holding space makes the terminal send a stream of spaces. They must never count
    as new presses: that once repeated a command several times a second.
    """
    deadline = time.monotonic() + limit
    if space_held():
        while space_held() and time.monotonic() < deadline:
            key = keys.get(0.01)
            if key and key != " ":
                return key
    else:
        first = time.monotonic()
        key = keys.get(limit)
        if key and key != " ":
            return key
        if key and time.monotonic() - first < FIRST_REPEAT:  # held down, seen only through its repeats
            while time.monotonic() < deadline:
                key = keys.get(REPEAT_GAP)
                if key is None:
                    break
                if key != " ":
                    return key
    return absorb_spaces(keys, tail)


def absorb_spaces(keys, seconds):
    """Swallow leftover spaces until none has come for this long. Returns any other key."""
    end = time.monotonic() + seconds
    while (left := end - time.monotonic()) > 0:
        key = keys.get(left)
        if key == " ":
            end = max(end, time.monotonic() + REPEAT_GAP)
        elif key:
            return key
    return None
