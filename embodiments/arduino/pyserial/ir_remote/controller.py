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

An infrared remote control read by an Arduino (see IR_reciever). The board prints a number for
each button; that neuron fires.
"""
import argparse
import logging

import serial

from feagi_device import (FeagiDevice, add_arguments, add_serial_argument, find_serial_port,
                          start_logging)


def main() -> None:
    parser = argparse.ArgumentParser(description="Send an infrared remote's buttons to FEAGI")
    parser.add_argument("--buttons", type=int, default=100,
                        help="How many button numbers there are (default: 100)")
    add_serial_argument(parser)
    add_arguments(parser)
    args = parser.parse_args()
    start_logging(args)

    device = FeagiDevice("ir_remote", args)
    buttons = device.levels("MiscData", args.buttons)
    down = None
    with serial.Serial(find_serial_port(args.serial), 115200, timeout=0) as port, device:
        waiting = b""
        while device.tick():
            if down is not None:  # was on for one round
                buttons.write(down, 0)
                down = None
            waiting += port.read(4096)
            *lines, waiting = waiting.split(b"\n")
            for text in (line.decode("utf-8", "ignore").strip() for line in lines):
                if text.isdigit() and int(text) < args.buttons:
                    if down is not None:
                        buttons.write(down, 0)
                    down = int(text)
                    logging.info("Button %d", down)
                    buttons.write(down, 1)
                elif text:
                    logging.debug("Ignored: %s", text)


if __name__ == "__main__":
    main()
