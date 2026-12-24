#!/usr/bin/env python
"""
Copyright 2016-2025 Neuraville Inc. All Rights Reserved.

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
==============================================================================

Interaxon Muse headband, or any other board BrainFlow knows (see --board).

One column for each electrode; the first voxel is the highest voltage.
"""
import argparse
import logging

from brainflow.board_shim import BoardIds, BoardShim, BrainFlowInputParams

from feagi_device import FeagiDevice, add_arguments, start_logging


def main() -> None:
    parser = argparse.ArgumentParser(description="Send brain waves (EEG) to FEAGI")
    parser.add_argument("--board", type=int, default=int(BoardIds.MUSE_2_BOARD),
                        help="BrainFlow's board number (default: Muse 2). -1 is a simulated one")
    parser.add_argument("--mac-address", default="", help="Only if several headbands are near")
    parser.add_argument("--serial", default="", help="Only for a board with a USB dongle")
    parser.add_argument("--range", type=float, default=200.0, metavar="MICROVOLT",
                        help="Largest voltage up and down (default: 200)")
    add_arguments(parser)
    args = parser.parse_args()
    start_logging(args)

    settings = BrainFlowInputParams()
    settings.mac_address, settings.serial_port = args.mac_address, args.serial
    channels = BoardShim.get_eeg_channels(args.board)
    device = FeagiDevice("eeg", args)
    voltages = device.gauges(len(channels))
    board = BoardShim(args.board, settings)
    logging.info("Connecting to the headband. Put it on.")
    try:
        board.prepare_session()
        board.start_stream()
        with device:
            while device.tick():
                samples = board.get_current_board_data(250)
                if samples.shape[1] == 0:
                    continue
                for i, channel in enumerate(channels):
                    values = samples[channel]
                    # electrodes have a large steady voltage of their own
                    voltages.write_range(i, values[-1] - values.mean(), -args.range, args.range)
    finally:
        if board.is_prepared():
            board.release_session()


if __name__ == "__main__":
    main()
