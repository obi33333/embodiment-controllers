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

Pin access for a Raspberry Pi.
"""
import RPi.GPIO as GPIO


def setup(inputs, outputs) -> None:
    GPIO.setmode(GPIO.BCM)
    for pin in inputs:
        GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_DOWN)
    for pin in outputs:
        GPIO.setup(pin, GPIO.OUT, initial=GPIO.LOW)


def write(pin: int, on: bool) -> None:
    GPIO.output(pin, GPIO.HIGH if on else GPIO.LOW)


def read(pin: int) -> int:
    return int(bool(GPIO.input(pin)))


def open_analog(channels: int):
    if not channels:
        return []
    from gpiozero import MCP3008

    return [MCP3008(channel=channel) for channel in range(channels)]


def clean_up() -> None:
    GPIO.cleanup()
