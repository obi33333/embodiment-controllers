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

Start here for your own robot. Run it as it is: it is a pretend robot that shows every step.

Copy this folder, then change the parts marked TODO.
"""
import argparse
import logging
import math
import time

from feagi_device import FeagiDevice, add_arguments, start_logging


class MyRobot:
    """TODO: put your robot's own commands here."""

    def turn_wheel(self, wheel: int, speed: float) -> None:
        logging.info("Wheel %d: %.2f", wheel, speed)

    def move_arm(self, joint: int, degrees: float) -> None:
        logging.info("Joint %d: %.0f degrees", joint, degrees)

    def light(self, on: bool) -> None:
        logging.info("Light %s", "on" if on else "off")

    def distance_cm(self) -> float:
        return 50 + 50 * math.sin(time.monotonic())

    def stop(self) -> None:
        logging.info("Robot stopped")


def main() -> None:
    parser = argparse.ArgumentParser(description="Connect my robot to FEAGI")
    # TODO: your own settings, such as parser.add_argument("--robot", help="The robot's address")
    add_arguments(parser)  # --ip, --port and the other settings every controller has
    args = parser.parse_args()
    start_logging(args)

    # TODO: what your robot has. The brain gets one area for each line.
    device = FeagiDevice("my_robot", args)
    wheels = device.wheels(2)  # speeds from -1 to 1
    arm = device.servos([(0, 180), (-90, 90)])  # positions, each with its lowest and highest
    lamp = device.switches(1)  # on while its neuron fires
    distance = device.levels("Proximity", 1)  # a sensor
    # Also: device.motion(...), device.camera(), device.gauges(...), device.grid(...)

    robot, speeds, lit = MyRobot(), {}, False
    try:
        with device:  # connects, and says so if there is no FEAGI
            while device.tick():  # sends, receives and waits for the next round
                distance.write_range(0, robot.distance_cm(), 0, 100)
                for wheel, speed in wheels.read().items():
                    if speed != speeds.get(wheel, 0.0):
                        speeds[wheel] = speed
                        robot.turn_wheel(wheel, speed)
                for joint, degrees in arm.read().items():  # only the ones with a new position
                    robot.move_arm(joint, degrees)
                if bool(lamp.on()) != lit:
                    lit = not lit
                    robot.light(lit)
    finally:
        robot.stop()  # also after Ctrl+C or an error


if __name__ == "__main__":
    main()
