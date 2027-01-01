"""Runs ON THE DOG, as its own service: passes the measured joint positions on to the helper.

    python3 -m onboard.joints OUT WANTED

It only listens to one ROS topic of the vendor's motor program, and only while the helper touches the file WANTED,
so it costs nothing between sessions. The newest reading is in the file OUT. It sends no ROS message and calls no
service. Apart from the helper, so that ROS can neither delay nor break a move. Needs ROS 2 Humble, Python 3.10.
"""
import json
import os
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


def wanted(path, patience=5):
    """Did the helper touch this file in the last seconds? One that died does not keep us busy."""
    try:
        return abs(time.time() - os.stat(path).st_mtime) < patience
    except OSError:
        return False


def main():
    import rclpy
    from rclpy.qos import QoSProfile, ReliabilityPolicy
    from std_msgs.msg import UInt16MultiArray

    reading, wish = Reading(sys.argv[1]), sys.argv[2]
    reading.clear()
    rclpy.init()
    node = rclpy.create_node("sirius_joints", enable_rosout=False, start_parameter_services=False)
    newest = QoSProfile(depth=1, reliability=ReliabilityPolicy.BEST_EFFORT)
    listening = None
    print("ready", flush=True)
    while rclpy.ok():
        if wanted(wish):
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
