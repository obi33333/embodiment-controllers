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

UFACTORY Lite 6 arm over the network. Clear the emergency stop in UFACTORY Studio first.

Servos: joints 1 to 6, in degrees. Switches: 0 vacuum on, 1 vacuum off, 2 open and 3 close the gripper.
In Neurorobotics Studio, use the xArm Connector instead (platforms/xarm).
"""
import argparse
import logging

from xarm.wrapper import XArmAPI

from feagi_device import FeagiDevice, add_arguments, start_logging

# As before, joint 3 is kept near its folded side so the arm does not reach into itself.
JOINTS = [(-340, 340), (-100, 100), (-3, 280), (-340, 340), (-100, 100), (-340, 340)]
VACUUM_ON, VACUUM_OFF, OPEN, CLOSE = range(4)


def use_tool(arm: XArmAPI, number: int) -> None:
    if number in (VACUUM_ON, VACUUM_OFF):
        arm.set_vacuum_gripper(number == VACUUM_ON)
    elif number == OPEN:
        arm.open_lite6_gripper()
    elif number == CLOSE:
        arm.close_lite6_gripper()


def main() -> None:
    parser = argparse.ArgumentParser(description="Connect a Lite 6 arm to FEAGI")
    parser.add_argument("--robot", required=True, metavar="ADDRESS", help="The arm's address, such as 192.168.1.156")
    parser.add_argument("--speed", type=float, default=50, help="Degrees per second (default: 50)")
    add_arguments(parser)
    args = parser.parse_args()
    start_logging(args)

    device = FeagiDevice("lite6", args)
    joints = device.servos(JOINTS, start=[0] * len(JOINTS))
    tools = device.switches(4)
    angles = device.levels("Servo", len(JOINTS))
    arm = XArmAPI(args.robot)
    try:
        arm.motion_enable(enable=True)
        arm.set_mode(6)  # a new target replaces the old one, so the arm follows at once
        arm.set_state(0)
        code, now = arm.get_servo_angle()
        if code == 0:  # start from where the arm is, not with a jump
            joints.positions[:] = [min(max(a, low), high) for a, (low, high) in zip(now, JOINTS)]
        with device:
            warned = 0
            while device.tick():
                if joints.read():
                    arm.set_servo_angle(angle=list(joints.positions), speed=args.speed, wait=False)
                for number in tools.pressed():
                    use_tool(arm, number)
                code, now = arm.get_servo_angle()
                if code == 0:
                    for i, (low, high) in enumerate(JOINTS):
                        angles.write_range(i, now[i], low, high)
                if arm.error_code != warned:
                    warned = arm.error_code
                    if warned:
                        logging.error("The arm stopped with error %d. Clear it in UFACTORY Studio.", warned)
    finally:
        arm.set_state(4)  # stop
        arm.disconnect()


if __name__ == "__main__":
    main()
