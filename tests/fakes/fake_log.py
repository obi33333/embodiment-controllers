"""The simulated devices write what they were told to the file in FAKE_LOG."""
import json
import os
import threading

_lock = threading.Lock()


def log(*what):
    with _lock, open(os.environ.get("FAKE_LOG", os.devnull), "a", encoding="utf-8") as out:
        out.write(json.dumps(what) + "\n")
