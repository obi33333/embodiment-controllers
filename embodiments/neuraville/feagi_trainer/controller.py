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

Teach a brain to name pictures, and see how often it is right.

Name each picture (or short video) after the voxel that stands for it: 0-1-0.jpg is column 0,
row 1, depth 0. Add anything after a space or underscore for more pictures of the same thing,
such as 0-1-0_b.jpg. The brain sees the picture and the right voxel; in test mode it only sees
the picture. What fires in the output area is the brain's guess.

Open http://127.0.0.1:4001 to watch and to change the settings.
"""
import argparse
import logging
import re
import threading
import time
from collections import Counter
from pathlib import Path

import cv2
import numpy as np

import flask_server
from feagi_device import FeagiDevice, add_arguments, start_logging
from process_image import process_image

PICTURES = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
VIDEOS = {".mp4", ".avi", ".mov", ".mkv"}
LOCATION_SIZE = (32, 16)


def size(text: str):
    parts = tuple(int(v) for v in text.lower().split("x"))
    if len(parts) != 3 or min(parts) < 1:
        raise argparse.ArgumentTypeError("give three numbers, such as 10x10x1")
    return parts


def label_of(path: Path):
    """0-1-0_b.jpg -> (0, 1, 0)"""
    found = re.match(r"(\d+)-(\d+)-(\d+)(?=$|[ _])", path.stem)
    return tuple(int(v) for v in found.groups()) if found else None


def find_pictures(folder: str, labels) -> list:
    """(label, file) of every picture and video whose label fits in the area."""
    found = []
    for path in sorted(Path(folder).glob("*")):
        label = label_of(path) if path.suffix.lower() in PICTURES | VIDEOS else None
        if label and all(a < b for a, b in zip(label, labels)):
            found.append((label, path))
        elif label:
            logging.warning("%s does not fit in %dx%dx%d. See --labels.", path.name, *labels)
    return found


class Show:
    """The frames of one picture or video, as RGB."""

    def __init__(self, path: Path) -> None:
        self._video, self._frame = None, None
        if path.suffix.lower() in VIDEOS:
            self._video = cv2.VideoCapture(str(path))
        else:  # imread cannot open a path with special letters on Windows
            self._frame = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)

    def next(self):
        """BGR frame, or None if the file is broken. A video starts again at its end."""
        if self._video is not None:
            ok, frame = self._video.read()
            if not ok:
                self._video.set(cv2.CAP_PROP_POS_FRAMES, 0)
                ok, frame = self._video.read()
            return frame if ok else None
        return self._frame

    def close(self) -> None:
        if self._video is not None:
            self._video.release()


class Trainer:
    def __init__(self, device: FeagiDevice, labels, with_location: bool) -> None:
        self.device, self.labels = device, labels
        self.camera = device.camera()
        self.right_answer = device.grid(*labels)
        self.guesses = device.switches(*labels)
        self.location = device.switches(*LOCATION_SIZE) if with_location else None
        self.page = flask_server.latest_static

    def teach(self, label) -> None:
        values = np.zeros(self.labels, np.float32)
        if label is not None:
            values[label] = 1
        self.right_answer.write(values)

    def show(self, label, path: Path) -> None:
        """One picture, for as long as the page says; then count whether the guess was right."""
        page, show, heard = self.page, Show(path), Counter()
        page.image_id = "-".join(map(str, label))
        until = time.monotonic() + (page.image_display_duration or 0)
        while time.monotonic() < until and not page.feagi_controlled:
            frame = show.next()
            if frame is None:
                logging.warning("Could not open %s", path.name)
                show.close()
                return
            self._send(frame)
            self.teach(None if page.test_mode else label)
            self.device.tick()
            heard.update(self.guesses.voxels())
        show.close()
        if page.feagi_controlled:
            return
        guess = heard.most_common(1)[0][0] if heard else None
        page.feagi_image_id = "-".join(map(str, guess)) if guess else ""
        if guess is None:
            page.no_reply_count += 1
        elif guess == label:
            page.correct_count += 1
        else:
            page.incorrect_count += 1

    def gap(self) -> None:
        """Nothing to see between two pictures, so the brain can settle."""
        until = time.monotonic() + (self.page.image_gap_duration or 0)
        self.teach(None)
        while time.monotonic() < until:
            self._send(np.zeros((64, 64, 3), np.uint8))
            self.device.tick()

    def follow(self, pictures) -> None:
        """The brain chooses: show the picture of the voxel that fires."""
        guess = next(iter(self.guesses.voxels()), None)
        by_label = {}
        for label, path in pictures:
            by_label.setdefault(label, path)
        if guess is None or guess not in by_label:
            self.device.tick()
            return
        self.page.image_id = self.page.feagi_image_id = "-".join(map(str, guess))
        show = Show(by_label[guess])
        while self.page.feagi_controlled:
            frame = show.next()
            if frame is not None:
                self._send(frame)
            self.device.tick()
            wanted = self.guesses.voxels()
            if frame is None or (wanted and guess not in wanted):
                break
        show.close()

    def _send(self, frame) -> None:
        seen = self.camera.write(frame[:, :, ::-1])[:, :, ::-1]
        cells = self.location.cells() if self.location else []
        box = ({cell: 1 for cell in cells}, LOCATION_SIZE) if cells else ()
        flask_server.latest_image = process_image(seen, *box)
        flask_server.latest_raw_image = frame
        self.page.image_dimensions = f"{seen.shape[1]} x {seen.shape[0]}"
        self.page.raw_image_dimensions = f"{frame.shape[1]} x {frame.shape[0]}"

    def run(self) -> None:
        shown_all, complained = None, None
        while True:
            page = self.page
            pictures = find_pictures(page.image_path, self.labels)
            if not pictures and complained != page.image_path:
                complained = page.image_path
                logging.warning("No pictures like 0-1-0.jpg in %s", Path(page.image_path).resolve())
            if page.feagi_controlled:
                self.follow(pictures)
                continue
            settings = (page.image_path, page.loop, page.test_mode)
            if not pictures or (shown_all == settings and not page.loop):
                self.teach(None)
                self.device.tick()
                time.sleep(0.2)
                continue
            for label, path in pictures:
                if page.feagi_controlled or page.image_path != settings[0]:
                    break
                self.show(label, path)
                self.gap()
            shown_all = settings


def main() -> None:
    parser = argparse.ArgumentParser(description="Teach a brain to name pictures")
    parser.add_argument("--folder", default="images", help="Where the pictures are (default: images)")
    parser.add_argument("--labels", type=size, default="10x10x1",
                        help="Size of the areas that name a picture (default: 10x10x1)")
    parser.add_argument("--show-s", type=float, default=0.5, help="Seconds for each picture (default: 0.5)")
    parser.add_argument("--gap-s", type=float, default=0.0, help="Seconds between two pictures (default: 0)")
    parser.add_argument("--once", action="store_true", help="Show every picture once, then wait")
    parser.add_argument("--test", action="store_true", help="Do not tell the brain the right answer")
    parser.add_argument("--location", action="store_true",
                        help="Add an output area where the brain can point at a place in the picture")
    parser.add_argument("--page-port", type=int, default=4001, help="Port of the web page (default: 4001)")
    add_arguments(parser)
    args = parser.parse_args()
    start_logging(args)

    flask_server.apply_config_settings({
        "image_path": args.folder, "loop": not args.once, "test_mode": args.test, "feagi_controlled": False,
        "image_display_duration": args.show_s, "image_gap_duration": args.gap_s})
    device = FeagiDevice("trainer", args)
    trainer = Trainer(device, args.labels, args.location)
    with device:
        threading.Thread(target=flask_server.start_app, args=(args.page_port,), daemon=True).start()
        logging.info("Watch it at http://127.0.0.1:%d", args.page_port)
        trainer.run()


if __name__ == "__main__":
    main()
