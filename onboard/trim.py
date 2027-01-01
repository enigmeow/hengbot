"""Runs on the dog as root, just before the vendor's programs start: writes a shorter copy of their start list.

systemd shows the copy to the vendor's start script in place of their file, which stays as it is
(onboard/sirius-trim.conf). If anything looks wrong, the copy is the full list and the dog starts as before.
To start everything again, create the file /etc/sirius-start-everything and restart the dog.
"""
import re
import sys
from pathlib import Path

LIST = Path("/root/sirius_ros2/launch/node_launch_sequence.yaml")
COPY = Path("/run/sirius-trim/list.yaml")
EVERYTHING = Path("/etc/sirius-start-everything")
# Names in the vendor's list. What each does and what is lost without it: docs/onboard.md.
OFF = {"picoclaw_gateway", "picoclaw_bridge_node", "ai_interaction_node", "ota_update_node", "webrtc_streamer_node",
       "production_test_node", "network_config_node", "bluetooth_controller", "ble_control_server",
       "xbox_bluetooth_gamepad"}


def names(text):
    return re.findall(r'^    name: "([^"]+)"', text, re.M)


def trim(text, off=OFF):
    """The list without the entries named in `off`. Raises ValueError if the result is not exactly that."""
    head, *entries = re.split(r"(?m)^(?=  - )", text)
    if any(len(names(entry)) != 1 for entry in entries):
        raise ValueError("an entry without exactly one name")
    short = head + "".join(entry for entry in entries if names(entry)[0] not in off)
    if missing := off - set(names(text)):
        raise ValueError(f"not in the vendor's list: {sorted(missing)}")
    if names(short) != [name for name in names(text) if name not in off]:
        raise ValueError("other entries were changed")
    return short


def main():
    text = LIST.read_text()
    try:
        if EVERYTHING.exists():
            short, said = text, f"{EVERYTHING} exists: starting everything"
        else:
            short = trim(text)
            said = f"starting {len(names(short))} of {len(names(text))} vendor programs"
    except ValueError as exc:
        short, said = text, f"starting everything, because of this in the vendor's list: {exc}"
    COPY.parent.mkdir(exist_ok=True)
    COPY.write_text(short)
    print(said, file=sys.stderr)


if __name__ == "__main__":
    main()
