from fake_log import log


def Color(r, g, b): return r << 16 | g << 8 | b  # noqa: N802


class Adafruit_NeoPixel:  # noqa: N801
    def __init__(self, count, *_): self.count = count
    def begin(self): pass
    def show(self): pass
    def numPixels(self): return self.count  # noqa: N802
    def setPixelColor(self, i, color): log("light", i, color)  # noqa: N802
