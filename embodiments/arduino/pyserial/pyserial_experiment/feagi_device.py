"""Connect a robot, board or sensor to FEAGI with a few lines.

    device = FeagiDevice("my_robot", args)
    wheels = device.wheels(2)
    distance = device.levels("Proximity", 1)
    device.connect()
    while device.tick():
        for i, speed in wheels.read().items():   # -1 full reverse .. 1 full forward
            robot.drive(i, speed)
        distance.write(0, robot.distance_cm() / 400)

FEAGI adds the areas a brain does not have yet. ``tick`` sends what was written,
takes the newest commands, keeps the pace, and connects again when FEAGI restarts
or loads another brain.

The original of this file is ``common/feagi_device.py``. Controllers carry a copy so
their folder works alone; ``python common/sync.py`` updates the copies.
"""
from __future__ import annotations

import argparse
import base64
import json
import logging
import struct
import time
import urllib.error
import urllib.request
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

logger = logging.getLogger("feagi_device")

# FEAGI's local setup accepts an all-zero 32-byte token (DummyAuth).
LOCAL_AUTH_TOKEN_B64 = base64.b64encode(bytes(32)).decode("ascii")
SERVO_LEVELS = 10
WHEEL_LEVELS = 9  # FEAGI's own depth for rotary motors; another number is refused
SENSOR_LEVELS = 10
# Commands arrive at the brain's rate, often slower than the loop runs.
CONNECT_TRIES = 8
HOLD_S = 0.25


class FeagiNotFound(RuntimeError):
    """FEAGI did not answer at the given address."""


def add_arguments(parser: argparse.ArgumentParser, rate_hz: float = 20.0) -> None:
    parser.add_argument("--ip", default="127.0.0.1", help="FEAGI's address (default: this computer)")
    parser.add_argument("--port", type=int, default=8000, help="FEAGI's API port (default: 8000)")
    parser.add_argument("--rate", type=float, default=rate_hz,
                        help="Updates per second (default: %(default)s)")
    parser.add_argument("--auth-token-b64", default=LOCAL_AUTH_TOKEN_B64, help=argparse.SUPPRESS)
    parser.add_argument("--verbose", action="store_true", help="Show more details")


def start_logging(args: argparse.Namespace) -> None:
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S")


def fetch_zmq_ports(host: str, api_port: int, timeout_s: float = 5.0) -> Dict[str, int]:
    try:
        info = _get(host, api_port, "network/connection_info", timeout_s)
    except (urllib.error.URLError, OSError, ValueError) as exc:
        raise FeagiNotFound(f"FEAGI did not answer at {host}:{api_port} ({exc}). "
                            "Start FEAGI first, or set --ip and --port.") from exc
    try:
        ports = info["zmq"]["ports"]
        return {name: int(ports[name]) for name in ("registration", "sensory", "motor")}
    except (KeyError, TypeError, ValueError) as exc:
        raise FeagiNotFound(f"FEAGI at {host}:{api_port} did not report its ZMQ ports. "
                            "Update FEAGI.") from exc


def make_agent_id(name: str, manufacturer: str = "feagi", version: int = 1, instance: int = 1) -> str:
    """The 48-byte descriptor FEAGI registers a controller with."""
    def field(text: str) -> bytes:
        return text.encode("ascii", "ignore")[:20].ljust(20, b"\x00")
    raw = struct.pack("<I", instance) + field(manufacturer) + field(name) + struct.pack("<I", version)
    return base64.b64encode(raw).decode("ascii")


def free_camera_group(host: str, api_port: int, agent_id: str, cameras: int = 1) -> int:
    """First number for ``cameras`` cameras in a row that no other device has.

    Two devices on one vision area mix their pictures. A device with the name in ``agent_id``
    is this one before a restart, which gets its old number back.
    """
    def get(path: str):
        with urllib.request.urlopen(f"http://{host}:{api_port}/v1/{path}", timeout=5.0) as reply:
            return json.load(reply)

    me = base64.b64decode(agent_id)[24:44].rstrip(b"\x00").decode("ascii", "ignore")
    taken: Dict[int, str] = {}
    try:
        names = {agent: about.get("agent_name", "")
                 for agent, about in get("agent/capabilities/all").items()}
        for device in get("agent/registration_diff")["agents"]:
            name = names.get(device["agent_id"], "")
            # FEAGI drops everything from a device that has one area of another size.
            refused = any(area["live_dimensions"] != area["declared_dimensions"]
                          for area in device["areas"])
            if name == me or refused:
                continue
            for area in device["areas"]:
                raw = base64.b64decode(area["cortical_id"])
                if raw[:4] in (b"iimg", b"isvi"):
                    taken[raw[6]] = name or "another device"
    except (urllib.error.URLError, OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        logger.debug("FEAGI did not say which vision areas are in use: %s", exc)
    first = next((start for start in range(257 - cameras)
                  if not any(start + i in taken for i in range(cameras))), 0)
    if first:
        logger.warning("Vision number %s belongs to %s, so this camera uses number %d. Connect that "
                       "one to what should see it. (FEAGI keeps a device that crashed on its list for "
                       "a while. Restart FEAGI if that is what happened.)",
                       " and ".join(str(group) for group in sorted(taken)),
                       " and ".join(sorted(set(taken.values()))), first)
    return first


def add_serial_argument(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--serial", metavar="PORT",
                        help="Serial port, such as COM3 or /dev/ttyUSB0 (default: the only one)")


def find_serial_port(given: Optional[str]) -> str:
    """The port the user gave, or the only USB port there is. Ends the program if unclear."""
    if given:
        return given
    from serial.tools import list_ports

    ports = [p for p in list_ports.comports() if p.vid is not None]
    if len(ports) == 1:
        logger.info("Using %s (%s)", ports[0].device, ports[0].description)
        return ports[0].device
    if not ports:
        logger.error("No USB serial device found. Plug it in, or set --serial.")
    else:
        logger.error("Several serial devices found. Choose one with --serial: %s",
                     ", ".join(f"{p.device} ({p.description})" for p in ports))
    raise SystemExit(1)


def _get(host: str, port: int, path: str, timeout_s: float = 5.0) -> Any:
    with urllib.request.urlopen(f"http://{host}:{port}/v1/{path}", timeout=timeout_s) as reply:
        return json.load(reply)


def _clamp(value: float, low: float, high: float) -> float:
    value = float(value)
    if value != value:  # NaN
        return max(low, min(high, 0.0))
    return max(low, min(high, value))


class _Unit:
    """One FEAGI unit: a group of channels of the same kind."""

    prefix = ""  # first letters of its area ID in FEAGI

    def __init__(self, device: "FeagiDevice", group: int, count: int) -> None:
        if count < 1:
            raise ValueError("A unit needs at least one channel.")
        self.device, self.group, self.count = device, group, count

    @property
    def brain(self) -> Any:
        return self.device.brain

    def register(self) -> None:
        raise NotImplementedError

    def collect(self, now: float) -> None:
        """Take over the newest commands. Only outputs do something here."""

    def _check(self, channel: int) -> int:
        if not 0 <= int(channel) < self.count:
            raise IndexError(f"Channel {channel} does not exist, there are {self.count}.")
        return int(channel)


class Servos(_Unit):
    """Joints that go to a position. Values are in the ranges you give, such as degrees.

    The first voxel of a channel is the highest position, the last the lowest.
    """

    prefix = "opse"

    def __init__(self, device, group, ranges: Sequence[Tuple[float, float]],
                 start: Optional[Sequence[float]] = None) -> None:
        super().__init__(device, group, len(ranges))
        self.ranges = [(float(a), float(b)) for a, b in ranges]
        if any(a >= b for a, b in self.ranges):
            raise ValueError("Each range is (lowest, highest).")
        self.positions = [_clamp(s, *r) for s, r in
                          zip(start or [(a + b) / 2 for a, b in self.ranges], self.ranges)]
        self._new: Dict[int, float] = {}

    def register(self) -> None:
        self.brain.register_motor_groups(
            {self.group: {"positional_servo": [f"servo_{i}" for i in range(self.count)]}},
            z_neuron_resolution=SERVO_LEVELS)

    def collect(self, now: float) -> None:
        for (_, channel, mode), value in self.brain.read_decoded_motor_values(
                "positional_servo", self.group).items():
            if channel >= self.count:
                continue
            low, high = self.ranges[channel]
            if mode == "incremental":  # a step from where it is now
                target = self.positions[channel] + value * (high - low)
            else:
                target = low + value * (high - low)
            target = _clamp(target, low, high)
            if target != self.positions[channel]:
                self.positions[channel] = self._new[channel] = target

    def read(self) -> Dict[int, float]:
        """The joints that got a new position since the last call."""
        new, self._new = self._new, {}
        return new


class Wheels(_Unit):
    """Motors that turn at a speed from -1 (full reverse) to 1 (full forward)."""

    prefix = "omot"

    def __init__(self, device, group, count) -> None:
        super().__init__(device, group, count)
        self._speeds = {i: 0.0 for i in range(count)}
        self._heard = {i: 0.0 for i in range(count)}

    def register(self) -> None:
        self.brain.register_motor_groups(
            {self.group: {"rotary_motor": [f"motor_{i}" for i in range(self.count)]}},
            z_neuron_resolution=WHEEL_LEVELS)

    def collect(self, now: float) -> None:
        for (_, channel, _), value in self.brain.read_decoded_motor_values(
                "rotary_motor", self.group).items():
            if channel < self.count:
                self._speeds[channel], self._heard[channel] = _clamp(value, -1, 1), now
        for channel, heard in self._heard.items():
            if now - heard > HOLD_S:
                self._speeds[channel] = 0.0

    def read(self) -> Dict[int, float]:
        """Every motor's speed. A motor the brain stopped driving reads 0."""
        return dict(self._speeds)


class Switches(_Unit):
    """Things that are on while their neuron fires: pins, lights, tricks."""

    prefix = "omis"

    def __init__(self, device, group, count, rows: int = 1, depth: int = 1) -> None:
        super().__init__(device, group, count)
        self.rows, self.depth = rows, depth
        self._heard: Dict[Tuple[int, int, int], float] = {}
        self._pressed: Dict[Tuple[int, int, int], bool] = {}
        self._now = 0.0

    def register(self) -> None:
        self.brain.register_motor_misc_data(group=self.group, width=self.count,
                                            height=self.rows, depth=self.depth)

    def collect(self, now: float) -> None:
        self._now = now
        volume = self.brain.read_misc_data_this_frame(self.group)
        for x, y, z in zip(*volume.nonzero()):
            key = (int(x), int(y), int(z))
            if now - self._heard.get(key, -HOLD_S - 1) > HOLD_S:
                self._pressed[key] = True
            self._heard[key] = now

    def on(self) -> List[int]:
        """Columns that are on now."""
        return sorted({x for (x, _, _), at in self._heard.items() if self._now - at <= HOLD_S})

    def cells(self) -> List[Tuple[int, int]]:
        """(column, row) of everything on now, for example lights in a grid."""
        return sorted({k[:2] for k in self.voxels()})

    def voxels(self) -> List[Tuple[int, int, int]]:
        """(column, row, depth) of everything on now."""
        return sorted(k for k, at in self._heard.items() if self._now - at <= HOLD_S)

    def pressed(self) -> List[int]:
        """Columns that went from off to on since the last call, for one-time actions."""
        pressed, self._pressed = self._pressed, {}
        return sorted({x for x, _, _ in pressed})


class Levels(_Unit):
    """Sensors with a value from 0 to 1, such as ``Proximity``, ``Servo`` or ``MiscData``."""

    PREFIX = {"Proximity": "ipro", "Servo": "isvm", "Shock": "isho", "MiscData": "imis"}

    def __init__(self, device, group, kind: str, count: int) -> None:
        super().__init__(device, group, count)
        if kind not in self.PREFIX:
            raise ValueError(f"Unknown kind {kind!r}. Use one of {sorted(self.PREFIX)}.")
        self.kind, self.prefix = kind, self.PREFIX[kind]

    def register(self) -> None:
        self.brain.register_sensor_units({self.kind: self.count}, z_neuron_resolution=SENSOR_LEVELS,
                                         group_index_start=self.group)

    def write(self, channel: int, value: float) -> None:
        self.brain.write_sensor_scalar(unit_key=self.kind, group=self.group,
                                       channel_index=self._check(channel),
                                       scalar_0_1=_clamp(value, 0, 1))

    def write_range(self, channel: int, value: float, low: float, high: float) -> None:
        self.write(channel, (float(value) - low) / (high - low))


class Grid(_Unit):
    """An area of any size that you fill yourself: ``write(array)`` with (x, y, z) values 0 to 1."""

    prefix = "imis"

    def __init__(self, device, group, shape: Tuple[int, int, int]) -> None:
        super().__init__(device, group, 1)
        self.shape = tuple(int(v) for v in shape)

    def register(self) -> None:
        self.brain.register_sensor_units({"MiscData": 1}, z_neuron_resolution=SENSOR_LEVELS,
                                         group_index_start=self.group, misc_dimensions_xyz=self.shape)

    def write(self, values: Any) -> None:
        import numpy as np

        values = np.ascontiguousarray(values, dtype=np.float32)
        if values.shape != self.shape:
            raise ValueError(f"The area is {self.shape}, the values are {values.shape}.")
        from feagi_rust_py_libs import connector_core

        self.brain._cache.sensor_misc_data_write(
            group=self.group, channel_index=0,
            data=connector_core.data_types.MiscData.new_from_array(values))


class Gauges(Grid):
    """Values without a kind of their own, such as a battery. One column each; the first voxel is
    the highest value, as in every other sensor."""

    def __init__(self, device, group, count: int) -> None:
        super().__init__(device, group, (count, 1, SENSOR_LEVELS))
        self._levels: Dict[int, int] = {}

    def write_range(self, channel: int, value: float, low: float, high: float) -> None:
        import numpy as np

        if not 0 <= channel < self.shape[0]:
            raise IndexError(f"Channel {channel} does not exist, there are {self.shape[0]}.")
        part = _clamp((float(value) - low) / (high - low), 0, 1)
        self._levels[channel] = round((1 - part) * (SENSOR_LEVELS - 1))
        values = np.zeros(self.shape, np.float32)
        for column, level in self._levels.items():
            values[column, 0, level] = 1
        self.write(values)


class Motion(_Unit):
    """Accelerometer and gyroscope. Each value is divided by the range you give."""

    prefix = "irim"

    def __init__(self, device, group, acc_range: float, gyro_range: float) -> None:
        super().__init__(device, group, 1)
        self.acc_range, self.gyro_range = float(acc_range), float(gyro_range)
        self._acc = self._gyro = (0.0, 0.0, 0.0)

    def register(self) -> None:
        self.brain.register_sensor_units({"RawIMU": 1}, z_neuron_resolution=SENSOR_LEVELS,
                                         group_index_start=self.group)

    def write(self, acc: Optional[Iterable[float]] = None, gyro: Optional[Iterable[float]] = None) -> None:
        if acc is not None:
            self._acc = self._scale(acc, self.acc_range)
        if gyro is not None:
            self._gyro = self._scale(gyro, self.gyro_range)
        self.brain.write_sensor_raw_imu(group=self.group, channel_index=0, accelerometer_xyz=self._acc,
                                        gyroscope_xyz=self._gyro, magnetometer_xyz=(0.0, 0.0, 0.0))

    @staticmethod
    def _scale(values: Iterable[float], limit: float) -> Tuple[float, float, float]:
        x, y, z = (_clamp(float(v) / limit, -1, 1) for v in values)
        return x, y, z


class Camera(_Unit):
    """A camera. Uses the simple vision area a brain has, or adds one."""

    prefix = "iimg"

    def __init__(self, device, group, size: int) -> None:
        super().__init__(device, group, 1)
        self.size = (size, size)

    def register(self) -> None:
        found = self.device.area_sizes().get(("iimg", self.group))
        if found:
            self.size = (found[0], found[1])
        self.brain.register_sensor_units({"Vision": 1}, z_neuron_resolution=SENSOR_LEVELS,
                                         group_index_start=self.group, image_resolution_xy=self.size)

    def write(self, frame_rgb: Any) -> Any:
        """Send a picture (height x width x 3, RGB). It is cut to the middle and resized.
        Gives back what the brain gets."""
        import numpy as np

        height, width = frame_rgb.shape[:2]
        out_w, out_h = self.size
        scale = min(width / out_w, height / out_h)
        cut_w, cut_h = out_w * scale, out_h * scale
        xs = ((width - cut_w) / 2 + (np.arange(out_w) + 0.5) * scale).astype(int).clip(0, width - 1)
        ys = ((height - cut_h) / 2 + (np.arange(out_h) + 0.5) * scale).astype(int).clip(0, height - 1)
        small = np.ascontiguousarray(frame_rgb[ys][:, xs, :3], dtype=np.uint8)
        self.brain.write_sensor_vision_frame(group=self.group, channel_index=0, frame_rgb=small)
        return small


class FeagiDevice:
    def __init__(self, name: str, args: argparse.Namespace) -> None:
        self.name, self.args = name, args
        self.units: List[_Unit] = []
        self.brain: Any = None
        self._monitor: Any = None
        self._next = self._last_health = 0.0
        self._send_failed = False

    # What the device has. Groups count up per kind, so two of a kind stay apart.
    def servos(self, ranges, start=None) -> Servos:
        return self._add(Servos(self, self._group("opse"), ranges, start))

    def wheels(self, count: int) -> Wheels:
        return self._add(Wheels(self, self._group("omot"), count))

    def switches(self, count: int, rows: int = 1, depth: int = 1) -> Switches:
        return self._add(Switches(self, self._group("omis"), count, rows, depth))

    def levels(self, kind: str, count: int) -> Levels:
        return self._add(Levels(self, self._group(Levels.PREFIX.get(kind, "")), kind, count))

    def grid(self, width: int, height: int, depth: int) -> Grid:
        return self._add(Grid(self, self._group("imis"), (width, height, depth)))

    def gauges(self, count: int) -> Gauges:
        return self._add(Gauges(self, self._group("imis"), count))

    def motion(self, acc_range: float, gyro_range: float) -> Motion:
        return self._add(Motion(self, self._group("irim"), acc_range, gyro_range))

    def camera(self, size: int = 64) -> Camera:
        return self._add(Camera(self, self._group("iimg"), size))

    def _group(self, prefix: str) -> int:
        return sum(1 for unit in self.units if unit.prefix == prefix)

    def _add(self, unit):
        if self.brain is not None:
            raise RuntimeError("Add everything before connect().")
        self.units.append(unit)
        return unit

    def area_sizes(self) -> Dict[Tuple[str, int], Tuple[int, int, int]]:
        """Size of every input and output area in the brain, by kind and group."""
        sizes = {}
        geometry = _get(self.args.ip, self.args.port, "cortical_area/cortical_area/geometry")
        for area_id, area in geometry.items():
            try:
                raw = base64.b64decode(area_id, validate=True)
            except ValueError:
                continue
            if len(raw) == 8 and raw[:1] in b"io":
                key = (raw[:4].decode("ascii", "replace"), raw[6])
                sizes[key] = tuple(int(v) for v in area["cortical_dimensions"])
        return sizes

    def connect(self) -> None:
        if not self.units:
            raise RuntimeError("The device has no inputs or outputs yet.")
        ports = fetch_zmq_ports(self.args.ip, self.args.port)
        from feagi.pns import brain_output
        from feagi.pns.health_monitor import FeagiHealthMonitor

        self.brain = brain_output
        brain_output.configure(
            agent_id=make_agent_id(self.name), feagi_host=self.args.ip,
            feagi_registration_port=ports["registration"], feagi_sensory_port=ports["sensory"],
            feagi_motor_port=ports["motor"], transport="zmq", feagi_connection_timeout_ms=5000,
            feagi_registration_retries=5, feagi_heartbeat_interval_s=5.0,
            feagi_api_port=self.args.port, feagi_http_timeout_s=10.0,
            auth_token_b64=self.args.auth_token_b64)
        cameras = [unit for unit in self.units if isinstance(unit, Camera)]
        if cameras:
            first = free_camera_group(self.args.ip, self.args.port, make_agent_id(self.name), len(cameras))
            for number, camera in enumerate(cameras):
                camera.group = first + number
        for unit in self.units:
            unit.register()
        self._first_connection()
        self._monitor = FeagiHealthMonitor(
            feagi_api_host=self.args.ip, feagi_api_port=self.args.port, fetch_timeout_ms=1000,
            cooldown_ms=2000, max_consecutive_failures=30, trigger_on_session_changed=True,
            trigger_on_genome_changed=True, trigger_on_genome_load_completed=True,
            trigger_on_back_online=True, trigger_on_brain_ready=False,
            trigger_on_transport_send_failed=True)
        self._next = time.monotonic()
        logger.info("%s is connected to FEAGI. Ctrl+C stops.", self.name)
        self._warn_about_missing()

    def _first_connection(self) -> None:
        """FEAGI refuses for some seconds after it lost a device or loaded another brain."""
        for tries_left in reversed(range(CONNECT_TRIES)):
            try:
                return self.brain.connect()
            except RuntimeError as exc:
                if not tries_left:
                    raise
                logger.info("FEAGI is not ready (%s). Trying again...", exc)
                time.sleep(2)

    def _warn_about_missing(self) -> None:
        """FEAGI refuses a device only in its own log, so look whether its areas are there."""
        wanted = {(unit.prefix, unit.group) for unit in self.units}
        missing = wanted
        for _ in range(10):
            try:
                missing = wanted - set(self.area_sizes())
            except (urllib.error.URLError, OSError, ValueError):
                pass
            if not missing:
                return
            time.sleep(0.5)
        logger.warning("The brain has no area for: %s. FEAGI may have refused the device because "
                       "one of its areas has another size in this brain. FEAGI's log says which.",
                       ", ".join(f"{kind} {group}" for kind, group in sorted(missing)))

    def tick(self) -> bool:
        """Send, receive and wait for the next round. Always True, for ``while device.tick()``."""
        now = time.monotonic()
        if now - self._last_health >= 1.0:
            self._last_health = now
            self._check_health(now)
        try:
            self.brain.flush_sensory_bytes()
            self.brain.drain_motor_frames()
            self._send_failed = False
        except Exception as exc:  # noqa: BLE001 - the monitor connects again
            if not self._send_failed:
                logger.warning("FEAGI does not answer: %s", exc)
            self._send_failed = True
        now = time.monotonic()
        for unit in self.units:
            unit.collect(now)
        self._next = max(self._next + 1.0 / self.args.rate, now)
        time.sleep(max(0.0, self._next - now))
        return True

    def _check_health(self, now: float) -> None:
        try:
            decision = self._monitor.tick(now_ms=int(now * 1000)).decision
        except Exception as exc:  # noqa: BLE001 - FEAGI may be restarting
            logger.debug("Health check failed: %s", exc)
            return
        if decision is None or not decision.is_attempt_now():
            return
        logger.info("FEAGI changed (%s). Reconnecting...", decision.reason)
        try:
            self.brain.reconnect(reason=decision.reason)
            self._monitor.record_attempt_succeeded()
            logger.info("Reconnected.")
        except Exception as exc:  # noqa: BLE001
            self._monitor.record_attempt_failed()
            logger.warning("Could not reconnect yet: %s", exc)

    def __enter__(self) -> "FeagiDevice":
        """``with device:`` connects, and ends cleanly on Ctrl+C or when there is no FEAGI."""
        try:
            self.connect()
        except FeagiNotFound as exc:
            self.close()
            logger.error("%s", exc)
            raise SystemExit(1) from None
        except BaseException:
            self.close()
            raise
        return self

    def __exit__(self, kind, value, trace) -> bool:
        self.close()
        if kind is KeyboardInterrupt:
            logger.info("Stopping.")
            return True
        return False

    def close(self) -> None:
        if self.brain is not None:
            try:
                self.brain.disconnect()
            except Exception:  # noqa: BLE001 - already gone
                pass
