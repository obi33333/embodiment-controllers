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

Any robot in Webots. It looks at the robot's own devices and connects each kind it knows.

Position devices must have limits (minPosition, maxPosition) to become servos; motors without
limits become wheels. Devices of a kind are in the order of their names.
"""
import argparse
import logging
import math

import numpy as np
from controller import Robot

from feagi_device import FeagiDevice, add_arguments, start_logging

LIDAR_COLUMNS = 32
# Largest value of sensors that do not tell it themselves
ACC_RANGE, GYRO_RANGE = 20.0, 10.0  # m/s2, rad/s
SENSORS = ("Accelerometer", "Camera", "Compass", "DistanceSensor", "Gyro", "InertialUnit", "Lidar",
           "PositionSensor", "Radar", "TouchSensor")


def sort_devices(robot):
    """The robot's devices by kind, each sorted by name."""
    kinds = {}
    for i in range(robot.getNumberOfDevices()):
        device = robot.getDeviceByIndex(i)
        kind = type(device).__name__
        if kind == "Motor":
            kind = "wheel" if device.getMinPosition() == device.getMaxPosition() == 0 else "servo"
        kinds.setdefault(kind, []).append(device)
    for devices in kinds.values():
        devices.sort(key=lambda d: d.getName())
    return kinds


def joint_range(sensor):
    motor = sensor.getMotor()
    if motor is not None and motor.getMinPosition() != motor.getMaxPosition():
        return motor.getMinPosition(), motor.getMaxPosition()
    return -math.pi, math.pi


def distance_range(sensor):
    """A DistanceSensor's own lookup table says which values it gives."""
    table = sensor.getLookupTable()
    values = table[1::3]
    return (min(values), max(values)) if values and min(values) < max(values) else (0.0, 1000.0)


class WebotsRobot:
    def __init__(self, robot, device: FeagiDevice) -> None:
        self.robot = robot
        self.step = int(robot.getBasicTimeStep())
        self.kinds = kinds = sort_devices(robot)
        for kind in SENSORS:
            for sensor in kinds.get(kind, []):
                sensor.enable(self.step)
        self.wheels = self.servos = self.lights = None
        if "wheel" in kinds:
            self.wheels = device.wheels(len(kinds["wheel"]))
            for motor in kinds["wheel"]:
                motor.setPosition(math.inf)
                motor.setVelocity(0)
        if "servo" in kinds:
            ranges = [(m.getMinPosition(), m.getMaxPosition()) for m in kinds["servo"]]
            self.servos = device.servos(ranges, start=[0] * len(ranges))
        if "LED" in kinds:
            self.lights = device.switches(len(kinds["LED"]))
        self.senders = []
        self._add_sensors(device)

    def _add_sensors(self, device: FeagiDevice) -> None:
        kinds, send = self.kinds, self.senders.append
        for camera in kinds.get("Camera", []):
            send((self._send_picture, camera, device.camera()))
        accs, gyros = kinds.get("Accelerometer", []), kinds.get("Gyro", [])
        for i in range(max(len(accs), len(gyros))):
            pair = (accs[i] if i < len(accs) else None, gyros[i] if i < len(gyros) else None)
            send((self._send_motion, pair, device.motion(ACC_RANGE, GYRO_RANGE)))
        near = [(s, *distance_range(s)) for s in kinds.get("DistanceSensor", [])]
        if near:
            send((self._send_values, near, device.levels("Proximity", len(near))))
        for lidar in kinds.get("Lidar", []):
            send((self._send_lidar, lidar, device.levels("Proximity", LIDAR_COLUMNS)))
        joints = [(s, *joint_range(s)) for s in kinds.get("PositionSensor", [])]
        if joints:
            send((self._send_values, joints, device.levels("Servo", len(joints))))
        for unit in kinds.get("InertialUnit", []):
            send((self._send_axes, (unit.getRollPitchYaw, math.pi), device.gauges(3)))
        for compass in kinds.get("Compass", []):
            send((self._send_axes, (compass.getValues, 1.0), device.gauges(3)))
        touch = kinds.get("TouchSensor", [])
        if touch:
            send((self._send_touch, touch, device.levels("MiscData", len(touch))))
        radars = kinds.get("Radar", [])
        if radars:
            send((self._send_radar, radars, device.levels("Proximity", len(radars))))

    @staticmethod
    def _send_picture(camera, unit) -> None:
        image = camera.getImage()
        if image:
            bgra = np.frombuffer(image, np.uint8).reshape(camera.getHeight(), camera.getWidth(), 4)
            unit.write(bgra[:, :, 2::-1])

    @staticmethod
    def _send_motion(pair, unit) -> None:
        acc, gyro = pair
        unit.write(acc.getValues() if acc else None, gyro.getValues() if gyro else None)

    @staticmethod
    def _send_values(sensors, unit) -> None:
        for i, (sensor, low, high) in enumerate(sensors):
            value = sensor.getValue()
            if math.isfinite(value):  # nan until the first measurement
                unit.write_range(i, value, low, high)

    @staticmethod
    def _send_axes(source, unit) -> None:
        read, limit = source
        for i, value in enumerate(read()):
            if math.isfinite(value):
                unit.write_range(i, value, -limit, limit)

    @staticmethod
    def _send_lidar(lidar, unit) -> None:
        """The nearest thing in each of 32 directions, from left to right."""
        distances = np.array(lidar.getRangeImage()[:lidar.getHorizontalResolution()], float)
        farthest = lidar.getMaxRange()
        distances = np.nan_to_num(distances, nan=farthest, posinf=farthest, neginf=0)
        for i, part in enumerate(np.array_split(distances, LIDAR_COLUMNS)):
            unit.write_range(i, part.min() if part.size else farthest, 0, farthest)

    @staticmethod
    def _send_touch(sensors, unit) -> None:
        for i, sensor in enumerate(sensors):
            force = sensor.getValues() if sensor.getType() == 2 else [sensor.getValue()]
            unit.write(i, 1 if any(abs(f) > 0 for f in force) else 0)

    @staticmethod
    def _send_radar(radars, unit) -> None:
        for i, radar in enumerate(radars):
            targets = radar.getTargets()
            nearest = min((t.distance for t in targets), default=radar.getMaxRange())
            unit.write_range(i, nearest, 0, radar.getMaxRange())

    def move(self) -> None:
        if self.wheels:
            for i, speed in self.wheels.read().items():
                motor = self.kinds["wheel"][i]
                motor.setVelocity(speed * motor.getMaxVelocity())
        if self.servos:
            for i, position in self.servos.read().items():
                self.kinds["servo"][i].setPosition(position)
        if self.lights:
            on = self.lights.on()
            for i, light in enumerate(self.kinds["LED"]):
                light.set(int(i in on))

    def sense(self) -> None:
        for send, source, unit in self.senders:
            send(source, unit)


def main() -> None:
    parser = argparse.ArgumentParser(description="Connect a Webots robot to FEAGI")
    add_arguments(parser)
    args = parser.parse_args()
    start_logging(args)

    robot = Robot()
    args.rate = 1000.0 / robot.getBasicTimeStep()  # Webots sets the pace
    device = FeagiDevice("webots", args)
    ours = WebotsRobot(robot, device)
    logging.info("Found: %s", ", ".join(f"{len(d)} {k}" for k, d in sorted(ours.kinds.items())))
    robot.step(ours.step)  # the first measurement
    with device:
        while robot.step(ours.step) != -1:  # -1 when Webots closes
            ours.sense()
            device.tick()
            ours.move()


if __name__ == "__main__":
    main()
