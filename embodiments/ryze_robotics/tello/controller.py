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

Ryze Tello drone over its own Wi-Fi.

Switches: 0 take off, 1 land, 2 flip forward, 3 flip back, 4 flip right, 5 flip left,
6 emergency: the motors stop at once and the drone falls.
Wheels: 0 right and left, 1 forward and back, 2 up and down, 3 turn right and left.
The drone lands when you stop this program.
"""
import argparse
import logging

from djitellopy import Tello

from feagi_device import FeagiDevice, add_arguments, start_logging

TAKE_OFF, LAND, EMERGENCY = 0, 1, 6
FLIPS = {2: "f", 3: "b", 4: "r", 5: "l"}
FLIP_BATTERY = 50  # the drone refuses to flip below this
MAX_HEIGHT_CM = 400
ACC_RANGE = 2000.0  # cm/s2, 2 g


class Pilot:
    def __init__(self, tello: Tello, speed: int) -> None:
        self.tello, self.speed = tello, speed
        self.flying, self.moving = False, False

    def trick(self, number: int, battery: float) -> None:
        if number == EMERGENCY:
            logging.warning("Emergency stop")
            self.tello.send_command_without_return("emergency")
            self.flying = False
        elif number == TAKE_OFF and not self.flying:
            self.tello.send_command_without_return("takeoff")
            self.flying = True
        elif number == LAND:
            self.land()
        elif number in FLIPS and self.flying:
            if battery >= FLIP_BATTERY:
                self.tello.send_command_without_return(f"flip {FLIPS[number]}")
            else:
                logging.info("Not flipping: the battery is at %d%%", battery)

    def steer(self, speeds) -> None:
        move = [round(speeds[i] * self.speed) for i in range(4)]
        if self.flying and (any(move) or self.moving):
            self.tello.send_rc_control(*move)
            self.moving = any(move)

    def land(self) -> None:
        if self.flying:
            self.tello.send_command_without_return("land")
            self.flying = False


def main() -> None:
    parser = argparse.ArgumentParser(description="Connect a Tello drone to FEAGI")
    parser.add_argument("--speed", type=int, default=50, choices=range(10, 101), metavar="10-100",
                        help="Top speed in percent (default: 50)")
    add_arguments(parser)
    args = parser.parse_args()
    start_logging(args)

    device = FeagiDevice("tello", args)
    tricks = device.switches(7)
    sticks = device.wheels(4)
    camera = device.camera()
    motion = device.motion(ACC_RANGE, 180)
    height = device.levels("Proximity", 1)
    battery = device.gauges(1)
    logging.info("Connecting to the drone. Join its Wi-Fi first.")
    tello = Tello()
    tello.connect()
    tello.streamon()
    pilot, shown = Pilot(tello, args.speed), None
    try:
        with device:
            pictures = tello.get_frame_read()
            while device.tick():
                state = tello.get_current_state()
                if state:
                    motion.write(acc=(state["agx"], state["agy"], state["agz"]),
                                 gyro=(state["pitch"], state["roll"], state["yaw"]))
                    height.write_range(0, state["tof"], 0, MAX_HEIGHT_CM)
                    battery.write_range(0, state["bat"], 0, 100)
                for number in tricks.pressed():
                    pilot.trick(number, state.get("bat", 0))
                pilot.steer(sticks.read())
                frame = pictures.frame
                if frame is not None and frame is not shown:
                    shown = frame
                    camera.write(frame)
    finally:
        pilot.land()
        tello.end()


if __name__ == "__main__":
    main()
