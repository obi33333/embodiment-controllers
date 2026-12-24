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

A phone's motion sensors, sent over Wi-Fi as UDP messages like
``{"accelerometer": {"0": x, "1": y, "2": z}, "gyro": {"0": x, "1": y, "2": z}}``.
"""
import argparse
import json
import logging
import socket

from feagi_device import FeagiDevice, add_arguments, start_logging

ACC_RANGE = 19.6  # m/s2, 2 g
GYRO_RANGE = 10.0  # rad/s


def parse_message(data: bytes):
    """(acceleration, gyro); a part that is missing or broken is None."""
    try:
        message = json.loads(data)
    except ValueError:
        return None, None

    def axes(name):
        try:
            return [float(message[name][str(i)]) for i in range(3)]
        except (KeyError, TypeError, ValueError):
            return None
    return axes("accelerometer"), axes("gyro")


def main() -> None:
    parser = argparse.ArgumentParser(description="Send a phone's motion sensors to FEAGI")
    parser.add_argument("--listen-ip", default="0.0.0.0",
                        help="Address to listen on (default: every network of this computer)")
    parser.add_argument("--listen-port", type=int, default=1234,
                        help="Port the phone sends to (default: 1234)")
    add_arguments(parser)
    args = parser.parse_args()
    start_logging(args)

    device = FeagiDevice("phone", args)
    motion = device.motion(ACC_RANGE, GYRO_RANGE)
    heard = False
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as phone:
        phone.bind((args.listen_ip, args.listen_port))
        phone.setblocking(False)
        with device:
            logging.info("Waiting for the phone on port %d", args.listen_port)
            while device.tick():
                newest = None
                while True:
                    try:
                        newest, sender = phone.recvfrom(4096)
                    except (BlockingIOError, ConnectionResetError):
                        break
                if newest is None:
                    continue
                acc, gyro = parse_message(newest)
                if acc or gyro:
                    motion.write(acc, gyro)
                    if not heard:
                        heard = True
                        logging.info("The phone is sending from %s", sender[0])


if __name__ == "__main__":
    main()
