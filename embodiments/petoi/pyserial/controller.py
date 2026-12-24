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

Petoi Bittle or Nybble over USB or a serial Bluetooth dongle.

Servos: 0 head, then the eight leg joints, in degrees from -90 to 90.
Switches: 0 turns the balancing gyro on or off, 1 asks for the joint positions.
"""
import argparse
import logging
import time

import serial

from feagi_device import (FeagiDevice, add_arguments, add_serial_argument, find_serial_port,
                          start_logging)

# FEAGI's channel -> the robot's joint number
JOINTS = [0, 8, 12, 9, 13, 11, 15, 10, 14]
BALANCING, READ_JOINTS = 0, 1
GYRO_RANGE = 180.0  # degrees
ACC_RANGE = 16384.0 * 2  # raw value of 2 g


def parse_line(line: str):
    """The robot sends 9 joint angles, or 3 gyro and 3 acceleration values."""
    try:
        values = [float(v) for v in line.replace(",", " ").split()]
    except ValueError:
        return None, None
    if len(values) == len(JOINTS):
        return "joints", values
    if len(values) == 6:
        return "motion", values
    return None, None


def move_command(moves) -> bytes:
    """``i 8 -30 12 45`` moves joint 8 and 12 together."""
    return ("i " + " ".join(f"{JOINTS[i]} {round(a)}" for i, a in sorted(moves.items()))).encode()


def main() -> None:
    parser = argparse.ArgumentParser(description="Connect a Petoi robot to FEAGI")
    add_serial_argument(parser)
    add_arguments(parser)
    args = parser.parse_args()
    start_logging(args)

    device = FeagiDevice("petoi", args)
    legs = device.servos([(-90, 90)] * len(JOINTS), start=[0] * len(JOINTS))
    tricks = device.switches(2)
    joints = device.levels("Servo", len(JOINTS))
    motion = device.motion(ACC_RANGE, GYRO_RANGE)
    with serial.Serial(find_serial_port(args.serial), 115200, timeout=0) as port, device:
        time.sleep(2)  # the board restarts when the port opens
        port.write(b"gPb")
        port.write(move_command(dict(enumerate(legs.positions))))
        waiting = b""
        while device.tick():
            waiting += port.read(4096)
            *lines, waiting = waiting.split(b"\n")
            for line in lines:
                kind, values = parse_line(line.decode("utf-8", "ignore").strip())
                if kind == "joints":
                    for i, angle in enumerate(values):
                        joints.write_range(i, angle, -90, 90)
                elif kind == "motion":
                    motion.write(gyro=values[:3], acc=values[3:])
            moves = legs.read()
            if moves:
                port.write(move_command(moves))
            for trick in tricks.pressed():
                port.write(b"gPb" if trick == BALANCING else b"f")


if __name__ == "__main__":
    main()
