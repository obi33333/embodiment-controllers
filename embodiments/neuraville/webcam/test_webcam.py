"""Tests that need no camera and no FEAGI: python -m pytest test_webcam.py"""
import base64

import cv2
import numpy as np
import pytest

import controller
import vision_areas
from feagi_connection import make_agent_id
from vision_areas import Vision, find_vision


def area(kind: bytes, segment: int, group: int, dims):
    raw = b"i" + kind + bytes([(segment << 4) | 9, 0, group, 0])
    return base64.b64encode(raw).decode(), {"cortical_dimensions": list(dims)}


def segmented(group, center, outer):
    return dict(area(b"svi", i, group, center if i == 4 else outer) for i in range(9))


def test_brain_without_vision():
    core = {base64.b64encode(b"___power").decode(): {"cortical_dimensions": [1, 1, 1]},
            "not base64!": {}}
    assert find_vision({}, 0) is None
    assert find_vision(core, 0) is None


def test_finds_simple_vision_of_the_right_camera():
    brain = dict([area(b"img", 0, 0, (64, 48, 3)), area(b"img", 0, 1, (32, 32, 1))])
    assert find_vision(brain, 0) == Vision("simple", (64, 48, 3))
    assert find_vision(brain, 1) == Vision("simple", (32, 32, 1))
    assert find_vision(brain, 2) is None


def test_with_both_kinds_the_wired_one_wins():
    simple_id, simple = area(b"img", 0, 0, (64, 64, 3))
    parts = segmented(0, (128, 128, 3), (32, 32, 1))
    brain = {simple_id: simple, **parts}
    assert find_vision(brain, 0).mode == "simple"
    assert find_vision(brain, 0, wired=[list(parts)[2]]).mode == "segmented"
    assert find_vision(brain, 0, wired=[simple_id, list(parts)[2]]).mode == "simple"
    assert find_vision(brain, 1, wired=[simple_id]) is None


def test_finds_the_real_sizes_of_segmented_vision():
    brain = segmented(0, (128, 128, 3), (16, 16, 3))
    assert find_vision(brain, 0) == Vision("segmented", (128, 128, 3), (16, 16, 3))


@pytest.mark.parametrize("wanted, size, expected", [
    ("auto", None, ("simple", (32, 32, 3))),
    ("simple", None, ("simple", (32, 32, 3))),
    ("auto", 80, ("simple", (80, 80, 3))),
    ("segmented", None, ("segmented", (128, 128, 3))),
])
def test_flags_win_over_the_brain(wanted, size, expected):
    chosen = controller.choose_vision(wanted, size, Vision("simple", (32, 32, 3)))
    assert (chosen.mode, chosen.shape) == expected


def test_new_brain_gets_simple_vision():
    assert controller.choose_vision("auto", None, None) == vision_areas.new_simple(64)


def test_fit_keeps_shape_and_makes_rgb():
    frame = np.zeros((480, 640, 3), np.uint8)
    frame[:, 80:320] = (0, 0, 255)  # red, left half of the middle square
    out = controller.fit(frame, 64, 64, mirror=False)
    assert out.shape == (64, 64, 3)
    assert tuple(out[30, 10]) == (255, 0, 0) and tuple(out[30, 50]) == (0, 0, 0)
    assert tuple(controller.fit(frame, 64, 64, mirror=True)[30, 50]) == (255, 0, 0)


@pytest.mark.parametrize("shape", [(480, 640), (1, 1, 3), (2000, 10, 3), (100, 100, 4)])
def test_fit_takes_any_picture(shape):
    assert controller.fit(np.zeros(shape, np.uint8), 64, 48, False).shape == (48, 64, 3)


def test_missing_and_broken_files(tmp_path):
    with pytest.raises(controller.SourceError):
        controller.VideoSource(str(tmp_path / "none.mp4"), loop=False)
    broken = tmp_path / "broken.png"
    broken.write_bytes(b"not a picture")
    with pytest.raises(controller.SourceError):
        controller.ImageSource(str(broken))


def test_picture_with_a_foreign_name(tmp_path):
    path = tmp_path / "bild_ü_写真.png"
    path.write_bytes(cv2.imencode(".png", np.full((8, 8, 3), 200, np.uint8))[1].tobytes())
    assert controller.ImageSource(str(path)).read().shape == (8, 8, 3)


def test_video_ends_or_loops(tmp_path):
    path = str(tmp_path / "clip.mp4")
    writer = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), 20, (64, 64))
    for _ in range(5):
        writer.write(np.zeros((64, 64, 3), np.uint8))
    writer.release()
    once = controller.VideoSource(path, loop=False)
    assert [once.read() is not None for _ in range(6)] == [True] * 5 + [False]
    again = controller.VideoSource(path, loop=True)
    assert all(again.read() is not None for _ in range(12))


@pytest.mark.parametrize("bad", [["--size", "2"], ["--fps", "0"], ["--center", "2"],
                                 ["--vision", "segmented", "--size", "64"],
                                 ["--group", "999"], ["--video", "a", "--image", "b"]])
def test_bad_flags_are_refused(bad):
    with pytest.raises(SystemExit):
        controller.parse_args(bad)


def test_agent_id_is_48_bytes_whatever_the_name():
    for name in ("webcam", "a" * 60, "wébcam", ""):
        assert len(base64.b64decode(make_agent_id(name))) == 48


def test_no_feagi_gives_a_clear_message(capsys, caplog):
    assert controller.main(["--port", "1", "--device", "99"]) == 1
    assert "Start FEAGI first" in caplog.text
