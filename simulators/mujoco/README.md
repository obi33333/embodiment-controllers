# MuJoCo Generic Controller

Generic MuJoCo controller supporting any MuJoCo XML model via FEAGI Python SDK.

## Set up

Python 3.10 or newer, once:

```bash
cd embodiment-controllers/simulators/mujoco
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Use

Start FEAGI with a brain loaded, then:

```bash
python controller.py                                  # the humanoid
python controller.py --model_xml rover/rover.xml      # a small robot with four wheels and a camera
python controller.py --model_xml path/to/robot.xml    # any MuJoCo model
```

On macOS use `mjpython` instead of `python`. MuJoCo installs it, and its viewer needs it.

The controller finds FEAGI's ports itself and adds the areas the robot needs. For another computer
or port, add `--ip` and `--port`. `python controller.py --help` lists every setting.

### Drive toward light

The rover fits the Brain Visualizer's example brain **Drive Toward Light**: open it, start the rover,
and it drives to the lamp. Double-click the lamp and drag it with Ctrl + right mouse button.

To steer the rover with your own webcam and a torch, start it without its camera, and start the
[webcam controller](../../embodiments/neuraville/webcam) next to it:

```bash
python controller.py --model_xml rover/rover.xml --vision none
```

### Settings for a model

A file named `mujoco_feagi_mappings.json` next to the model can hold these, all optional
(see `rover/`; `MUJOCO_NAME_MAPPING_GUIDE.md` has the naming keys):

| Key | Does |
|---|---|
| `motor_groups` | Which motors share a motor area, in channel order. Without it every limb gets its own |
| `joint_sensors` | `false` leaves out the position, speed and force areas every joint gets otherwise |
| `vision_center` | How much of the picture the middle of segmented vision shows. `0.34` makes nine equal parts |
| `vision_rate_hz` | Most camera pictures per second (60 without it) |

## Troubleshooting

**`RuntimeError: launch_passive requires that the Python script be run under mjpython on macOS`**  
macOS only. MuJoCo's viewer requires `mjpython`. Use `venv/bin/mjpython` or `.venv/bin/mjpython` instead of `python`. The mujoco pip package installs `mjpython` automatically. Linux and Windows use standard `python`.

**`Device registration incomplete; missing cortical areas`**  
FEAGI must have a genome loaded and `auto_create_missing_cortical_areas = true` in its config. Try:
1. Load a brain first, for example in the Brain Visualizer
2. Increase retries: `--feagi-zmq-registration-retries 10 --feagi-zmq-heartbeat-interval-s 5.0`
3. Ensure FEAGI was started with a genome (e.g. `--genome path/to/brain.genome`) or load one via its API first

## Subfolders

- `rover/` - Four wheels and a camera, fits the Drive Toward Light example
- `humanoid/` - Humanoid-specific controller and model
- `ant/` - Ant model
- `reacher/` - Reacher model
- `feagi_mujoco/` - Old controller. Needs the retired `feagi_connector` and no longer runs
