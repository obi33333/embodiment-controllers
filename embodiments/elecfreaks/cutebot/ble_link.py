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

A Bluetooth LE connection that runs beside the FEAGI loop, so it never slows it down.

Shared by the Bluetooth controllers. Change it in ``common`` and run ``python common/sync.py``.
"""
import asyncio
import logging
import threading

from bleak import BleakClient, BleakScanner

# The serial service most boards have ("Nordic UART")
UART_WRITE = "6e400002-b5a3-f393-e0a9-e50e24dcca9e"
UART_NOTIFY = "6e400003-b5a3-f393-e0a9-e50e24dcca9e"


class BleLink:
    """``write`` uses the first characteristic of ``write_uuids`` that the device has."""

    def __init__(self, name: str, write_uuids=(UART_WRITE,), notify_uuid: str = "") -> None:
        self.name, self.write_uuids, self.notify_uuid = name, write_uuids, notify_uuid
        self.client, self._target = None, None
        self._received, self._lock = b"", threading.Lock()
        self._busy = None
        self._loop = asyncio.new_event_loop()
        threading.Thread(target=self._loop.run_forever, daemon=True).start()

    def _run(self, job, timeout: float):
        return asyncio.run_coroutine_threadsafe(job, self._loop).result(timeout)

    def open(self) -> None:
        self._run(self._open(), 40)

    async def _open(self) -> None:
        logging.info("Looking for %s over Bluetooth...", self.name)
        found = await BleakScanner.find_device_by_filter(
            lambda d, _: bool(d.name) and self.name.lower() in d.name.lower(), timeout=15)
        if found is None:
            raise SystemExit(f"No Bluetooth device named {self.name} found. Is it on, and not "
                             "connected to something else?")
        self.client = BleakClient(found)
        await self.client.connect()
        services = self.client.services
        self._target = next((c for c in map(services.get_characteristic, self.write_uuids) if c), None)
        if self._target is None:
            raise SystemExit(f"{found.name} does not understand these commands. Is it the right device, "
                             "with the right firmware?")
        if self.notify_uuid:
            await self.client.start_notify(self.notify_uuid, self._on_data)
        logging.info("Connected to %s", found.name)

    def _on_data(self, _characteristic, data: bytearray) -> None:
        with self._lock:
            self._received = (self._received + bytes(data))[-4096:]

    def read(self) -> bytes:
        """Everything that came in since the last call."""
        with self._lock:
            received, self._received = self._received, b""
        return received

    @property
    def ready(self) -> bool:
        """False while the last write or a new connection is still under way."""
        return self._busy is None or self._busy.done()

    def write(self, data: bytes) -> None:
        """Send without waiting. Connects again first if the device was gone."""
        self._busy = asyncio.run_coroutine_threadsafe(self._write(data), self._loop)

    async def _write(self, data: bytes) -> None:
        try:
            if not self.client.is_connected:
                logging.warning("%s is gone. Connecting again...", self.name)
                await self._open()
            await self.client.write_gatt_char(self._target, data)
        except (Exception, SystemExit) as exc:  # noqa: BLE001 - the next write tries again
            logging.warning("%s did not take a command: %s", self.name, exc)

    def close(self) -> None:
        if self.client is not None and self.client.is_connected:
            self._run(self.client.disconnect(), 10)
