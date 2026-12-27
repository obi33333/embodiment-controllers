"""Match a camera to the vision areas a brain already has.

FEAGI ignores a picture whose size or colours differ from the area it is meant
for, without an error. So look at the areas first and register the same shape.
"""
from __future__ import annotations

import base64
import json
import urllib.request
from dataclasses import dataclass
from typing import Any, Collection, Dict, Optional, Tuple

GROUP_BYTE = 6          # area ID: b"i" + type[3] + settings[2] + group + 0
SEGMENT_BYTE = 4        # its high half is the part of a segmented unit
CENTER_SEGMENT = 4
Shape = Tuple[int, int, int]  # width, height, colour channels


@dataclass(frozen=True)
class Vision:
    """How a camera is sent: ``simple`` (one area) or ``segmented`` (3x3 areas).

    ``shape`` is the simple area, or the centre one. ``outer`` is the eight around it.
    ``center`` is how much of the picture's width the centre one shows: a third gives
    nine equal parts, and at 1 the outer eight only see thin strips at the edge.
    """

    mode: str
    shape: Shape
    outer: Optional[Shape] = None
    center: float = 1.0

    @property
    def picture_size(self) -> Tuple[int, int]:
        """Width and height of the picture to hand to FEAGI."""
        if self.mode == "simple":
            return self.shape[0], self.shape[1]
        return max(256, self.shape[0]), max(256, self.shape[1])


NEW_SEGMENTED = Vision("segmented", (128, 128, 3), (32, 32, 1))  # FEAGI's standard sizes


def new_simple(side: int) -> Vision:
    return Vision("simple", (side, side, 3))


def fetch(host: str, port: int, path: str, timeout_s: float = 10.0) -> Dict[str, Any]:
    with urllib.request.urlopen(f"http://{host}:{port}/v1/{path}", timeout=timeout_s) as reply:
        return json.load(reply)


def fetch_geometry(host: str, port: int) -> Dict[str, Any]:
    return fetch(host, port, "cortical_area/cortical_area/geometry")


def fetch_wired(host: str, port: int) -> Dict[str, Any]:
    """The areas that lead somewhere, by ID."""
    return fetch(host, port, "cortical_area/cortical_map_detailed")


def find_vision(geometry: Dict[str, Any], group: int,
                wired: Collection[str] = ()) -> Optional[Vision]:
    """The vision this brain has for camera number ``group``, or None.

    A brain can have both kinds. The one that is wired to something wins, then simple.
    """
    simple: Optional[Vision] = None
    simple_wired = segments_wired = False
    segments: Dict[int, Shape] = {}
    for area_id, area in geometry.items():
        try:
            raw = base64.b64decode(area_id, validate=True)
        except ValueError:
            continue
        if len(raw) != 8 or raw[GROUP_BYTE] != group:
            continue
        width, height, depth = (int(n) for n in area["cortical_dimensions"])
        if raw[:4] == b"iimg":
            simple = Vision("simple", (width, height, depth))
            simple_wired = area_id in wired
        if raw[:4] == b"isvi":
            segments_wired = segments_wired or area_id in wired
            segments[raw[SEGMENT_BYTE] >> 4] = (width, height, depth)
    if CENTER_SEGMENT not in segments or (simple and (simple_wired or not segments_wired)):
        return simple
    outer = next((s for part, s in sorted(segments.items()) if part != CENTER_SEGMENT),
                 NEW_SEGMENTED.outer)
    return Vision("segmented", segments[CENTER_SEGMENT], outer)


def register(brain: Any, group: int, vision: Vision) -> None:
    """Register one camera with exactly the shape of ``vision``."""
    import feagi_rust_py_libs as frpl

    brain._init_cache()
    cache = brain._cache
    types = frpl.connector_core.data_types
    desc = types.descriptors
    gamma = desc.ColorSpace.Gamma
    absolute = frpl.data_structures.genomic.cortical_area.FrameChangeHandling.Absolute()

    def layout(channels: int):
        layouts = {1: desc.ColorChannelLayout.GrayScale, 3: desc.ColorChannelLayout.RGB}
        if channels not in layouts:
            raise ValueError(f"A vision area must be 1 or 3 deep, not {channels}.")
        return layouts[channels]

    if vision.mode == "simple":
        width, height, channels = vision.shape
        method = getattr(cache, "sensor_vision_register", None) or cache.sensor_Vision_register
        method(group=group, number_channels=1, frame_change_handling=absolute,
               image_properties=desc.ImageFrameProperties(
                   desc.ImageXYResolution(width, height), gamma, layout(channels)))
    else:
        width, height, channels = vision.shape
        outer_w, outer_h, outer_channels = vision.outer
        sizes = desc.SegmentedXYImageResolutions.create_with_same_sized_peripheral(
            desc.ImageXYResolution(width, height), desc.ImageXYResolution(outer_w, outer_h))
        percent = types.Percentage.new_from_0_1
        method = (getattr(cache, "sensor_segmented_vision_register", None)
                  or cache.sensor_SegmentedVision_register)
        method(group=group, number_channels=1, frame_change_handling=absolute,
               input_image_properties=desc.ImageFrameProperties(
                   desc.ImageXYResolution(*vision.picture_size), gamma,
                   desc.ColorChannelLayout.RGB),
               segmented_image_properties=desc.SegmentedImageFrameProperties(
                   sizes, layout(channels), layout(outer_channels), gamma),
               initial_gaze=types.GazeProperties(
                   types.Percentage2D(percent(0.5), percent(0.5)), percent(vision.center)))
    # Tells the SDK's write_sensor_vision_frame which kind of camera this is.
    brain._vision_group_modes[group] = vision.mode
