# UFACTORY Lite 6

The arm on your network, with its emergency stop cleared in [UFACTORY Studio](https://www.ufactory.cc/ufactory-studio/). In Neurorobotics Studio, use the xArm Connector instead.

## Set up

FEAGI must be running first. In this folder:

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```bash
python controller.py --robot 192.168.1.156
```

`python controller.py --help` shows every setting. FEAGI on another computer: `--ip <address> --port 8000`.

Keep clear of the arm: it follows the brain at once. `--speed` is in degrees per second.

The first run adds these areas to the brain. In a servo or sensor column, the first voxel is the
highest value. In a wheel column, the first voxel is full speed forward and the last full speed back.
Ctrl+C stops it.

## What the brain controls

- Six servos: joints 1 to 6
- Switches: 0 vacuum on, 1 vacuum off, 2 open the gripper, 3 close it

## What the brain senses

- The positions of the joints
