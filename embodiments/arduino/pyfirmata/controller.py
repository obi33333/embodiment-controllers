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

Any Arduino with the StandardFirmata sketch (Arduino IDE: File > Examples > Firmata).

Choose what each pin does with --servos, --outputs and --inputs. Analog pins are always read.
Channels follow the order you give, so ``--outputs 5,6`` makes pin 5 channel 0.
"""
import argparse
import logging
import time

import util
from __init__ import Arduino
from feagi_device import (FeagiDevice, add_arguments, add_serial_argument, find_serial_port,
                          start_logging)


def pins(text: str):
    numbers = [int(p) for p in text.split(",") if p.strip()]
    if any(p < 2 for p in numbers):
        raise argparse.ArgumentTypeError("pins 0 and 1 are used by the USB connection")
    return numbers


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Connect an Arduino to FEAGI")
    parser.add_argument("--servos", type=pins, default="9,10", help="Pins with a servo (default: 9,10)")
    parser.add_argument("--outputs", type=pins, default="3,4,5,6,13",
                        help="Pins to switch on and off, such as an LED (default: 3,4,5,6,13)")
    parser.add_argument("--inputs", type=pins, default="2,7,8",
                        help="Pins to read, such as a button (default: 2,7,8)")
    add_serial_argument(parser)
    add_arguments(parser)
    args = parser.parse_args(argv)
    used = args.servos + args.outputs + args.inputs
    if len(set(used)) != len(used):
        parser.error("a pin can only be in one of --servos, --outputs and --inputs")
    return args


def main() -> None:
    args = parse_args()
    start_logging(args)
    board = Arduino(find_serial_port(args.serial))
    try:
        run(board, args)
    finally:
        board.exit()


def run(board, args) -> None:
    util.Iterator(board).start()  # reads the board in the background
    servo_pins = [board.get_pin(f"d:{p}:s") for p in args.servos]
    output_pins = [board.get_pin(f"d:{p}:o") for p in args.outputs]
    input_pins = [board.get_pin(f"d:{p}:i") for p in args.inputs]
    analog_pins = [board.get_pin(f"a:{p.pin_number}:i") for p in board.analog]
    time.sleep(1)

    device = FeagiDevice("arduino", args)
    servos = device.servos([(0, 180)] * len(servo_pins)) if servo_pins else None
    outputs = device.switches(len(output_pins)) if output_pins else None
    inputs = device.levels("MiscData", len(input_pins)) if input_pins else None
    analog = device.levels("Proximity", len(analog_pins)) if analog_pins else None
    states = [False] * len(output_pins)
    with device:
        while device.tick():
            if servos:
                for i, angle in servos.read().items():
                    servo_pins[i].write(round(angle))
            if outputs:
                on = outputs.on()
                for i, pin in enumerate(output_pins):
                    if (i in on) != states[i]:
                        states[i] = i in on
                        pin.write(int(states[i]))
            for i, pin in enumerate(input_pins):
                inputs.write(i, 1 if pin.read() else 0)
            for i, pin in enumerate(analog_pins):
                analog.write(i, pin.read() or 0)  # None until the first report
    for pin in output_pins:
        pin.write(0)


if __name__ == "__main__":
    main()
