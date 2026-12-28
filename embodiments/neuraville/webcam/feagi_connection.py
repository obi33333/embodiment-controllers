"""Find FEAGI's connection settings so a controller can start without them.

FEAGI reports its own ports at ``/v1/network/connection_info``. Only the API
address is needed to look them up. Any value given on the command line wins.
"""
from __future__ import annotations

import base64
import json
import logging
import struct
import urllib.error
import urllib.request
from typing import Dict, Optional

logger = logging.getLogger("feagi_connection")

# FEAGI's local setup accepts an all-zero 32-byte token (DummyAuth).
LOCAL_AUTH_TOKEN_B64 = base64.b64encode(bytes(32)).decode("ascii")


class FeagiNotFound(RuntimeError):
    """FEAGI did not answer at the given address."""


def fetch_zmq_ports(host: str, api_port: int, timeout_s: float = 5.0) -> Dict[str, int]:
    """Return FEAGI's ZMQ ports: ``registration``, ``sensory`` and ``motor``."""
    url = f"http://{host}:{api_port}/v1/network/connection_info"
    try:
        with urllib.request.urlopen(url, timeout=timeout_s) as reply:
            info = json.load(reply)
    except (urllib.error.URLError, OSError, ValueError) as exc:
        raise FeagiNotFound(
            f"FEAGI did not answer at {host}:{api_port} ({exc}). "
            "Start FEAGI first, or set --ip and --port."
        ) from exc
    try:
        ports = info["zmq"]["ports"]
        return {name: int(ports[name]) for name in ("registration", "sensory", "motor")}
    except (KeyError, TypeError, ValueError) as exc:
        raise FeagiNotFound(
            f"FEAGI at {host}:{api_port} did not report its ZMQ ports. "
            "Update FEAGI, or give the ports on the command line."
        ) from exc


def make_agent_id(name: str, manufacturer: str = "feagi",
                  version: int = 1, instance: int = 1) -> str:
    """Build the 48-byte agent descriptor FEAGI registers a controller with."""
    def field(text: str) -> bytes:
        clean = text.encode("ascii", "ignore")[:20]
        return clean.ljust(20, b"\x00")

    raw = struct.pack("<I", instance) + field(manufacturer) + field(name)
    raw += struct.pack("<I", version)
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


def pick(given: Optional[int], found: int) -> int:
    """The command line value if there is one, otherwise what FEAGI reported."""
    return found if given is None else given
