# Arduino (Firmata)

Any Arduino with the **StandardFirmata** sketch (Arduino IDE: File > Examples > Firmata).

## Set up

FEAGI must be running first. In this folder:

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```bash
python controller.py --servos 9,10 --outputs 3,4,5,6,13 --inputs 2,7,8
```

`python controller.py --help` shows every setting. FEAGI on another computer: `--ip <address> --port 8000`.

The serial port is found by itself when there is only one; otherwise add `--serial COM5` (Windows) or `--serial /dev/ttyUSB0`. Channels follow the order of the pins you give.

The first run adds these areas to the brain. In a servo or sensor column, the first voxel is the
highest value. In a wheel column, the first voxel is full speed forward and the last full speed back.
Ctrl+C stops it.

## What the brain controls

- Servos: 0 to 180 degrees
- Outputs: on while the neuron fires

## What the brain senses

- Inputs: one voxel for each pin that is on
- Analog pins: one column each
