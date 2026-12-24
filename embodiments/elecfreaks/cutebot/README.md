# ELECFREAKS Cutebot

A Cutebot with `web_html_microbit/microbit-bluetooth-allsensors.hex` on its micro:bit (drag the file onto the micro:bit's drive).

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

The first run adds these areas to the brain. In a servo or sensor column, the first voxel is the
highest value. In a wheel column, the first voxel is full speed forward and the last full speed back.
Ctrl+C stops it.

## What the brain controls

- Two wheels: left, right

## What the brain senses

- The two line sensors
- Distance up to 99 cm, loudness, acceleration
