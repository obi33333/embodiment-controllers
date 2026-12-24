import math
import time
from types import SimpleNamespace

_send = []


def init(args=None): pass
def shutdown(): pass
def create_node(name): return SimpleNamespace(create_subscription=lambda kind, topic, call, qos: _send.append(call))


def spin(node):
    """Something 0 m away at the start of the scan, nothing measured elsewhere."""
    while True:
        for call in _send:
            call(SimpleNamespace(ranges=[0.01] * 20 + [math.nan, 0.0, math.inf] * 333, range_max=5.0))
        time.sleep(0.05)
