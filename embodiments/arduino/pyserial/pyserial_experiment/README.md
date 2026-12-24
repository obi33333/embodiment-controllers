# Motion sensor (Arduino)

An Arduino that prints `[[ax, ay, az], [gx, gy, gz]]` on each line.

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

## What the brain senses

- Acceleration (up to 10) and gyro (up to 5)
