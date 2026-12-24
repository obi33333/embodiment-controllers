# Ryze Tello

A Tello with more than half its battery. Join its Wi-Fi first.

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

Fly in an open room. The drone lands when the program ends normally. `--speed 10-100` limits how fast it flies.

The first run adds these areas to the brain. In a servo or sensor column, the first voxel is the
highest value. In a wheel column, the first voxel is full speed forward and the last full speed back.
Ctrl+C stops it.

## What the brain controls

- Switches: 0 take off, 1 land, 2 to 5 flip forward, back, right, left, 6 emergency (the motors stop and it **falls**)
- Wheels: 0 right and left, 1 forward and back, 2 up and down, 3 turn

## What the brain senses

- Camera
- Tilt and acceleration, height, battery
