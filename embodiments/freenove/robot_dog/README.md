# Freenove robot dog

The dog, assembled, with I2C and the camera switched on (`sudo raspi-config`). Run this on its Raspberry Pi. **Not tried on a real dog yet**: lift it for the first run.

## Set up

FEAGI must be running first. In this folder:

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```bash
sudo venv/bin/python controller.py
```

`python controller.py --help` shows every setting. FEAGI on another computer: `--ip <address> --port 8000`.

Freenove's guide shows which output moves which joint.

The first run adds these areas to the brain. In a servo or sensor column, the first voxel is the
highest value. In a wheel column, the first voxel is full speed forward and the last full speed back.
Ctrl+C stops it.

## What the brain controls

- 16 servos: outputs 0 to 15 of the servo board, 18 to 162 degrees
- Eight lights

## What the brain senses

- Camera, and distance up to 3 m
