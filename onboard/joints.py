"""Runs ON THE DOG, as its own service: passes the measured joint positions on to the helper.

    python3 -m onboard.joints OUT WISH

It only listens to one ROS topic of the vendor's motor program, and only while the helper knocks at the socket
WISH, so it costs nothing between sessions. The newest reading is in the file OUT. It sends no ROS message and calls no
service. Apart from the helper, so that ROS can neither delay nor break a move. Needs ROS 2 Humble, Python 3.10.
"""
import json
import os
import socket
import sys
import time
from pathlib import Path

TOPIC = "/device_modbus/read_buffer_view"
SIZE, JOINTS = 85, slice(20, 34)  # seen with firmware 2.4.5. Another size is not guessed at
EVERY = 0.1  # seconds. The topic has about 120 a second; only the newest is taken


class Reading:
    def __init__(self, out):
        self.out, self.last, self.at = Path(out), None, None

    def take(self, numbers, now):
        numbers = [int(n) for n in numbers]
        if len(numbers) != SIZE:
            return
        # Joints at rest can stay the same for 44 s, but something in the block changes every 36 ms or sooner.
        if numbers != self.last:
            self.last, self.at = numbers, now
        new = self.out.with_suffix(".new")
        new.write_text(json.dumps({"joints": numbers[JOINTS], "at": self.at}))
        os.replace(new, self.out)  # so that nobody reads half a file

    def clear(self):
        self.last = None
        self.out.unlink(missing_ok=True)


class Wish:
    """A socket at which the helper knocks during a session. It is in our folder, because systemd hides the helper's
    from every other service."""

    def __init__(self, path, patience=5):
        Path(path).unlink(missing_ok=True)
        self.patience, self.last = patience, None
        self.socket = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        self.socket.setblocking(False)
        self.socket.bind(str(path))
        os.chmod(path, 0o666)  # the helper is another user. All that anyone can do here is to make us listen

    def active(self):
        """Was there a knock in the last seconds? A helper that died does not keep us busy."""
        try:
            for _ in range(1000):
                self.socket.recv(1)
                self.last = time.monotonic()
        except BlockingIOError:
            pass
        return self.last is not None and time.monotonic() - self.last < self.patience


def ask(path):
    """Knock. Never waits, and nobody has to be there."""
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as knock:
            knock.setblocking(False)
            knock.sendto(b"1", str(path))
    except OSError:
        pass


def main():
    import rclpy
    from rclpy.qos import QoSProfile, ReliabilityPolicy
    from std_msgs.msg import UInt16MultiArray

    reading, wish = Reading(sys.argv[1]), Wish(sys.argv[2])
    reading.clear()
    rclpy.init()
    node = rclpy.create_node("sirius_joints", enable_rosout=False, start_parameter_services=False)
    newest = QoSProfile(depth=1, reliability=ReliabilityPolicy.BEST_EFFORT)
    listening = None
    print("ready", flush=True)
    while rclpy.ok():
        if wish.active():
            listening = listening or node.create_subscription(
                UInt16MultiArray, TOPIC, lambda message: reading.take(message.data, time.monotonic()), newest)
            time.sleep(EVERY)
            rclpy.spin_once(node, timeout_sec=0.03)  # with 0 it missed every other one
        else:
            if listening:
                node.destroy_subscription(listening)
                listening = None
                reading.clear()
            time.sleep(0.5)


if __name__ == "__main__":
    main()
