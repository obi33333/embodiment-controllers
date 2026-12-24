# Petoi over USB

A Bittle or Nybble on USB. For Bluetooth, see `../bittle`.

## Set up

FEAGI must be running first. In this folder:

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```bash
python controller.py
```

`python controller.py --help` shows every setting. FEAGI on another computer: `--ip <address> --port 8000`.

The serial port is found by itself when there is only one; otherwise add `--serial COM5` (Windows) or `--serial /dev/ttyUSB0`.

The first run adds these areas to the brain. In a servo or sensor column, the first voxel is the
highest value. In a wheel column, the first voxel is full speed forward and the last full speed back.
Ctrl+C stops it.

## What the brain controls

- Nine servos: head, then the legs, -90 to 90 degrees
- Switch 0: balancing on or off. Switch 1: ask for the joint positions

## What the brain senses

- Joint positions (press switch 1 to ask for them)
- Gyro and acceleration
