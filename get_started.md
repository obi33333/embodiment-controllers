# Get started

**Prerequisite:** Start FEAGI and Brain Visualizer before launching any controller. See [FEAGI Installation](https://github.com/feagi/feagi-python-sdk/blob/main/DEPLOY.md).

1) Please see three examples. Each controller may handle and read data from the source differently, but the way you pass data to FEAGI should be exactly the same as the others.

- Tello (Drone): [embodiments/ryze_robotics/tello/](embodiments/ryze_robotics/tello/)
- Webcam: [embodiments/neuraville/webcam/](embodiments/neuraville/webcam/)
- Mycobot (Arm): [embodiments/elephant_robotics/pure_python_mycobot/](embodiments/elephant_robotics/pure_python_mycobot/)

Template: [embodiments/template/](embodiments/template/)

2) In the folder of the controller, run `pip install -r requirements.txt` and `python controller.py --help`. The flags are all there is to set.

3) FEAGI on this computer is found by itself. For another computer, add `--ip <address> --port 8000`. For Docker, see [feagi/docker](https://github.com/feagi/feagi/tree/staging/docker).

To use `playground.yml` for Docker:
- `docker compose -f playground.yml pull`
- `docker compose -f playground.yml up`
- `docker compose -f playground.yml down`

To run FEAGI locally (FEAGI 2.0):
```bash
pip install feagi
feagi start
feagi bv start
```

Make sure FEAGI is started before your controller.

# Additional Information
For information about connectivity and creating your own controller, visit:
- [connectivity.md](connectivity.md)
- [create_controller.md](docs/create_controller.md)