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

ELECFREAKS Cutebot over Bluetooth, with web_html_microbit/microbit-bluetooth-allsensors.hex on its
micro:bit (the program is in pyhon_makecode.txt).

Wheels: 0 left, 1 right.
"""
import argparse
import re
import time

from ble_link import BleLink
from feagi_device import FeagiDevice, add_arguments, start_logging

# The micro:bit's serial service has the two directions the other way round than most boards.
WRITE = "6e400003-b5a3-f393-e0a9-e50e24dcca9e"
NOTIFY = "6e400002-b5a3-f393-e0a9-e50e24dcca9e"
# left and right line, x, y, z (each + 1000), distance in cm, loudness
MESSAGE = re.compile(rb"([tf])([tf])(\d{4})(\d{4})(\d{4})(\d{1,2})(\d{2})(?=[tf]|$)")
REPEAT_S = 0.08  # the car stops by itself after about 0.1 s without a command


def wheel_command(left: float, right: float) -> bytes:
    """Right wheel first: 0 or 1 for forward or back and two digits; then 2 or 3 for the left."""
    def part(speed: float, forward: int) -> str:
        return f"{forward + (speed < 0)}{round(abs(speed) * 99):02d}"
    return f"{part(right, 0)}{part(left, 2)}#".encode()


def newest_reading(received: bytes):
    found = MESSAGE.findall(received)
    if not found:
        return None
    left, right, *numbers = found[-1]
    x, y, z, distance, loudness = map(int, numbers)
    return {"line": (left == b"t", right == b"t"), "acc": (x - 1000, y - 1000, z - 1000),
            "distance": distance, "loudness": loudness}


def main() -> None:
    parser = argparse.ArgumentParser(description="Connect a Cutebot to FEAGI")
    parser.add_argument("--name", default="micro:bit", help="Its Bluetooth name (default: micro:bit)")
    add_arguments(parser)
    args = parser.parse_args()
    start_logging(args)

    device = FeagiDevice("cutebot", args)
    wheels = device.wheels(2)
    line = device.levels("MiscData", 2)
    loudness = device.gauges(1)
    distance = device.levels("Proximity", 1)
    motion = device.motion(2000, 1)
    robot = BleLink(args.name, (WRITE,), NOTIFY)
    moving, sent = False, 0.0
    try:
        robot.open()
        with device:
            while device.tick():
                reading = newest_reading(robot.read())
                if reading:
                    for i, seen in enumerate(reading["line"]):
                        line.write(i, seen)
                    motion.write(acc=reading["acc"])
                    distance.write_range(0, reading["distance"], 0, 99)
                    loudness.write_range(0, reading["loudness"], 0, 99)
                speeds = wheels.read()
                drive = any(speeds.values())
                if (drive or moving) and robot.ready and time.monotonic() - sent >= REPEAT_S:
                    robot.write(wheel_command(speeds[0], speeds[1]))
                    moving, sent = drive, time.monotonic()
    finally:
        robot.close()


if __name__ == "__main__":
    main()
