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

NeuroMaker HAND 2.0 over USB. Five servos, one per finger, from 0 (open) to 100 (closed).
Flash firmware/hand.ino first.
"""
import argparse
import logging

import serial

from feagi_device import (FeagiDevice, add_arguments, add_serial_argument, find_serial_port,
                          start_logging)

FINGERS = ["thumb", "index", "middle", "ring", "little"]
START = 40


def main() -> None:
    parser = argparse.ArgumentParser(description="Connect a NeuroMaker hand to FEAGI")
    add_serial_argument(parser)
    add_arguments(parser)
    args = parser.parse_args()
    start_logging(args)

    device = FeagiDevice("neuromaker_hand", args)
    fingers = device.servos([(0, 100)] * len(FINGERS), start=[START] * len(FINGERS))
    with serial.Serial(find_serial_port(args.serial), 115200, timeout=0) as port, device:
        while device.tick():
            port.read(4096)  # the board reports back; keep its buffer empty
            if fingers.read():
                line = ",".join(str(round(p)) for p in fingers.positions) + "\n"
                logging.debug("To the hand: %s", line.strip())
                port.write(line.encode())


if __name__ == "__main__":
    main()
