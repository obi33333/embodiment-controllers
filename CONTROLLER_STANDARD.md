# FEAGI Embodiment Controller Standard v2.0

This document defines the technical requirements for all controllers in the `embodiment-controllers` repository. Following this standard ensures your controller is compatible with FEAGI Core and can be discovered, installed, and used by the community.

---

## What is a FEAGI Embodiment Controller?

A FEAGI Embodiment Controller is software that bridges the gap between an embodiment (physical robot, simulator, sensor platform, or IoT device) and FEAGI's neural engine. Controllers handle:

- **Sensor Data Translation**: Converting embodiment sensor readings into FEAGI-compatible formats
- **Actuator Control**: Translating FEAGI motor commands into embodiment-specific actions
- **Connection Management**: Establishing and maintaining communication with FEAGI Core
- **Protocol Adaptation**: Handling embodiment-specific communication protocols (serial, Bluetooth, WebSocket, etc.)

**Note**: The controller is the software. The **agent** is the autonomous entity that results from: `Embodiment + Controller + FEAGI Brain = Embodied Agent`

---

## Repository Structure

Controllers are organized by manufacturer/platform, then by specific product/model:

```
embodiment-controllers/
├── embodiments/
│   └── {manufacturer}/
│       └── {product}/
│           ├── controller.py
│           ├── feagi_device.py
│           ├── requirements.txt
│           └── README.md
└── simulators/
    └── {simulator_name}/
        └── {model}/
            ├── controller.py
            ├── feagi_device.py
            ├── requirements.txt
            └── README.md
```

**Examples**:
- `embodiments/petoi/bittle/`
- `embodiments/elephant_robotics/feagi_connector_mycobot/`
- `simulators/mujoco/` (generic controller; models in humanoid/, ant/, reacher/)
- `simulators/gazebo/`

---

## Required Files

Every controller **must** include these files:

### 1. `controller.py`

The main Python script that:
- Connects to FEAGI Core (via `feagi_device.py`, on the FEAGI Python SDK)
- Reads sensor data from the embodiment
- Sends actuator commands to the embodiment
- Runs the main control loop

**Naming**: Must be named `controller.py`

**Required Structure** (this is [the template](embodiments/template/controller.py)):
```python
import argparse
import logging
import math
import time

from feagi_device import FeagiDevice, add_arguments, start_logging


class MyRobot:
    """TODO: put your robot's own commands here."""

    def turn_wheel(self, wheel: int, speed: float) -> None:
        logging.info("Wheel %d: %.2f", wheel, speed)

    def move_arm(self, joint: int, degrees: float) -> None:
        logging.info("Joint %d: %.0f degrees", joint, degrees)

    def light(self, on: bool) -> None:
        logging.info("Light %s", "on" if on else "off")

    def distance_cm(self) -> float:
        return 50 + 50 * math.sin(time.monotonic())

    def stop(self) -> None:
        logging.info("Robot stopped")


def main() -> None:
    parser = argparse.ArgumentParser(description="Connect my robot to FEAGI")
    # TODO: your own settings, such as parser.add_argument("--robot", help="The robot's address")
    add_arguments(parser)  # --ip, --port and the other settings every controller has
    args = parser.parse_args()
    start_logging(args)

    # TODO: what your robot has. The brain gets one area for each line.
    device = FeagiDevice("my_robot", args)
    wheels = device.wheels(2)  # speeds from -1 to 1
    arm = device.servos([(0, 180), (-90, 90)])  # positions, each with its lowest and highest
    lamp = device.switches(1)  # on while its neuron fires
    distance = device.levels("Proximity", 1)  # a sensor
    # Also: device.motion(...), device.camera(), device.gauges(...), device.grid(...)

    robot, speeds, lit = MyRobot(), {}, False
    try:
        with device:  # connects, and says so if there is no FEAGI
            while device.tick():  # sends, receives and waits for the next round
                distance.write_range(0, robot.distance_cm(), 0, 100)
                for wheel, speed in wheels.read().items():
                    if speed != speeds.get(wheel, 0.0):
                        speeds[wheel] = speed
                        robot.turn_wheel(wheel, speed)
                for joint, degrees in arm.read().items():  # only the ones with a new position
                    robot.move_arm(joint, degrees)
                if bool(lamp.on()) != lit:
                    lit = not lit
                    robot.light(lit)
    finally:
        robot.stop()  # also after Ctrl+C or an error


if __name__ == "__main__":
    main()
```

| Line | What the brain gets | You use |
|---|---|---|
| `device.wheels(2)` | One column for each wheel | `read()`: speeds from -1 to 1 |
| `device.servos([(0, 180)])` | One column for each joint | `read()`: new positions, in your own units |
| `device.switches(4)` | One voxel each | `on()` while firing, `pressed()` once for each press |
| `device.levels("Proximity", 3)` | One column each. Also `Servo`, `MiscData` | `write(i, 0..1)` or `write_range(i, value, low, high)` |
| `device.gauges(1)` | Values without a kind of their own, such as a battery | `write_range(i, value, low, high)` |
| `device.motion(20, 10)` | Acceleration and gyro, with their largest values | `write(acc, gyro)` |
| `device.camera()` | A vision area; the one the brain has, if there is one | `write(picture)`, RGB |
| `device.grid(64, 16, 1)` | An area of any size | `write(array)` |

---

### 2. `feagi_device.py`

A copy of [common/feagi_device.py](common/feagi_device.py), which handles the connection. Never change the copy:
change the original and run `python common/sync.py`. Bluetooth controllers also have a copy of `ble_link.py`.

---

### 3. Settings

Everything a user can change is a flag, with a sensible default. There is no `capabilities.json` or
`networking.json` any more.

---

### 4. `requirements.txt`

Lists Python dependencies.

**Minimum Requirement**:
```
feagi-core>=2.6.29
numpy>=1.26
```

**Example** (for a robot with serial communication):
```
feagi-core>=2.6.29
numpy>=1.26
pyserial>=3.5
```

**Best Practices**:
- Pin major versions, allow minor updates: `package>=1.2.0,<2.0.0`
- Include all direct dependencies
- Test in a fresh virtual environment

---

### 5. `README.md`

Technical documentation for developers using your controller.

**Required Sections**:

```markdown
# Controller Name

Brief description of the embodiment.

## Hardware/Software Requirements

- List any physical hardware needed
- External software (simulators, drivers, firmware)
- Operating system compatibility

## Setup Instructions

### Local Environment

1. Clone repository: `git clone ...`
2. Navigate to controller: `cd embodiment-controllers/embodiments/.../...`
3. Create virtual environment: `python3 -m venv venv`
4. Activate: `source venv/bin/activate` (Linux/macOS) or `venv\Scripts\activate` (Windows)
5. Install dependencies: `pip install -r requirements.txt`

### Connection Methods

**Local FEAGI** (running on same machine):
```bash
python controller.py
```

**Remote FEAGI** (Docker, another computer):
```bash
python controller.py --ip 192.168.1.100 --port 8000
```

## Capabilities

- List sensors available
- List actuators available
- Any special features

## Troubleshooting

Common issues and solutions

## License

Apache 2.0
```

---

## Optional Files

### Model Files (for simulators)

Place simulator-specific model files in the same directory:
- `model.xml` (MuJoCo)
- `model.sdf` (Gazebo)
- `model.urdf` (ROS/Webots)

### Firmware (for microcontrollers)

Include firmware in a `firmware/` subdirectory:
```
embodiments/arduino/uno/
├── controller.py
├── firmware/
│   └── arduino_feagi.ino
└── ...
```

### Helper Libraries

Embodiment-specific code:
```python
# embodiments/petoi/bittle/petoi_library.py
def send_command(serial_port, command):
    """Petoi-specific command protocol"""
    pass
```

Import in `controller.py`:
```python
from petoi_library import send_command
```

---

## Command-Line Flags

All controllers **must** support these standard flags:

| Flag | Description | Example |
|------|-------------|---------|
| `--ip` | FEAGI host IP | `--ip 192.168.1.100` |
| `--port` | FEAGI API port | `--port 8000` |
| `--help` | Show help | `--help` |

Additional embodiment-specific flags are allowed:
```bash
python controller.py --usb_port /dev/ttyUSB0 --baudrate 115200
```

---

## Testing Your Controller

### 1. Test with Local FEAGI

1. Start FEAGI and Brain Visualizer first (`feagi start` and `feagi bv start`). See [FEAGI Installation](https://github.com/feagi/feagi-python-sdk/blob/main/DEPLOY.md).
2. Run your controller: `python controller.py`
3. Verify connection in FEAGI logs
4. Test sensor data flow (check FEAGI brain visualizer)
5. Test actuator commands (send commands from FEAGI)

### 2. Test without the robot

Add a pretend device to `tests/fakes` and a case to `tests/cases.py`, then run `tests/try_on_feagi.py`.

### 3. Test in Docker

1. Start FEAGI via Docker Compose
2. Run: `python controller.py --ip 127.0.0.1 --port 8000`
3. Verify connection

---

## Code Quality Guidelines

### Style
- Follow PEP 8
- Use type hints where practical
- Keep functions small and focused
- Use descriptive variable names

### Comments
- Explain **why**, not **what**
- Document non-obvious behavior
- Include license header

### Error Handling
- Gracefully handle connection failures
- Log errors clearly
- Don't crash on bad sensor data

### Performance
- Minimize latency in control loop
- Avoid blocking operations
- Use threading for camera processing

---

## Contribution Workflow

1. **Fork** the `embodiment-controllers` repository
2. **Create** your controller in the appropriate directory
3. **Test** locally with FEAGI
4. **Document** thoroughly in README.md
5. **Submit** a pull request

**Pull Request Requirements**:
- Controller follows this standard
- All required files present
- README is complete
- Tested with FEAGI Core
- No proprietary/commercial code

---

## Marketplace Submission

Want your controller listed on the **FEAGI Marketplace** for easy installation by end users?

1. **Ensure** your controller is in `embodiment-controllers` repository and follows this standard
2. **Visit** [marketplace.feagi.io/submit](https://marketplace.feagi.io/submit) (when available)
3. **Provide**:
   - Link to your controller in GitHub
   - Marketing materials (screenshots, video, description)
   - Category and pricing information
4. **Wait** for Neuraville review and approval

The marketplace handles:
- Quality assurance and testing
- Packaging for easy installation
- Media hosting and presentation
- Commercial distribution
- User support

---

## Version History

- **v2.0** (2026-12-24): Current FEAGI SDK, flags instead of settings files
- **v1.0** (2025-11-18): Initial standard

---

## Questions or Help?

- **Discord**: [FEAGI Community](https://discord.gg/PTVC8fyGN8)
- **GitHub Issues**: [embodiment-controllers/issues](https://github.com/feagi/embodiment-controllers/issues)
- **Documentation**: [docs.feagi.org](https://docs.feagi.org)

---

## License

This standard document: Apache 2.0  
All controllers in this repository: Apache 2.0 (unless explicitly stated otherwise)

