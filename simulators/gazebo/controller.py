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

A robot in Gazebo (the new one, started with ``gz sim``).

``--robot smart_car`` reads models/smart_car/robot.json, which says which topics the robot has.
Give the path of your own file for another robot.
"""
import argparse
import base64
import json
import logging
import math
import shutil
import subprocess
import threading
from pathlib import Path

import numpy as np

from feagi_device import FeagiDevice, add_arguments, start_logging

MODELS = Path(__file__).resolve().parent / "models"


class Topic:
    """The newest message of a topic, read in the background."""

    def __init__(self, gz: str, name: str) -> None:
        self.newest = None
        self._process = subprocess.Popen([gz, "topic", "-e", "-t", name, "--json-output"],
                                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self) -> None:
        for line in self._process.stdout:
            try:
                self.newest = json.loads(line)
            except ValueError:
                continue

    def take(self):
        message, self.newest = self.newest, None
        return message

    def close(self) -> None:
        self._process.terminate()


class Sender:
    """Publishing starts a program each time, so it runs beside the loop and skips old values."""

    def __init__(self, gz: str) -> None:
        self._gz, self._waiting = gz, {}
        self._lock, self._wake = threading.Lock(), threading.Event()
        threading.Thread(target=self._run, daemon=True).start()

    def send(self, topic: str, kind: str, message: str) -> None:
        with self._lock:
            self._waiting[topic] = (kind, message)
        self._wake.set()

    def _run(self) -> None:
        while True:
            self._wake.wait()
            self._wake.clear()
            with self._lock:
                jobs, self._waiting = self._waiting, {}
            running = [self.publish(topic, *job) for topic, job in jobs.items()]
            for process in running:
                process.wait()

    def publish(self, topic: str, kind: str, message: str) -> subprocess.Popen:
        return subprocess.Popen([self._gz, "topic", "-t", topic, "-m", kind, "-p", message],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def decode_picture(message) -> np.ndarray:
    pixels = np.frombuffer(base64.b64decode(message["data"]), np.uint8)
    height, width = int(message["height"]), int(message["width"])
    return pixels.reshape(height, width, -1)[:, :, :3]


def axes(message, part: str):
    values = message.get(part, {})
    return [float(values.get(axis, 0)) for axis in "xyz"]  # Gazebo leaves out zeros


def add_to_world(gz: str, settings: dict, folder: Path) -> None:
    """Put the robot into a world that is already open."""
    model = (folder / settings["model"]).as_posix()
    request = f'sdf_filename: "{model}" pose: {{position: {{z: 1}}}} allow_renaming: false'
    result = subprocess.run(
        [gz, "service", "-s", f"/world/{settings['world']}/create", "--reqtype",
         "gz.msgs.EntityFactory", "--reptype", "gz.msgs.Boolean", "--timeout", "3000", "--req",
         request], capture_output=True, text=True, check=False)
    if result.returncode or "true" not in result.stdout:
        logging.warning("Gazebo did not add the robot. Is world '%s' open, and is the robot "
                        "not in it yet? %s", settings["world"], result.stderr.strip())


def main() -> None:
    parser = argparse.ArgumentParser(description="Connect a Gazebo robot to FEAGI")
    parser.add_argument("--robot", default="smart_car",
                        help="A folder in models, or your own robot.json (default: smart_car)")
    parser.add_argument("--add", action="store_true", help="Put the robot into the open world first")
    add_arguments(parser)
    args = parser.parse_args()
    start_logging(args)
    file = MODELS / args.robot / "robot.json"
    file = file if file.exists() else Path(args.robot)
    if not file.is_file():
        parser.error(f"there is no robot {args.robot}")
    settings = json.loads(file.read_text(encoding="utf-8"))
    gz = shutil.which("gz")
    if gz is None:
        parser.error("Gazebo's program 'gz' was not found. Install Gazebo first")
    if args.add:
        add_to_world(gz, settings, file.parent)
    run(args, settings, gz)


def run(args, settings: dict, gz: str) -> None:
    device = FeagiDevice(settings["name"], args)
    motors, servos, drive = (settings.get(k, []) for k in ("wheels", "servos", "drive"))
    wheels = device.wheels(len(motors)) if motors else None
    joints = device.servos([(s["min"], s["max"]) for s in servos],
                           start=[s.get("start", 0) for s in servos]) if servos else None
    twists = [(d, device.wheels(2)) for d in drive]  # forward and back, turn left and right
    topics = []

    def listen(name: str, unit):
        topics.append((Topic(gz, name), unit))
        return topics[-1]
    cameras = [listen(name, device.camera()) for name in settings.get("cameras", [])]
    motions = [listen(name, device.motion(20, 10)) for name in settings.get("motion", [])]
    ranges = [(*listen(d["topic"], device.levels("Proximity", 1)), d["max"])
              for d in settings.get("distance", [])]
    sender, sent = Sender(gz), {}

    def publish(topic: str, kind: str, message: str) -> None:
        if sent.get(topic, None) != message:
            sent[topic] = message
            sender.send(topic, kind, message)
    try:
        with device:
            while device.tick():
                if wheels:
                    for i, speed in wheels.read().items():
                        publish(motors[i]["topic"], "gz.msgs.Double",
                                f"data: {round(speed * motors[i]['speed'], 4)}")
                if joints:
                    for i, position in joints.read().items():
                        publish(servos[i]["topic"], "gz.msgs.Double", f"data: {round(position, 4)}")
                for d, unit in twists:
                    speeds = unit.read()
                    publish(d["topic"], "gz.msgs.Twist",
                            f"linear: {{x: {round(speeds[0] * d['speed'], 4)}}}, "
                            f"angular: {{z: {round(speeds[1] * d['turn'], 4)}}}")
                for topic, unit in cameras:
                    message = topic.take()
                    if message:
                        unit.write(decode_picture(message))
                for topic, unit in motions:
                    message = topic.take()
                    if message:
                        unit.write(axes(message, "linearAcceleration"), axes(message, "angularVelocity"))
                for topic, unit, farthest in ranges:
                    message = topic.take()
                    if message and message.get("ranges"):
                        near = [float(str(r).replace("Infinity", "inf")) for r in message["ranges"]]
                        nearest = min((r for r in near if not math.isnan(r)), default=farthest)
                        unit.write_range(0, min(farthest, max(0.0, nearest)), 0, farthest)
    finally:
        for motor in motors:
            sender.publish(motor["topic"], "gz.msgs.Double", "data: 0").wait()
        for d in drive:
            sender.publish(d["topic"], "gz.msgs.Twist", "linear: {x: 0}, angular: {z: 0}").wait()
        for topic, _ in topics:
            topic.close()


if __name__ == "__main__":
    main()
