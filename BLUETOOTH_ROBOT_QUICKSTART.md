# Connect a Bluetooth robot

1. Copy `embodiments/petoi/bittle`. Its `controller.py` is short.
2. Change `--name` to the name your robot shows over Bluetooth, and what `move_command` and `newest_gyro` do to
   what your robot understands and sends.
3. Say what your robot has (see [docs/create_controller.md](docs/create_controller.md)).

```python
robot = BleLink(args.name, notify_uuid=UART_NOTIFY)
robot.open()                 # finds and connects it
robot.read()                 # the bytes that came in since the last call
if robot.ready:              # the last command has arrived
    robot.write(b"i 8 30")   # returns at once; connects again if the robot was gone
robot.close()
```

Most boards use the "Nordic UART" service, which is the default. For another one, give its characteristics:
`BleLink(name, ("<write uuid>",), "<notify uuid>")`. A micro:bit has the two the other way round; see
`embodiments/elecfreaks/cutebot`.

## If it does not connect

- The robot is on, near, and not connected to a phone
- The name is right: part of it is enough
- Linux: `sudo apt-get install bluetooth bluez`

The SDK's own `feagi.agent.BluetoothRobot` class changed since these controllers were first written, so they
no longer use it.
