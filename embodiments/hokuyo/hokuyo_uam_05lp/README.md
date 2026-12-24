# Laser scanner (ROS 2)

ROS 2, and a scanner that publishes a LaserScan, such as the Hokuyo UAM-05LP.

## Set up

FEAGI must be running first. In this folder:

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```bash
cd src
python robot.py --topic scan
```

`python robot.py --help` shows every setting. FEAGI on another computer: `--ip <address> --port 8000`.

Install the requirements with ROS 2's own Python (`python -m venv --system-site-packages venv`).

The first run adds these areas to the brain. In a servo or sensor column, the first voxel is the
highest value. In a wheel column, the first voxel is full speed forward and the last full speed back.
Ctrl+C stops it.

## What the brain senses

- 32 columns, one for each direction: the nearest thing there
