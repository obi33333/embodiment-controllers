"""Gazebo's program ``gz``."""
import base64
import json
import sys
import time

from fake_log import log
from fake_scene import picture

args = sys.argv[1:]
if "-e" in args:
    name = args[args.index("-t") + 1].lower()
    if "camera" in name:
        message = {"width": 320, "height": 240, "data": base64.b64encode(picture().tobytes()).decode()}
    elif "imu" in name:
        message = {"linearAcceleration": {"z": 9.8}, "angularVelocity": {"x": 10}}
    else:
        message = {"ranges": ["Infinity", 0.0, 2.5]}
    while True:
        print(json.dumps(message), flush=True)
        time.sleep(0.1)
elif args[0] == "service":
    log("service", *args)
    print("data: true")
else:
    log("publish", args[args.index("-t") + 1], args[args.index("-p") + 1])
