# The Role of the Controller
![controller_role.001.jpeg](_static/controller_role.001.jpeg)

On the left is any type of embodiment, which can be WebSocket-based, serial-based, protobuf-based, socket-based, or any other protocol. It can also be a Bluetooth device, robotic arm, drone, or RC vehicle, depending on your embodiment's design. The controller's role in this image is to create a bridge that allows FEAGI to communicate with and control your embodiment while receiving data from both FEAGI and the robot.

When the robot sends data, such as sensor readings or camera feed, it passes through the controller. The controller then processes and sends the updated data to FEAGI. Similarly, when FEAGI wants to control the robot—for example, moving a wheel—it sends data to the controller, which converts the commands based on your robot's capabilities and transmits them in the robot's native protocol. The wheel then moves according to these translated commands. In this way, the controller facilitates bidirectional communication between FEAGI and your robot.


# Make your own

1. Copy [embodiments/template](../embodiments/template). It runs as it is, with a pretend robot.
2. In `controller.py`, say what your robot has:

| Line | What the brain gets | You use |
|---|---|---|
| `device.wheels(2)` | One column for each wheel | `read()`: speeds from -1 to 1 |
| `device.servos([(0, 180)])` | One column for each joint | `read()`: new positions, in your own units |
| `device.switches(4)` | One voxel each | `on()` while firing, `pressed()` once for each press |
| `device.levels("Proximity", 3)` | One column each. Also `Servo`, `MiscData` | `write(i, 0..1)` or `write_range(i, value, low, high)` |
| `device.gauges(1)` | Values without a kind of their own, such as a battery | `write_range(i, value, low, high)` |
| `device.motion(20, 10)` | Acceleration and gyro, with their largest values | `write(acc, gyro)` |
| `device.camera()` | A vision area; the one the brain has, if there is one | `write(picture)`, RGB |
| `device.grid(64, 16, 1)` | An area of any size | `write(array)` |

3. Replace the pretend robot with your own commands.
4. Start FEAGI, then `python controller.py`. The areas appear in the brain by themselves.

There are no settings files: `python controller.py --help` shows everything a user can change. `feagi_device.py`
comes with the template and handles the connection. It connects again when FEAGI restarts or another brain is
loaded. A Bluetooth robot also needs [ble_link.py](../common/ble_link.py); see
[Petoi Bittle](../embodiments/petoi/bittle/controller.py).

Do not change the copies of these two files. Change the ones in `common`, then run `python common/sync.py`.

An area keeps its size. If you change how many motors or levels a device has, delete its old area in the brain
first; FEAGI refuses a device whose area has another size, and the controller says so.

## Try it without the robot

`tests/fakes` has pretend devices and `tests/cases.py` says what each controller must do with them. With a FEAGI
that you do **not** need (the brain is replaced):

```bash
python tests/try_on_feagi.py --port 8000 --genome empty.genome petoi
```

## Achieving Smooth Robot Movement

To ensure smooth operation and avoid conflicts between FEAGI and your robot's internal systems:

1. The robot should only receive action commands from FEAGI.
2. The robot should only send raw data streams back to FEAGI.
3. Avoid running additional code directly on the robot itself.

The controller acts as a communication bridge between your robot and FEAGI.

