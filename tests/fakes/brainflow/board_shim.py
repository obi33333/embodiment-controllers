import enum

import numpy as np

from fake_log import log


class BoardIds(enum.IntEnum):
    MUSE_2_BOARD = 38


class BrainFlowInputParams: pass


class BoardShim:
    def __init__(self, board, params): self.ready = False
    @staticmethod
    def get_eeg_channels(board): return [1, 2, 3, 4]
    def prepare_session(self): self.ready = True; log("prepare")
    def start_stream(self): log("start")
    def is_prepared(self): return self.ready
    def release_session(self): log("release")

    def get_current_board_data(self, count):
        data = np.full((6, count), 800.0)  # a steady voltage must not matter
        data[2, -1] += 5000
        data[3, -1] -= 5000
        return data
