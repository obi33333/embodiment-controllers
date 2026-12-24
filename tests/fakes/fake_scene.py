"""What every simulated camera sees: dark on the left, bright on the right."""
import numpy as np


def picture(width=320, height=240):
    image = np.zeros((height, width, 3), np.uint8)
    image[:, width // 2:] = 255
    return image
