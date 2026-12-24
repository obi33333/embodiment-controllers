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

Petoi Bittle X or Nybble over Bluetooth.

Servos: 0 head, then the eight leg joints, in degrees from -90 to 90.
"""
import argparse
import re

from ble_link import UART_NOTIFY, BleLink
from feagi_device import FeagiDevice, add_arguments, start_logging

# FEAGI's channel -> the robot's joint number
JOINTS = [0, 8, 12, 9, 13, 11, 15, 10, 14]
GYRO_RANGE = 180.0  # degrees


def move_command(moves) -> bytes:
    """``i 8 -30 12 45`` moves joint 8 and 12 together."""
    return ("i " + " ".join(f"{JOINTS[i]} {round(a)}" for i, a in sorted(moves.items()))).encode()


def newest_gyro(received: bytes):
    """(the newest ``x,y,z#`` or None, what is left of an unfinished one)"""
    *done, rest = received.split(b"#")
    for message in reversed(done):
        values = re.findall(rb"-?\d+(?:\.\d+)?", message)
        if len(values) >= 3:
            return [float(v) for v in values[-3:]], rest
    return None, rest


def main() -> None:
    parser = argparse.ArgumentParser(description="Connect a Petoi robot to FEAGI over Bluetooth")
    parser.add_argument("--name", default="Bittle", help="Its Bluetooth name (default: Bittle)")
    add_arguments(parser)
    args = parser.parse_args()
    start_logging(args)

    device = FeagiDevice("bittle", args)
    legs = device.servos([(-90, 90)] * len(JOINTS), start=[0] * len(JOINTS))
    motion = device.motion(1, GYRO_RANGE)
    robot = BleLink(args.name, notify_uuid=UART_NOTIFY)
    waiting, moves = b"", {}
    try:
        robot.open()
        with device:
            while device.tick():
                gyro, waiting = newest_gyro(waiting + robot.read())
                if gyro:
                    motion.write(gyro=gyro)
                moves.update(legs.read())
                if moves and robot.ready:
                    robot.write(move_command(moves))
                    moves = {}
    finally:
        robot.close()


if __name__ == "__main__":
    main()
