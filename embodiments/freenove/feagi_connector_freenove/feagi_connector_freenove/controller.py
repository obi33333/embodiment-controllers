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

Freenove 4WD smart car on a Raspberry Pi: four wheels, two head servos, eight lights, camera,
three line sensors, the distance sensor and the battery.
"""
import argparse
import logging
import threading
import time

import cv2
import RPi.GPIO as GPIO

from .ADC import Adc
from .feagi_device import FeagiDevice, add_arguments, start_logging
from .Led import Color, Led
from .PCA9685 import PCA9685

# Two channels of the motor chip for each wheel: front left, back left, front right, back right
WHEELS = [(0, 1), (3, 2), (4, 5), (6, 7)]
FULL_SPEED = 4095
HEAD = [(8, 10, 170), (9, 76, 140)]  # channel, lowest and highest angle: left-right, up-down
LIGHTS = 8
LINE_SENSORS = [14, 15, 23]
TRIGGER, ECHO = 27, 22
MAX_DISTANCE_CM = 300.0
BATTERY_V = (6.4, 8.4)  # two cells, empty and full


class Car:
    def __init__(self) -> None:
        GPIO.setwarnings(False)
        GPIO.setmode(GPIO.BCM)
        for pin in LINE_SENSORS + [ECHO]:
            GPIO.setup(pin, GPIO.IN)
        GPIO.setup(TRIGGER, GPIO.OUT)
        self.pwm = PCA9685(0x40)
        self.pwm.setPWMFreq(50)
        self.led, self.adc = Led(), Adc()

    def drive(self, wheel: int, speed: float) -> None:
        backward, forward = WHEELS[wheel]
        duty = round(abs(speed) * FULL_SPEED)
        self.pwm.setMotorPwm(backward, duty if speed < 0 else 0)
        self.pwm.setMotorPwm(forward, duty if speed > 0 else 0)

    def look(self, servo: int, angle: float) -> None:
        channel = HEAD[servo][0]
        pulse = (angle + 10) / 0.09
        self.pwm.setServoPulse(channel, 2500 - pulse if servo == 0 else 500 + pulse)

    def light(self, index: int, on: bool) -> None:
        self.led.ledIndex(index, 255 if on else 0, 0, 0)

    def line(self) -> list:
        return [int(bool(GPIO.input(pin))) for pin in LINE_SENSORS]

    def battery_v(self) -> float:
        return self.adc.recvADC(2) * 3

    def distance_cm(self) -> float:
        """Time an echo. Nothing in front gives the largest distance."""
        GPIO.output(TRIGGER, GPIO.HIGH)
        time.sleep(0.00001)
        GPIO.output(TRIGGER, GPIO.LOW)
        limit = MAX_DISTANCE_CM * 60e-6
        start = time.perf_counter()
        while not GPIO.input(ECHO):
            if time.perf_counter() - start > limit:
                return MAX_DISTANCE_CM
        start = time.perf_counter()
        while GPIO.input(ECHO):
            if time.perf_counter() - start > limit:
                return MAX_DISTANCE_CM
        return min(MAX_DISTANCE_CM, (time.perf_counter() - start) * 17000)

    def stop(self) -> None:
        for wheel in range(len(WHEELS)):
            self.drive(wheel, 0)
        for index in range(LIGHTS):
            self.led.strip.setPixelColor(index, Color(0, 0, 0))
        self.led.strip.show()
        GPIO.cleanup()


class Background:
    """Reads slow things (camera, distance, battery) without holding up the wheels."""

    def __init__(self, read, pause_s: float) -> None:
        self.value = None
        self._read, self._pause = read, pause_s
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self) -> None:
        while True:
            try:
                self.value = self._read()
            except Exception as exc:  # noqa: BLE001 - a loose sensor must not stop the car
                logging.debug("Could not read: %s", exc)
            time.sleep(self._pause)


def open_camera(index: int):
    camera = cv2.VideoCapture(index)
    if not camera.isOpened():
        logging.warning("No camera %d. The car drives without it.", index)
        return None

    def read():
        ok, frame = camera.read()
        return cv2.cvtColor(frame, cv2.COLOR_BGR2RGB) if ok else None
    return read


def main() -> None:
    parser = argparse.ArgumentParser(description="Connect a Freenove car to FEAGI")
    parser.add_argument("--camera", type=int, default=0, help="Which camera (default: 0)")
    add_arguments(parser)
    args = parser.parse_args()
    start_logging(args)

    read_camera = open_camera(args.camera)
    device = FeagiDevice("freenove_car", args)
    wheels = device.wheels(len(WHEELS))
    head = device.servos([(low, high) for _, low, high in HEAD], start=[90, 90])
    lights = device.switches(LIGHTS)
    camera = device.camera() if read_camera else None
    line = device.levels("MiscData", len(LINE_SENSORS))
    battery = device.gauges(1)
    distance = device.levels("Proximity", 1)
    car = Car()
    speeds, lit = {}, []
    try:
        with device:
            for i, angle in enumerate(head.positions):
                car.look(i, angle)
            frames = Background(read_camera, 0.01) if read_camera else None
            echo = Background(car.distance_cm, 0.05)
            volts = Background(car.battery_v, 5)
            shown = None
            while device.tick():
                for i, speed in wheels.read().items():
                    if speed != speeds.get(i, 0.0):
                        speeds[i] = speed
                        car.drive(i, speed)
                for i, angle in head.read().items():
                    car.look(i, angle)
                on = lights.on()
                for i in set(on) ^ set(lit):
                    car.light(i, i in on)
                lit = on
                for i, value in enumerate(car.line()):
                    line.write(i, value)
                if echo.value is not None:
                    distance.write_range(0, echo.value, 0, MAX_DISTANCE_CM)
                if volts.value is not None:
                    battery.write_range(0, volts.value, *BATTERY_V)
                if frames and frames.value is not None and frames.value is not shown:
                    shown = frames.value
                    camera.write(shown)
    finally:
        car.stop()


if __name__ == "__main__":
    main()
