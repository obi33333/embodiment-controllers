#!/usr/bin/env python
"""
Copyright 2016-2025 Neuraville Inc. All Rights Reserved.

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
==============================================================================

Any laser scanner that publishes a ROS 2 LaserScan, such as the Hokuyo UAM-05LP.

One column for each direction, from the scan's first angle to its last; it shows the nearest thing there.
"""
import argparse
import logging
import math
import threading

import rclpy
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan

from feagi_device import FeagiDevice, add_arguments, start_logging


def nearest_by_direction(ranges, farthest: float, columns: int):
    """The shortest distance in each part of the scan. 0, nan and inf mean nothing was measured."""
    nearest = [farthest] * columns
    for i, distance in enumerate(ranges):
        if math.isfinite(distance) and distance > 0:
            column = i * columns // len(ranges)
            nearest[column] = min(nearest[column], distance)
    return nearest


def main() -> None:
    parser = argparse.ArgumentParser(description="Send a laser scanner to FEAGI")
    parser.add_argument("--topic", default="scan", help="The scan's ROS topic (default: scan)")
    parser.add_argument("--columns", type=int, default=32, help="How many directions (default: 32)")
    add_arguments(parser)
    args = parser.parse_args()
    start_logging(args)

    device = FeagiDevice("laser_scanner", args)
    distances = device.levels("Proximity", args.columns)
    newest = []

    rclpy.init(args=None)
    node = rclpy.create_node("feagi_laser_scanner")
    node.create_subscription(LaserScan, args.topic, lambda scan: newest.append(scan), qos_profile_sensor_data)
    threading.Thread(target=rclpy.spin, args=(node,), daemon=True).start()
    try:
        with device:
            logging.info("Waiting for a scan on %s", args.topic)
            while device.tick():
                if newest:
                    scan = newest[-1]
                    newest.clear()
                    for i, metres in enumerate(nearest_by_direction(scan.ranges, scan.range_max, args.columns)):
                        distances.write_range(i, metres, 0, scan.range_max)
    finally:
        rclpy.shutdown()


if __name__ == "__main__":
    main()
