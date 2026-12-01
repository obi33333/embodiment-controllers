# MuJoCo Pencil Balancer

Simulation of Purdue's five-bar pencil-balancing rig. Two base motors drive a planar five-bar linkage. A pencil stands in a cup at the linkage tip, and the brain has to keep it upright by moving the cup under it.

![overview](media/overview.png)

## Geometry

Taken from the lab's CAD (Onshape, *5 Bar Mechanism - Encoder Version*):

| Part | Value |
|---|---|
| Balance plate | 250 mm |
| Proximal link | 182 mm (aluminium, ~58 g) |
| Distal link | 154 mm (aluminium, ~50 g) |
| Base-motor spacing | 46 mm |
| Pencil | 270 × 8 mm, 10 g |

Both distal links are pinned to a `carriage` body with `equality/connect`, which closes the loop. At `qpos = 0` the cup sits at (0, −0.14, 0.091) m. The pencil hangs on a 2-axis pivot in the cup. It starts tilted about 2° (keyframe `home`), so gravity starts the fall.

## Sensors and actuators

The brain gets the same sensors as the lab rig:

| FEAGI I/O | Source |
|---|---|
| Positional servo output, 2 devices | `motor_left`, `motor_right` position actuators (±1.2 rad) |
| Servo encoder position / velocity | motor joint encoders |
| Vision, 2 cameras | `cam_left`, `cam_right`, about 90° apart, each facing the pencil in front of a white backdrop |

**No IMU.** The lab rig has none, so the pencil has no gyro or accelerometer here either, and a brain trained in sim can't come to rely on one. The `pencil_tilt_x` / `pencil_tilt_y` joint sensors are ground truth for scoring and reward only.

The key light casts no shadows. Shadow-map aliasing on the backdrops flickers when things move, and an event-camera pipeline reads that flicker as events.

The `overview` camera is for people. It is not registered with FEAGI.

## Reward / feedback

`mujoco_feagi_mappings.json` defines the environment-feedback preset **Keep pencil upright**. It signals pain when:
- the pencil leans past 20° (measured from the `pencil` body's orientation, not from a sensor), or
- the pencil touches the board.

`reset_keyframe` is `home`, so episode resets put the pencil back in the cup at its 2° start tilt.

For the Neurorobotics Studio Trainer's **Balance** task, use `pencil` as the pole body.

## Run

With FEAGI running (see [../README.md](../README.md)), from `simulators/mujoco`:

```bash
python controller.py \
  --ip 127.0.0.1 --port 8000 \
  --feagi-zmq-motor-port 5564 --feagi-zmq-registration-port 30001 --feagi-zmq-sensory-port 5558 \
  --feagi-zmq-connection-timeout-ms 5000 --feagi-zmq-registration-retries 10 \
  --feagi-zmq-heartbeat-interval-s 5.0 --feagi-http-timeout-s 30.0 \
  --model_xml pencil_balancer/pencil_balancer.xml \
  --agent_id "<your agent id>" --auth-token-b64 "<token>"
```

`mujoco_feagi_mappings.json` has to stay next to the XML. The controller finds it there.

## Known gaps vs. the real rig

- **Cameras send RGB frames, not events.** The lab uses event cameras. The MuJoCo controller has no event mode yet, so sim-to-real needs either an event-emulation (temporal contrast) step in the controller or a temporal-difference stage in the genome.
- **Camera placement** (front corners, about 0.4 m from the pencil, 40° FOV) is approximate. It has not been measured on the lab rig.
- **Motor gains** (`kp=18`, `kv=0.6`, ±12 N·m) are estimates, not taken from the lab's motor datasheet.
