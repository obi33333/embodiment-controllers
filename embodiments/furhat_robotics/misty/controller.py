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

Misty II over Wi-Fi.

Wheels: 0 forward and back, 1 turn left and right.
Servos: 0 head up-down, 1 head tilt, 2 head left-right, 3 right arm, 4 left arm.
"""
import argparse
import logging
import threading
import time

import cv2
import requests

from feagi_device import FeagiDevice, add_arguments, start_logging
from mistyPy import Robot

HEAD = [(-9, 34.9), (-43, 43), (-89, 90)]  # up-down, tilt, left-right
ARMS = [(-89, 90), (-89, 90)]  # right, left


class Commands:
    """Misty answers slowly, so commands go out in the background and only the newest counts."""

    def __init__(self) -> None:
        self._waiting, self._lock = {}, threading.Lock()
        self._wake = threading.Event()
        threading.Thread(target=self._run, daemon=True).start()

    def send(self, what: str, function, *values) -> None:
        with self._lock:
            self._waiting[what] = (function, values)
        self._wake.set()

    def _run(self) -> None:
        while True:
            self._wake.wait()
            self._wake.clear()
            with self._lock:
                jobs, self._waiting = self._waiting, {}
            for function, values in jobs.values():
                try:
                    function(*values)
                except (requests.RequestException, AssertionError) as exc:
                    logging.warning("Misty did not take a command: %s", exc)


class Pictures:
    def __init__(self, misty: Robot) -> None:
        self.newest = None
        self._misty = misty
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self) -> None:
        while True:
            try:
                picture = self._misty.camera_rgb()
                if picture is not None:
                    self.newest = cv2.cvtColor(picture, cv2.COLOR_BGR2RGB)
            except (requests.RequestException, cv2.error) as exc:
                logging.debug("No picture: %s", exc)
                time.sleep(1)


def main() -> None:
    parser = argparse.ArgumentParser(description="Connect a Misty robot to FEAGI")
    parser.add_argument("--robot", required=True, metavar="ADDRESS",
                        help="Misty's address, such as 192.168.1.20 (see the Misty app)")
    parser.add_argument("--no-camera", action="store_true", help="Leave the camera out")
    add_arguments(parser)
    args = parser.parse_args()
    start_logging(args)

    device = FeagiDevice("misty", args)
    wheels = device.wheels(2)
    joints = device.servos(HEAD + ARMS, start=[0] * 5)
    camera = None if args.no_camera else device.camera()
    misty = Robot(args.robot)
    try:
        misty.changeLED(0, 0, 255)  # also shows that the address is right
    except requests.RequestException as exc:
        logging.error("Misty did not answer at %s: %s", args.robot, exc)
        raise SystemExit(1) from None
    commands, driving, shown = Commands(), (0, 0), None
    try:
        with device:
            pictures = Pictures(misty) if camera else None
            while device.tick():
                speeds = wheels.read()
                wanted = (round(speeds[0] * 100), round(speeds[1] * 100))
                if wanted != driving:
                    driving = wanted
                    commands.send("drive", *((misty.drive, *wanted) if any(wanted) else (misty.stop,)))
                moved, p = joints.read(), joints.positions
                if moved.keys() & {0, 1, 2}:
                    commands.send("head", misty.moveHeadDegrees, p[1], p[0], p[2], 100)
                if moved.keys() & {3, 4}:
                    commands.send("arms", misty.moveArmsDegrees, p[3], p[4])
                if pictures and pictures.newest is not None and pictures.newest is not shown:
                    shown = pictures.newest
                    camera.write(shown)
    finally:
        misty.stop()


if __name__ == "__main__":
    main()
