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

Elephant Robotics MyCobot arm over USB. Positions are in the arm's own steps; 2048 is the middle.

Joint 2 keeps still, as it always did here: moving it can tip the arm over.
"""
import argparse
import logging

from pymycobot.mycobot import MyCobot

from feagi_device import (FeagiDevice, add_arguments, add_serial_argument, find_serial_port,
                          start_logging)

# FEAGI's channel -> (the arm's joint number, lowest and highest step)
JOINTS = [(1, 200, 3600), (3, 700, 3400), (4, 700, 3400), (5, 150, 3600), (6, 150, 4095)]
MIDDLE = 2048


def main() -> None:
    parser = argparse.ArgumentParser(description="Connect a MyCobot arm to FEAGI")
    parser.add_argument("--speed", type=int, default=50, choices=range(1, 101), metavar="1-100",
                        help="How fast the joints move (default: 50)")
    add_serial_argument(parser)
    add_arguments(parser)
    args = parser.parse_args()
    start_logging(args)

    device = FeagiDevice("mycobot", args)
    joints = device.servos([(low, high) for _, low, high in JOINTS], start=[MIDDLE] * len(JOINTS))
    angles = device.levels("Servo", len(JOINTS))
    arm = MyCobot(find_serial_port(args.serial), 115200)
    looking_at = 0
    try:
        with device:
            for number, _, _ in JOINTS:
                arm.set_encoder(number, MIDDLE, args.speed)
            while device.tick():
                for i, position in joints.read().items():
                    arm.set_encoder(JOINTS[i][0], round(position), args.speed)
                # Asking for a position takes a while, so one joint each round.
                number, low, high = JOINTS[looking_at]
                step = arm.get_encoder(number)
                if step is not None and step > 0:
                    angles.write_range(looking_at, step, low, high)
                looking_at = (looking_at + 1) % len(JOINTS)
    finally:
        logging.info("Letting the joints go. Hold the arm.")
        arm.release_all_servos()


if __name__ == "__main__":
    main()
