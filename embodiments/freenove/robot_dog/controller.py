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

Freenove robot dog on a Raspberry Pi: servos, eight lights, camera and the distance sensor.

Servo N is output N of the dog's servo board, from 18 to 162 degrees; the legs' numbers are in
Freenove's own guide. Nothing moves until a neuron asks for it. Lift the dog for the first try.
"""
import argparse
import logging
import threading
import time

import Adafruit_PCA9685
import cv2
import RPi.GPIO as GPIO

from feagi_device import FeagiDevice, add_arguments, start_logging
from Led import Color, Led

SERVOS = 16
LOWEST, HIGHEST = 18, 162
LIGHTS = 8
TRIGGER, ECHO = 27, 22
MAX_DISTANCE_CM = 300.0


class Dog:
    def __init__(self) -> None:
        GPIO.setwarnings(False)
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(TRIGGER, GPIO.OUT)
        GPIO.setup(ECHO, GPIO.IN)
        self.pwm = Adafruit_PCA9685.PCA9685()
        self.pwm.set_pwm_freq(50)
        self.led = Led()

    def move(self, servo: int, angle: float) -> None:
        self.pwm.set_pwm(servo, 0, round(102 + angle / 180 * 410))

    def light(self, index: int, on: bool) -> None:
        self.led.strip.setPixelColor(index, Color(255, 0, 0) if on else Color(0, 0, 0))
        self.led.strip.show()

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
        for index in range(LIGHTS):
            self.light(index, False)
        self.pwm.set_all_pwm(0, 0)  # the servos let go
        GPIO.cleanup()


class Pictures:
    def __init__(self, index: int) -> None:
        self.newest = None
        self._camera = cv2.VideoCapture(index)
        self.found = self._camera.isOpened()
        if self.found:
            threading.Thread(target=self._run, daemon=True).start()
        else:
            logging.warning("No camera %d. The dog works without it.", index)

    def _run(self) -> None:
        while True:
            ok, frame = self._camera.read()
            if ok:
                self.newest = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            time.sleep(0.01)


def main() -> None:
    parser = argparse.ArgumentParser(description="Connect a Freenove robot dog to FEAGI")
    parser.add_argument("--camera", type=int, default=0, help="Which camera (default: 0)")
    add_arguments(parser)
    args = parser.parse_args()
    start_logging(args)

    pictures, shown = Pictures(args.camera), None
    device = FeagiDevice("freenove_dog", args)
    servos = device.servos([(LOWEST, HIGHEST)] * SERVOS)
    lights = device.switches(LIGHTS)
    distance = device.levels("Proximity", 1)
    camera = device.camera() if pictures.found else None
    dog, lit = Dog(), []
    try:
        with device:
            while device.tick():
                for i, angle in servos.read().items():
                    dog.move(i, angle)
                on = lights.on()
                for i in set(on) ^ set(lit):
                    dog.light(i, i in on)
                lit = on
                distance.write_range(0, dog.distance_cm(), 0, MAX_DISTANCE_CM)
                if camera and pictures.newest is not None and pictures.newest is not shown:
                    shown = pictures.newest
                    camera.write(shown)
    finally:
        dog.stop()


if __name__ == "__main__":
    main()
