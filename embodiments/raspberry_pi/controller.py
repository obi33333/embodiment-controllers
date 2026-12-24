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

The pins of a Raspberry Pi. Pin numbers are the BCM ones (GPIO17 is 17).

Channels follow the order you give, so ``--outputs 17,22`` makes GPIO17 channel 0.
"""
import argparse
import logging

import raspberry_PI_library as rpi
from feagi_device import FeagiDevice, add_arguments, start_logging


def pins(text: str):
    return [int(p) for p in text.split(",") if p.strip()]


def main() -> None:
    parser = argparse.ArgumentParser(description="Connect a Raspberry Pi's pins to FEAGI")
    parser.add_argument("--outputs", type=pins, default="2,3,4,5,6,17,22,27",
                        help="Pins to switch on and off (default: %(default)s)")
    parser.add_argument("--inputs", type=pins, default="15,16,18,20,21,23,24,25",
                        help="Pins to read (default: %(default)s)")
    parser.add_argument("--analog", type=int, default=0, metavar="CHANNELS",
                        help="How many channels of an MCP3008 chip to read (default: 0)")
    add_arguments(parser)
    args = parser.parse_args()
    start_logging(args)
    if set(args.outputs) & set(args.inputs):
        parser.error("a pin cannot be in both --outputs and --inputs")
    if not args.outputs and not args.inputs and not args.analog:
        parser.error("choose at least one pin")

    device = FeagiDevice("raspberry_pi", args)
    outputs = device.switches(len(args.outputs)) if args.outputs else None
    inputs = device.levels("MiscData", len(args.inputs)) if args.inputs else None
    analog = device.levels("Proximity", args.analog) if args.analog else None
    try:
        rpi.setup(args.inputs, args.outputs)
        chips = rpi.open_analog(args.analog)
        with device:
            while device.tick():
                if outputs:
                    on = outputs.on()
                    for i, pin in enumerate(args.outputs):
                        rpi.write(pin, i in on)
                for i, pin in enumerate(args.inputs):
                    inputs.write(i, rpi.read(pin))
                for i, chip in enumerate(chips):
                    analog.write(i, chip.value)
    finally:
        rpi.clean_up()


if __name__ == "__main__":
    main()
