"""A serial port with a simulated device behind it. FAKE_SERIAL is the text it keeps sending,
or ``firmata`` for an Arduino with the Firmata sketch."""
import os
import time

from fake_log import log


class SerialException(IOError):
    pass


class Serial:
    def __init__(self, port=None, baudrate=9600, timeout=None, **_):
        log("open", port, baudrate)
        self.feed = os.environ.get("FAKE_SERIAL", "")
        self.timeout, self._next, self._buffer = timeout, 0.0, b""
        self.is_open = True

    def _fill(self):
        now = time.monotonic()
        if self.feed and now >= self._next:
            self._next = now + 0.05
            if self.feed == "firmata":  # analog pin 0 at 512, digital pin 2 high
                self._buffer += bytes([0xE0, 0x00, 0x04, 0x90, 0x04, 0x00])
            else:
                self._buffer += self.feed.encode().decode("unicode_escape").encode()

    @property
    def in_waiting(self):
        self._fill()
        return len(self._buffer)

    def inWaiting(self):  # noqa: N802 - pyserial's old name
        return self.in_waiting

    def read(self, size=1):
        self._fill()
        out, self._buffer = self._buffer[:size], self._buffer[size:]
        return out

    def write(self, data):
        data = data.encode("latin-1") if isinstance(data, str) else bytes(data)
        log("write", data.decode("latin-1"))
        return len(data)

    def flush(self):
        pass

    def close(self):
        if self.is_open:
            log("close")
        self.is_open = False

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
