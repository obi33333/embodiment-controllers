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

Sound from a microphone. Low notes are left, high notes right, and louder is higher up.
Nothing is recorded or saved.
"""
import argparse
import logging

import numpy as np
import sounddevice as sd

from feagi_device import FeagiDevice, add_arguments, start_logging

BANDS, LOUDNESS = 64, 16  # width and height of the area
LOWEST_HZ, HIGHEST_HZ = 60.0, 12000.0
QUIET_DB, LOUD_DB = -70.0, -10.0
SAMPLES = 2048


def loudness_by_band(sound: np.ndarray, rate: float) -> np.ndarray:
    """How loud each band is, from 0 (quiet) to 1 (loud)."""
    window = np.hanning(len(sound))
    strength = np.abs(np.fft.rfft(sound * window)) * 2 / window.sum()
    notes = np.fft.rfftfreq(len(sound), 1 / rate)
    edges = np.geomspace(LOWEST_HZ, min(HIGHEST_HZ, rate / 2), BANDS + 1)
    loud = np.empty(BANDS)
    for i in range(BANDS):
        inside = strength[(notes >= edges[i]) & (notes < edges[i + 1])]
        # low bands are narrower than the measurement, so take the note next to them
        loud[i] = inside.max() if inside.size else strength[np.abs(notes - edges[i]).argmin()]
    decibel = 20 * np.log10(np.maximum(loud, 1e-9))
    return np.clip((decibel - QUIET_DB) / (LOUD_DB - QUIET_DB), 0, 1)


def picture(loud: np.ndarray) -> np.ndarray:
    """One voxel for each band that can be heard, at the height of its loudness."""
    voxels = np.zeros((BANDS, LOUDNESS, 1), np.float32)
    for band in np.flatnonzero(loud > 0):
        voxels[band, round(loud[band] * (LOUDNESS - 1)), 0] = 1
    return voxels


def main() -> None:
    parser = argparse.ArgumentParser(description="Send sound from a microphone to FEAGI")
    parser.add_argument("--microphone", type=int, help="Which one (default: the computer's own choice)")
    parser.add_argument("--list", action="store_true", help="Show the microphones and stop")
    add_arguments(parser)
    args = parser.parse_args()
    start_logging(args)
    if args.list:
        print(sd.query_devices())
        return

    device = FeagiDevice("microphone", args)
    area = device.grid(BANDS, LOUDNESS, 1)
    rate = float(sd.query_devices(args.microphone, "input")["default_samplerate"])
    sound = np.zeros(SAMPLES, np.float32)

    def heard(block, frames, _time, status) -> None:
        nonlocal sound
        if status:
            logging.debug("Microphone: %s", status)
        sound = np.concatenate([sound, block[:, 0]])[-SAMPLES:]

    with sd.InputStream(device=args.microphone, channels=1, samplerate=rate, callback=heard), device:
        while device.tick():
            area.write(picture(loudness_by_band(sound, rate)))


if __name__ == "__main__":
    main()
