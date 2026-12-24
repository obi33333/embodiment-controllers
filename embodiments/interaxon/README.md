# Muse headband

A Muse 2. Other boards that [BrainFlow](https://brainflow.org) knows work with `--board <number>`.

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

Try it without a headband: `python controller.py --board -1`.

The first run adds these areas to the brain. In a servo or sensor column, the first voxel is the
highest value. In a wheel column, the first voxel is full speed forward and the last full speed back.
Ctrl+C stops it.

## What the brain senses

- One column for each electrode; the middle is no voltage
