"""Pretends to be the dog's motor program: 85 numbers, 118 times a second. Freezes while /tmp/freeze exists."""
import os
import time

import rclpy
from std_msgs.msg import UInt16MultiArray

JOINTS = [2111, 2259, 2141, 1976, 1807, 1975, 2011, 2147, 2014, 2104, 1968, 2105, 2056, 1983]
rclpy.init()
node, count = rclpy.create_node("modbus_driver"), 0
publisher = node.create_publisher(UInt16MultiArray, "/device_modbus/read_buffer_view", 10)
while True:
    count = (count + (not os.path.exists("/tmp/freeze"))) % 60000
    publisher.publish(UInt16MultiArray(data=[count] + [0] * 19 + JOINTS + [14] * 12 + [0] * 39))
    time.sleep(1 / 118)
