"""Run connectors against a real FEAGI with a simulated device on the other side.

    python tests/try_on_feagi.py --port 28000 --genome empty.genome [name ...]

WARNING: it loads the genome again before each connector. Never point it at a brain you use.
Each case says which inputs must fire, and which output voxel must make the device do what.
"""
import argparse
import base64
import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

from cases import CASES

ROOT = Path(__file__).resolve().parents[1]
FAKES = ROOT / "tests" / "fakes"


class Feagi:
    def __init__(self, port):
        self.base = f"http://127.0.0.1:{port}/v1/"

    def get(self, path):
        with urllib.request.urlopen(self.base + path, timeout=10) as reply:
            return json.load(reply)

    def post(self, path, data):
        request = urllib.request.Request(self.base + path, json.dumps(data).encode(),
                                         {"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=30) as reply:
            return json.load(reply)

    def areas(self):
        found = {}
        for area_id, area in self.get("cortical_area/cortical_area/geometry").items():
            try:
                raw = base64.b64decode(area_id, validate=True)
            except ValueError:
                continue
            if len(raw) == 8 and raw[:1] in b"io":
                # kind, part (of a motion sensor or servo), group
                found[raw[:4].decode(), raw[4] >> 4, raw[6]] = (area_id, area["cortical_dimensions"])
        return found


def send_messages(udp):
    """Play a phone: (port, message) ten times a second for 20 seconds."""
    if udp:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as phone:
            for _ in range(200):
                phone.sendto(udp[1].encode(), ("127.0.0.1", udp[0]))
                time.sleep(0.1)


def run_case(feagi, port, genome, case):
    problems = []
    feagi.post("genome/upload", genome)
    time.sleep(2)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        log_path, out_path = Path(folder) / "device.log", Path(folder) / "out.log"
        log_path.touch()
        env = {**os.environ, "FAKE_LOG": str(log_path), "PYTHONUNBUFFERED": "1",
               "FAKE_PYTHON": sys.executable, "PYTHONPATH": str(FAKES),
               "PATH": str(FAKES) + os.pathsep + os.environ["PATH"], **case.get("env", {})}
        script = ROOT / case["script"]
        if case.get("package"):  # started with python -m
            start, folder_of_script = ["-m", script.parent.name], script.parent.parent
        else:
            start, folder_of_script = [script.name], script.parent
        send = threading.Thread(target=send_messages, args=(case.get("udp"),), daemon=True)
        send.start()
        with open(out_path, "w") as out:
            process = subprocess.Popen(
                [sys.executable, *start, "--port", str(port), *case.get("args", [])],
                cwd=folder_of_script, env=env, stdout=out, stderr=subprocess.STDOUT)
            try:
                wanted = {tuple(k): v for k, v in case["areas"]}
                deadline = time.monotonic() + 15
                areas = {}
                while time.monotonic() < deadline and process.poll() is None:
                    areas = feagi.areas()
                    if all(k in areas for k in wanted) and "is connected" in out_path.read_text(errors="replace"):
                        break
                    time.sleep(0.3)
                for key, size in wanted.items():
                    if key not in areas:
                        problems.append(f"no area {key}")
                    elif size and areas[key][1] != size:
                        problems.append(f"area {key} is {areas[key][1]}, not {size}")
                time.sleep(1.5)
                if not problems:
                    problems += check_inputs(feagi, areas, case.get("inputs", []))
                    problems += check_outputs(feagi, areas, case.get("outputs", []), log_path,
                                              case.get("page"))
                if process.poll() is not None:
                    problems.append(f"it ended by itself ({process.returncode})")
            finally:
                stop(process)
        output = out_path.read_text(errors="replace")
        for bad in ("Traceback", " WARNING ", " ERROR "):
            problems += [line for line in output.splitlines() if bad in line and "after attempt" not in line
                         and case.get("may_say", "after attempt") not in line][:3]
        if problems:
            print("\n".join("      " + line for line in output.splitlines()[-4:]))
    return problems


def stop(process):
    """Also the programs it started: on Windows a venv's python.exe starts the real one."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(process.pid)], capture_output=True, check=False)
    else:
        process.terminate()
    process.wait(10)


def check_inputs(feagi, areas, inputs):
    """Each input is (area, voxels that must have fired)."""
    seen = {tuple(area): set() for area, _ in inputs}
    for _ in range(20):
        fired = feagi.get("burst_engine/fire_queue/detailed")["cortical_areas"]
        for key in seen:
            hit = fired.get(areas[key][0])
            if hit:
                seen[key] |= set(zip(hit["coordinates_x"], hit["coordinates_y"], hit["coordinates_z"]))
        if all(set(map(tuple, voxels)) <= seen[tuple(area)] for area, voxels in inputs):
            break
        time.sleep(0.05)
    return [f"input {area} fired {sorted(seen[tuple(area)])[:8]}, not {voxels}"
            for area, voxels in inputs if not set(map(tuple, voxels)) <= seen[tuple(area)]]


def check_outputs(feagi, areas, outputs, log_path, page=None):
    """Each output is (area, voxel, text the device must then log, or show on its web page)."""
    problems = []

    def read():
        if page is None:
            return log_path.read_text()
        with urllib.request.urlopen(page, timeout=5) as reply:
            return reply.read().decode()
    for area, voxel, expected in outputs:
        before = 0 if page else len(log_path.read_text())
        area_id, deadline = areas[tuple(area)][0], time.monotonic() + 2.5
        while time.monotonic() < deadline:
            feagi.post("agent/manual_stimulation", {"stimulation_payload": {area_id: [voxel]}})
            time.sleep(0.04)
            if expected in read()[before:]:
                break
        else:
            got = read()[before:].splitlines()[-4:]
            problems.append(f"{area} {voxel}: the device got {got}, not {expected}")
        time.sleep(0.4)
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--genome", required=True)
    parser.add_argument("names", nargs="*")
    args = parser.parse_args()
    feagi, genome = Feagi(args.port), json.loads(Path(args.genome).read_text(encoding="utf-8"))
    failed = 0
    for name in args.names or CASES:
        started = time.monotonic()
        problems = run_case(feagi, args.port, genome, CASES[name])
        print(f"{'FAIL' if problems else 'ok  '} {name} ({time.monotonic() - started:.0f} s)", flush=True)
        for problem in problems:
            print("     ", problem, flush=True)
        failed += bool(problems)
    sys.exit(failed)


if __name__ == "__main__":
    main()
