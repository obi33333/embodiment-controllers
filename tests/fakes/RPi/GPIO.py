from fake_log import log

BCM, IN, OUT, LOW, HIGH, PUD_DOWN, PUD_UP = 11, 1, 0, 0, 1, 21, 22
_out = {}


def setmode(mode): log("setmode", mode)
def setwarnings(_): pass
def cleanup(*_): log("cleanup")
def setup(pin, mode, **_): log("setup", pin, mode)
def input(pin): return pin == 16  # noqa: A001


def output(pin, value):
    if _out.get(pin) != value:
        _out[pin] = value
        log("output", pin, value)
