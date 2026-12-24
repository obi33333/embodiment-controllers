import threading
import time

import numpy as np

from fake_log import log


def query_devices(device=None, kind=None): return {"default_samplerate": 48000.0}


class InputStream:
    """A loud 1000 Hz tone."""
    def __init__(self, samplerate, callback, **_): self.rate, self.callback = samplerate, callback

    def __enter__(self):
        log("listen")
        self.on = True
        threading.Thread(target=self.run, daemon=True).start()

    def __exit__(self, *_): self.on = False

    def run(self):
        at = 0
        while self.on:
            t = (at + np.arange(512)) / self.rate
            self.callback(np.sin(2 * np.pi * 1000 * t).astype(np.float32)[:, None], 512, None, None)
            at += 512
            time.sleep(512 / self.rate)
