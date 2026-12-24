# Picture trainer

A folder with pictures or short videos. Name each one after the voxel that stands for it: `0-1-0.jpg` is column 0, row 1. More pictures of the same thing: `0-1-0_b.jpg`, `0-1-0_c.jpg`.

## Set up

FEAGI must be running first. In this folder:

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```bash
python controller.py --folder images
```

`python controller.py --help` shows every setting. FEAGI on another computer: `--ip <address> --port 8000`.

Watch it, and change the settings, at http://127.0.0.1:4001.

- `--show-s 2 --gap-s 0.5`: seconds for each picture, and between two pictures
- `--test`: the brain only sees the picture, not the right answer
- `--labels 10x10x1`: size of the two areas that name a picture
- `--location`: adds an area where the brain can point at a place in the picture

"FEAGI Controlled" on the page turns it around: the brain fires a voxel, and sees that picture.

The first run adds these areas to the brain. In a servo or sensor column, the first voxel is the
highest value. In a wheel column, the first voxel is full speed forward and the last full speed back.
Ctrl+C stops it.

## What the brain controls

- The guess: the voxel that fires is what the brain thinks it sees

## What the brain senses

- Camera: the picture
- The right answer: the voxel in the picture's name
