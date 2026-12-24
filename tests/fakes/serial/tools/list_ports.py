import os
from types import SimpleNamespace


def comports():
    names = os.environ.get("FAKE_PORTS", "FAKE1").split(",")
    return [SimpleNamespace(device=n, description="Simulated device", vid=1) for n in names if n]
