"""Copy the shared files into every controller that has them.

    python common/sync.py            update the copies
    python common/sync.py --check    only say which are out of date
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHARED = ["feagi_device.py", "ble_link.py"]


def outdated():
    for name in SHARED:
        original = (HERE / name).read_bytes().replace(b"\r\n", b"\n")
        for copy in HERE.parent.rglob(name):
            if copy.parent != HERE and "venv" not in copy.parts:
                if copy.read_bytes().replace(b"\r\n", b"\n") != original:
                    yield HERE / name, copy


if __name__ == "__main__":
    found = list(outdated())
    for original, copy in found:
        print(copy.relative_to(HERE.parent))
        if "--check" not in sys.argv:
            copy.write_bytes(original.read_bytes())
    sys.exit(bool(found) and "--check" in sys.argv)
