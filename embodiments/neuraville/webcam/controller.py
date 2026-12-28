#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""FEAGI webcam controller: sends camera pictures into a brain.

    camera / video file / image / screen -> this controller -> FEAGI vision areas

``python controller.py`` is enough for the first webcam and a FEAGI on this
computer. The controller uses the vision area the brain already has. If the brain
has none, it adds a simple one: a single area showing the whole picture.

Copyright 2026 Neuraville Inc.
"""
from __future__ import annotations

import argparse
import logging
import os
import sys
import threading
import time
import urllib.error
from dataclasses import replace
from typing import Any, List, Optional, Tuple

import cv2
import numpy as np

from feagi_connection import (
    LOCAL_AUTH_TOKEN_B64,
    FeagiNotFound,
    fetch_zmq_ports,
    free_camera_group,
    make_agent_id,
    pick,
)
from vision_areas import (
    NEW_SEGMENTED,
    Vision,
    fetch_geometry,
    fetch_wired,
    find_vision,
    new_simple,
    register,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                    datefmt="%H:%M:%S")
logger = logging.getLogger("webcam")

DEFAULT_SIZE = 64          # width and height of a new simple vision area
DEFAULT_CENTER = 0.34      # segmented vision: nine parts of about the same size
FIRST_FRAME_TIMEOUT_S = 15.0


# --- picture sources ---------------------------------------------------------

class SourceError(RuntimeError):
    """A camera, file or screen that could not be opened."""


class CameraSource:
    """A webcam, given by number (0, 1, ...) or by path or stream address."""

    paced = False  # the camera sets the pace

    def __init__(self, device: str) -> None:
        self.name = f"camera {device}"
        target: Any = int(device) if device.isdigit() else device
        # DirectShow opens in about a second; the Windows default can take 20.
        if os.name == "nt" and isinstance(target, int):
            self._capture = cv2.VideoCapture(target, cv2.CAP_DSHOW)
        else:
            self._capture = cv2.VideoCapture(target)
        if not self._capture.isOpened():
            raise SourceError(
                f"Could not open {self.name}. Check that it is plugged in and that no "
                "other program is using it, or try another number with --device."
            )

    def read(self) -> Optional[np.ndarray]:
        ok, frame = self._capture.read()
        return frame if ok else None

    def close(self) -> None:
        self._capture.release()


class VideoSource(CameraSource):
    """A video file or GIF, played at its own speed."""

    paced = True

    def __init__(self, path: str, loop: bool) -> None:
        if not os.path.isfile(path):
            raise SourceError(f"There is no file at {path}.")
        self.name = os.path.basename(path)
        self._loop = loop
        self._capture = cv2.VideoCapture(path)
        if not self._capture.isOpened():
            raise SourceError(f"{path} is not a video this computer can read.")
        fps = self._capture.get(cv2.CAP_PROP_FPS)
        self.fps = fps if 1.0 <= fps <= 240.0 else 25.0

    def read(self) -> Optional[np.ndarray]:
        frame = super().read()
        if frame is None and self._loop:
            self._capture.set(cv2.CAP_PROP_POS_FRAMES, 0)
            frame = super().read()
        return frame


class ImageSource:
    """One picture, sent again and again."""

    paced = True
    fps = 10.0

    def __init__(self, path: str) -> None:
        if not os.path.isfile(path):
            raise SourceError(f"There is no file at {path}.")
        # imdecode, because imread cannot open non-English file names on Windows.
        self._frame = cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_COLOR)
        if self._frame is None:
            raise SourceError(f"{path} is not a picture this computer can read.")
        self.name = os.path.basename(path)

    def read(self) -> Optional[np.ndarray]:
        return self._frame

    def close(self) -> None:
        pass


class ScreenSource:
    """What is on a monitor."""

    paced = True
    fps = 30.0

    def __init__(self, monitor: int) -> None:
        try:
            import mss
        except ImportError as exc:
            raise SourceError("Sending the screen needs one more package: pip install mss") from exc
        self._mss = mss
        self._sct = None  # mss must be opened by the thread that uses it
        with mss.mss() as sct:
            count = len(sct.monitors) - 1
        if not 1 <= monitor <= count:
            raise SourceError(f"There is no monitor {monitor}. This computer has {count}.")
        self._monitor = monitor
        self.name = f"monitor {monitor}"

    def read(self) -> Optional[np.ndarray]:
        if self._sct is None:
            self._sct = self._mss.mss()
        shot = np.asarray(self._sct.grab(self._sct.monitors[self._monitor]))
        return shot[:, :, :3]

    def close(self) -> None:
        pass


class NewestFrame:
    """Reads a source in the background and keeps only its newest picture.

    Without this, pictures queue up in the camera driver and the brain sees the past.
    """

    def __init__(self, source: Any) -> None:
        self.source = source
        self.ended = False
        self._lock = threading.Lock()
        self._frame: Optional[np.ndarray] = None
        self._count = 0
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self) -> None:
        misses = 0
        due = time.monotonic()
        while not self._stop.is_set():
            frame = self.source.read()
            if frame is None:
                misses += 1
                if self.source.paced or misses > 100:  # end of file, or camera unplugged
                    self.ended = True
                    return
                time.sleep(0.02)
                continue
            misses = 0
            with self._lock:
                self._frame = frame
                self._count += 1
            if self.source.paced:
                due = max(due + 1.0 / self.source.fps, time.monotonic() - 0.5)
                self._stop.wait(max(0.0, due - time.monotonic()))

    def get(self) -> Tuple[int, Optional[np.ndarray]]:
        with self._lock:
            return self._count, self._frame

    def close(self) -> None:
        self._stop.set()
        self._thread.join(timeout=2.0)
        self.source.close()


# --- pictures ----------------------------------------------------------------

def choose_vision(wanted: str, size: Optional[int], existing: Optional[Vision],
                  center: float = DEFAULT_CENTER) -> Vision:
    """Follow the flags, then the brain, then the default (simple vision)."""
    if existing is not None and size is None and wanted in ("auto", existing.mode):
        return replace(existing, center=center)
    if wanted == "segmented":
        return replace(NEW_SEGMENTED, center=center)
    return new_simple(size or DEFAULT_SIZE)


def fit(frame: np.ndarray, width: int, height: int, mirror: bool) -> np.ndarray:
    """Cut the middle of a BGR picture to the area's shape, scale it, make it RGB."""
    if frame.ndim == 2:
        frame = cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR)
    have_h, have_w = frame.shape[:2]
    cut_w = min(have_w, max(1, round(have_h * width / height)))
    cut_h = min(have_h, max(1, round(have_w * height / width)))
    x, y = (have_w - cut_w) // 2, (have_h - cut_h) // 2
    frame = frame[y:y + cut_h, x:x + cut_w, :3]
    frame = cv2.resize(frame, (width, height), interpolation=cv2.INTER_AREA)
    if mirror:
        frame = cv2.flip(frame, 1)
    return cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)


# --- running -----------------------------------------------------------------

def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Send a webcam, video, picture or screen into a FEAGI brain.")
    what = p.add_mutually_exclusive_group()
    what.add_argument("--device", default="0",
                      help="Camera number, or several like 0,1 (default: 0)")
    what.add_argument("--video", help="Play a video file or GIF instead")
    what.add_argument("--image", help="Send one picture instead")
    what.add_argument("--screen", type=int, nargs="?", const=1, metavar="MONITOR",
                      help="Send a monitor instead (default: 1)")
    p.add_argument("--loop", action="store_true", help="Repeat the video")
    p.add_argument("--mirror", action="store_true", help="Flip left and right")
    p.add_argument("--vision", choices=("auto", "simple", "segmented"), default="auto",
                   help="simple: one area. segmented: 3x3 areas, sharp in the middle. "
                        "auto: what the brain has, or simple (default)")
    p.add_argument("--size", type=int,
                   help=f"Width and height of a new simple area (default: {DEFAULT_SIZE})")
    p.add_argument("--center", type=float, default=DEFAULT_CENTER,
                   help="Segmented vision: how much of the width the middle part shows, "
                        f"0.1 to 1 (default: {DEFAULT_CENTER}, nine equal parts)")
    p.add_argument("--fps", type=float, default=15.0,
                   help="Most pictures to send per second (default: 15)")
    p.add_argument("--preview", action="store_true", help="Show what the brain gets")
    p.add_argument("--ip", default="127.0.0.1", help="FEAGI address (default: this computer)")
    p.add_argument("--port", type=int, default=8000, help="FEAGI API port (default: 8000)")
    p.add_argument("--group", type=int,
                   help="Vision unit of the first camera (default: the first one that no other "
                        "device sends pictures to)")
    p.add_argument("--feagi-zmq-registration-port", type=int)
    p.add_argument("--feagi-zmq-sensory-port", type=int)
    p.add_argument("--feagi-zmq-motor-port", type=int)
    p.add_argument("--auth-token-b64",
                   default=os.environ.get("FEAGI_AUTH_TOKEN_B64") or LOCAL_AUTH_TOKEN_B64)
    args = p.parse_args(argv)
    if args.fps <= 0:
        p.error("--fps must be more than 0")
    if args.size is not None and not 4 <= args.size <= 512:
        p.error("--size must be from 4 to 512")
    if args.size is not None and args.vision == "segmented":
        p.error("--size is only for simple vision")
    if not 0.1 <= args.center <= 1.0:
        p.error("--center must be from 0.1 to 1")
    if args.group is not None and not 0 <= args.group <= 255:
        p.error("--group must be from 0 to 255")
    return args


def open_sources(args: argparse.Namespace) -> List[Any]:
    if args.video:
        return [VideoSource(args.video, args.loop)]
    if args.image:
        return [ImageSource(args.image)]
    if args.screen is not None:
        return [ScreenSource(args.screen)]
    opened: List[Any] = []
    try:
        for device in (part.strip() for part in args.device.split(",")):
            opened.append(CameraSource(device))
    except SourceError:
        for source in opened:
            source.close()
        raise
    return opened


def choose_visions(args: argparse.Namespace, cameras: int) -> List[Vision]:
    geometry = fetch_geometry(args.ip, args.port)
    wired = fetch_wired(args.ip, args.port)
    return [choose_vision(args.vision, args.size, find_vision(geometry, args.group + i, wired),
                          args.center)
            for i in range(cameras)]


def announce(readers: List[NewestFrame], visions: List[Vision]) -> None:
    for reader, vision in zip(readers, visions):
        logger.info("Sending %s to %s vision (%dx%d). Ctrl+C stops.",
                    reader.source.name, vision.mode, *vision.shape[:2])


def register_all(brain: Any, args: argparse.Namespace, visions: List[Vision]) -> None:
    for i, vision in enumerate(visions):
        register(brain, args.group + i, vision)
    brain._vision_units = [("camera", *v.picture_size, 3, "vision", args.group + i)
                           for i, v in enumerate(visions)]


def connect(args: argparse.Namespace, visions: List[Vision]):
    """Register the vision areas and connect. FEAGI adds the areas it does not have."""
    from feagi.pns import brain_output

    ports = fetch_zmq_ports(args.ip, args.port)
    brain_output.configure(
        agent_id=make_agent_id("webcam"),
        feagi_host=args.ip,
        feagi_registration_port=pick(args.feagi_zmq_registration_port, ports["registration"]),
        feagi_sensory_port=pick(args.feagi_zmq_sensory_port, ports["sensory"]),
        feagi_motor_port=pick(args.feagi_zmq_motor_port, ports["motor"]),
        transport="zmq",
        feagi_connection_timeout_ms=5000,
        feagi_registration_retries=5,
        feagi_heartbeat_interval_s=5.0,
        feagi_api_port=args.port,
        feagi_http_timeout_s=10.0,
        auth_token_b64=args.auth_token_b64,
    )
    register_all(brain_output, args, visions)
    brain_output.connect()
    return brain_output


def make_monitor(args: argparse.Namespace):
    """Notices when FEAGI restarts or loads another brain."""
    from feagi.pns.health_monitor import FeagiHealthMonitor

    return FeagiHealthMonitor(
        feagi_api_host=args.ip, feagi_api_port=args.port, fetch_timeout_ms=1000,
        cooldown_ms=2000, max_consecutive_failures=30,
        trigger_on_session_changed=True, trigger_on_genome_changed=True,
        trigger_on_genome_load_completed=True, trigger_on_back_online=True,
        trigger_on_brain_ready=False, trigger_on_transport_send_failed=True,
    )


def wait_for_first_frames(readers: List[NewestFrame]) -> None:
    deadline = time.monotonic() + FIRST_FRAME_TIMEOUT_S
    for reader in readers:
        while reader.get()[1] is None:
            if reader.ended or time.monotonic() > deadline:
                raise SourceError(f"No picture came from {reader.source.name}.")
            time.sleep(0.02)


def run(args: argparse.Namespace, readers: List[NewestFrame]) -> int:
    wait_for_first_frames(readers)
    if args.group is None:
        args.group = free_camera_group(args.ip, args.port, make_agent_id("webcam"), len(readers))
    visions = choose_visions(args, len(readers))
    brain = connect(args, visions)
    announce(readers, visions)
    monitor = make_monitor(args)
    sent = [0] * len(readers)
    total, last_report, last_health = 0, time.monotonic(), 0.0
    send_failed = False
    unfinished = ""  # why a reconnect that failed was needed; tried again every second
    while True:
        started = time.monotonic()
        if started - last_health >= 1.0:
            last_health = started
            try:
                decision = monitor.tick(now_ms=int(started * 1000)).decision
            except Exception as exc:  # noqa: BLE001 - FEAGI may be restarting
                logger.debug("Health check failed: %s", exc)
                decision = None
            if decision is not None and decision.is_attempt_now():
                unfinished = str(decision.reason)
                logger.info("FEAGI changed (%s). Reconnecting...", unfinished)
            if unfinished:
                try:
                    wanted = choose_visions(args, len(readers))
                    if wanted != visions:  # another brain, with other vision areas
                        # A reconnect would announce the old areas again. Start over instead.
                        brain.disconnect()
                        brain._cache = None
                        visions = []
                        brain = connect(args, wanted)
                        visions = wanted
                        announce(readers, visions)
                    else:
                        brain.reconnect(reason=unfinished)
                    monitor.record_attempt_succeeded()
                    send_failed, unfinished = False, ""
                    logger.info("Reconnected.")
                except Exception as exc:  # noqa: BLE001
                    monitor.record_attempt_failed()
                    logger.warning("Could not reconnect yet, trying again: %s", exc)
        fresh = False
        for i, (reader, vision) in enumerate(zip(readers, visions)):
            count, frame = reader.get()
            if frame is None or count == sent[i]:
                continue
            picture = fit(frame, *vision.picture_size, args.mirror)
            brain.write_sensor_vision_frame(group=args.group + i, channel_index=0,
                                            frame_rgb=picture)
            sent[i], fresh = count, True
            if args.preview:
                shown = cv2.resize(picture, (384, 384), interpolation=cv2.INTER_NEAREST)
                cv2.imshow(f"To the brain: {reader.source.name}",
                           cv2.cvtColor(shown, cv2.COLOR_RGB2BGR))
        if args.preview and cv2.waitKey(1) & 0xFF == 27:  # Esc
            return 0
        if fresh:
            try:
                brain.flush_sensory_bytes()
                total += 1
            except Exception as exc:  # noqa: BLE001 - the monitor reconnects
                if not send_failed:
                    logger.warning("FEAGI stopped taking pictures: %s", exc)
                send_failed = True
        elif all(reader.ended for reader in readers):
            logger.info("%s ended.", " and ".join(r.source.name for r in readers))
            return 0
        if started - last_report >= 10.0:
            logger.info("%.1f pictures per second", total / (started - last_report))
            total, last_report = 0, started
        time.sleep(max(0.001, 1.0 / args.fps - (time.monotonic() - started)))


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    readers: List[NewestFrame] = []
    try:
        fetch_zmq_ports(args.ip, args.port)  # say so before the camera turns on
        readers = [NewestFrame(source) for source in open_sources(args)]
        return run(args, readers)
    except (SourceError, FeagiNotFound, urllib.error.URLError) as exc:
        logger.error("%s", exc)
        return 1
    except KeyboardInterrupt:
        logger.info("Stopping.")
        return 0
    finally:
        for reader in readers:
            reader.close()
        if "feagi.pns" in sys.modules:
            try:
                sys.modules["feagi.pns"].brain_output.disconnect()
            except Exception:  # noqa: BLE001 - already gone
                pass


if __name__ == "__main__":
    sys.exit(main())
