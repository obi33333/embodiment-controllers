# Misty II

Misty on the same network. Its address is in the Misty app.

## Set up

FEAGI must be running first. In this folder:

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```bash
python controller.py --robot 192.168.1.20
```

`python controller.py --help` shows every setting. FEAGI on another computer: `--ip <address> --port 8000`.

The first run adds these areas to the brain. In a servo or sensor column, the first voxel is the
highest value. In a wheel column, the first voxel is full speed forward and the last full speed back.
Ctrl+C stops it.

## What the brain controls

- Wheels: 0 forward and back, 1 turn
- Servos: 0 to 2 head (up-down, tilt, left-right), 3 right arm, 4 left arm

## What the brain senses

- Camera (leave it out with `--no-camera`)
