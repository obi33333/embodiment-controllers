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

A board that prints ``[[ax, ay, az], [gx, gy, gz]]`` on each line, such as the sketch in this folder.
"""
import argparse
import logging
import json

import serial

from feagi_device import (FeagiDevice, add_arguments, add_serial_argument, find_serial_port,
                          start_logging)

ACC_RANGE, GYRO_RANGE = 10.0, 5.0  # the largest values the sketch sends


def parse_line(line: bytes):
    """(acceleration, gyro), or None when the line is something else or cut off."""
    try:
        acc, gyro = json.loads(line.decode("utf-8"))
        return [float(v) for v in acc[:3]], [float(v) for v in gyro[:3]]
    except (ValueError, TypeError):
        return None


def main() -> None:
    parser = argparse.ArgumentParser(description="Send an Arduino's motion sensor to FEAGI")
    add_serial_argument(parser)
    add_arguments(parser)
    args = parser.parse_args()
    start_logging(args)

    device = FeagiDevice("arduino_motion", args)
    motion = device.motion(ACC_RANGE, GYRO_RANGE)
    with serial.Serial(find_serial_port(args.serial), 115200, timeout=0) as port, device:
        waiting = b""
        while device.tick():
            waiting += port.read(4096)
            *lines, waiting = waiting.split(b"\n")
            for line in reversed(lines):  # only the newest reading counts
                reading = parse_line(line)
                if reading and len(reading[0]) == len(reading[1]) == 3:
                    motion.write(*reading)
                    break


if __name__ == "__main__":
    main()
