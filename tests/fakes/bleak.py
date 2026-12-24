import asyncio
import os
from types import SimpleNamespace

from fake_log import log

NAME = os.environ.get("FAKE_BLE", "FEAGI-microbit")
CUTEBOT = "BBC" in NAME
WRITE = "e95d0755" if "microbit" in NAME else "6e400003" if CUTEBOT else "6e400002"


class BleakScanner:
    @staticmethod
    async def find_device_by_filter(wanted, timeout=10):
        device = SimpleNamespace(name=NAME, address="00:00")
        return device if wanted(device, None) else None


class BleakClient:
    """Sends a gyro reading in two pieces, as Bluetooth does with long messages."""
    def __init__(self, device): self.is_connected = False
    async def connect(self): self.is_connected = True; log("connect")
    async def disconnect(self): self.is_connected = False; log("disconnect")

    async def write_gatt_char(self, char, data):
        text = data.decode("latin-1")
        log("ble", char, text if text.isprintable() else list(data))

    async def start_notify(self, char, callback):
        async def send():
            while self.is_connected and CUTEBOT:
                callback(None, bytearray(b"tf1000100020245099"))
                await asyncio.sleep(0.05)
            while self.is_connected:
                callback(None, bytearray(b"180.0,0."))
                await asyncio.sleep(0.03)
                callback(None, bytearray(b"0,0.0\r\n#"))
                await asyncio.sleep(0.03)
        self.task = asyncio.ensure_future(send())

    @property
    def services(self):
        return SimpleNamespace(get_characteristic=lambda uuid: uuid if uuid.startswith(WRITE) else None)
