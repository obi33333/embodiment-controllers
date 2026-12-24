# Microphone

Any microphone. Nothing is recorded or saved.

## Set up

FEAGI must be running first. In this folder:

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```bash
python audio_capture.py
```

`python audio_capture.py --help` shows every setting. FEAGI on another computer: `--ip <address> --port 8000`.

`--list` shows the microphones; pick one with `--microphone <number>`.

The first run adds these areas to the brain. In a servo or sensor column, the first voxel is the
highest value. In a wheel column, the first voxel is full speed forward and the last full speed back.
Ctrl+C stops it.

## What the brain senses

- 64 columns from low to high notes (60 Hz to 12 kHz). The higher the voxel, the louder
