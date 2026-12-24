"""Checks that need neither FEAGI nor a device: python -m pytest tests"""
import ast
import importlib.util
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from cases import CASES

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests" / "fakes"))


def load(path):
    """Import one controller; each folder has its own files with the same names."""
    path = ROOT / path
    for name in ("feagi_device", "ble_link", "flask_server", "models", "process_image"):
        sys.modules.pop(name, None)
    sys.path.insert(0, str(path.parent))
    try:
        spec = importlib.util.spec_from_file_location("connector", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.remove(str(path.parent))


def test_copies_are_up_to_date():
    result = subprocess.run([sys.executable, ROOT / "common/sync.py", "--check"], capture_output=True, text=True)
    assert result.returncode == 0, "Run python common/sync.py\n" + result.stdout


@pytest.mark.parametrize("name", CASES)
def test_no_retired_library(name):
    folder = (ROOT / CASES[name]["script"]).parent
    tree = ast.parse((ROOT / CASES[name]["script"]).read_text(encoding="utf-8"))
    imported = {(n.module or "") if isinstance(n, ast.ImportFrom) else a.name
                for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}
    assert not any(i.split(".")[0] == "feagi_connector" for i in imported)
    needs = folder / "requirements.txt"
    assert "feagi-core" in needs.read_text() and "feagi-connector" not in needs.read_text()


def test_cutebot():
    m = load("embodiments/elecfreaks/cutebot/controller.py")
    assert m.wheel_command(1, -0.5) == b"150299#"
    assert m.wheel_command(0, 0) == b"000200#"
    reading = m.newest_reading(b"9950tf1000100000005050ft0000200010241299")
    assert reading == {"line": (False, True), "acc": (-1000, 1000, 24), "distance": 12, "loudness": 99}
    assert m.newest_reading(b"tf1000") is None


def test_petoi():
    usb = load("embodiments/petoi/pyserial/controller.py")
    assert usb.parse_line("0 1 2 3 4 5 6 7 8")[0] == "joints"
    assert usb.parse_line("0.5 90 0 0 0 16384") == ("motion", [0.5, 90, 0, 0, 0, 16384])
    assert usb.parse_line("ready") == usb.parse_line("1 2") == (None, None)
    ble = load("embodiments/petoi/bittle/controller.py")
    assert ble.newest_gyro(b"1,2,3#-4.5,5,6\r\n#7,8") == ([-4.5, 5, 6], b"7,8")
    assert ble.newest_gyro(b"1,2") == (None, b"1,2")


def test_phone_ignores_broken_messages():
    m = load("embodiments/generic_mobile/controller.py")
    assert m.parse_message(b"nonsense") == (None, None)
    assert m.parse_message(b'{"gyro": {"0": 1, "1": 2, "2": 3}, "accelerometer": {"0": 1}}') == (None, [1, 2, 3])
    assert m.parse_message(b"[1]") == (None, None)


def test_arduino():
    m = load("embodiments/arduino/pyserial/pyserial_experiment/controller.py")
    assert m.parse_line(b"[[1,2,3],[4,5,6]]\r") == ([1, 2, 3], [4, 5, 6])
    assert m.parse_line(b"[[1,2,3],[4,") is None and m.parse_line(b"5") is None


def test_laser_scanner():
    m = load("embodiments/hokuyo/hokuyo_uam_05lp/src/robot.py")
    scan = [1, 2, float("nan"), 0, float("inf"), 4]
    assert m.nearest_by_direction(scan, 5, 3) == [1, 5, 4]
    assert m.nearest_by_direction([], 5, 2) == [5, 5]
    assert m.nearest_by_direction([2.0], 5, 2) == [2, 5]


def test_microphone():
    m = load("embodiments/neuraville/audio_capture/audio_capture.py")
    t = np.arange(m.SAMPLES) / 48000
    loud = m.loudness_by_band(np.sin(2 * np.pi * 1000 * t), 48000)
    band = int(np.searchsorted(np.geomspace(60, 12000, 65), 1000) - 1)
    assert loud.argmax() == band and loud[band] > 0.9
    assert m.loudness_by_band(np.zeros(m.SAMPLES), 48000).max() == 0
    assert m.picture(loud).shape == (64, 16, 1)


def test_trainer_labels(tmp_path):
    m = load("embodiments/neuraville/feagi_trainer/controller.py")
    for name in ("0-1-0.jpg", "0-1-0_b.png", "2-0-0 cat.jpg", "10-0-0.jpg", "0-1.jpg", "0-1-0.txt", "1-2-34x.jpg"):
        (tmp_path / name).write_bytes(b"")
    found = [(label, path.name) for label, path in m.find_pictures(tmp_path, (10, 10, 1))]
    assert found == [((0, 1, 0), "0-1-0.jpg"), ((0, 1, 0), "0-1-0_b.png"), ((2, 0, 0), "2-0-0 cat.jpg")]
