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

BBC micro:bit over Bluetooth, with the firmware in this folder.

The brain gets a 5x5 output area; a neuron that fires lights the LED at the same place.
The firmware does not send sensor data yet.
"""
import argparse

from ble_link import UART_WRITE, BleLink
from feagi_device import FeagiDevice, add_arguments, start_logging

NEURON_DATA = "e95d0755-251d-470a-a062-fa1922dfa9a8"  # where the firmware takes LED data


def led_packet(cells) -> bytes:
    """[0x01][count][x1, y1, x2, y2, ...]"""
    cells = list(cells)[:25]
    return bytes([0x01, len(cells)]) + bytes(v for cell in cells for v in cell)


def main() -> None:
    parser = argparse.ArgumentParser(description="Connect a micro:bit to FEAGI")
    parser.add_argument("--name", default="FEAGI-microbit", help="Its Bluetooth name (default: %(default)s)")
    add_arguments(parser)
    args = parser.parse_args()
    start_logging(args)

    device = FeagiDevice("microbit", args)
    leds = device.switches(5, rows=5)
    microbit = BleLink(args.name, (NEURON_DATA, UART_WRITE))
    shown = None
    try:
        microbit.open()
        with device:
            while device.tick():
                cells = leds.cells()
                if cells != shown and microbit.ready:
                    microbit.write(led_packet(cells))
                    shown = cells
    finally:
        microbit.close()


if __name__ == "__main__":
    main()
