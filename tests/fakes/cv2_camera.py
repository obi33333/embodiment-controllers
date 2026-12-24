"""Import this first and cv2.VideoCapture gives the simulated picture."""
import cv2

from fake_scene import picture


class Capture:
    def __init__(self, *_): pass
    def isOpened(self): return True  # noqa: N802
    def read(self): return True, picture()
    def set(self, *_): return True
    def release(self): pass


cv2.VideoCapture = Capture
