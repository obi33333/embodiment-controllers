"""What each connector must do with its simulated device. See try_on_feagi.py."""

SERVO, WHEEL, SWITCH = ("opse", 0, 0), ("omot", 0, 0), ("omis", 0, 0)
JOINT, DISTANCE, MISC, CAMERA = ("isvm", 0, 0), ("ipro", 0, 0), ("imis", 0, 0), ("iimg", 0, 0)
ACC, GYRO = ("irim", 0, 0), ("irim", 1, 0)

CASES = {
    "hand_2": {
        "script": "embodiments/neuromakerstem/hand_2/controller.py",
        "areas": [(SERVO, [5, 1, 10])],
        "outputs": [(SERVO, [1, 0, 0], "40,100,40,40,40"), (SERVO, [1, 0, 9], "40,0,40,40,40")],
    },
    "petoi": {
        "script": "embodiments/petoi/pyserial/controller.py",
        "env": {"FAKE_SERIAL": r"0 45 0 0 0 0 0 0 -90\n0.5 90 0 0 0 16384\n"},
        "areas": [(SERVO, [9, 1, 10]), (SWITCH, [2, 1, 1]), (JOINT, [9, 1, 10]), (ACC, None)],
        "inputs": [(JOINT, [[1, 0, 2], [8, 0, 9]]), (ACC, [[4, 0, 5]])],
        "outputs": [(SERVO, [2, 0, 0], "i 12 90"), (SERVO, [2, 0, 9], "i 12 -90"),
                    (SWITCH, [0, 0, 0], "gPb"), (SWITCH, [1, 0, 0], '"f"')],
    },
    "arduino_firmata": {
        "script": "embodiments/arduino/pyfirmata/controller.py",
        "env": {"FAKE_SERIAL": "firmata"},
        "areas": [(SERVO, [2, 1, 10]), (SWITCH, [5, 1, 1]), (MISC, [3, 1, 1]), (DISTANCE, [6, 1, 10])],
        "inputs": [(MISC, [[0, 0, 0]])],
        "outputs": [(SWITCH, [0, 0, 0], r"\u0090\b"), (SERVO, [0, 0, 0], r"\u00e94\u0001")],
    },
    "arduino_motion": {
        "script": "embodiments/arduino/pyserial/pyserial_experiment/controller.py",
        "env": {"FAKE_SERIAL": r"[[0,0,9.8],[5,0,0]]\nnoise\n"},
        "areas": [(ACC, None), (GYRO, None)],
        "inputs": [(GYRO, [[0, 0, 0]]), (ACC, [[4, 0, 0]])],
    },
    "ir_remote": {
        "script": "embodiments/arduino/pyserial/ir_remote/controller.py",
        "env": {"FAKE_SERIAL": r"42\n"},
        "areas": [(MISC, [100, 1, 1])],
        "inputs": [(MISC, [[42, 0, 0]])],
    },
    "raspberry_pi": {
        "script": "embodiments/raspberry_pi/controller.py",
        "areas": [(SWITCH, [8, 1, 1]), (MISC, [8, 1, 1])],
        "inputs": [(MISC, [[1, 0, 0]])],
        "outputs": [(SWITCH, [5, 0, 0], '["output", 17, 1]')],
    },
    "microbit": {
        "script": "embodiments/microbit/agent.py",
        "areas": [(SWITCH, [5, 5, 1])],
        "outputs": [(SWITCH, [3, 1, 0], "[1, 1, 3, 1]")],
    },
    "mycobot": {
        "script": "embodiments/elephant_robotics/pure_python_mycobot/controller.py",
        "areas": [(SERVO, [5, 1, 10]), (JOINT, [5, 1, 10])],
        "inputs": [(JOINT, [[0, 0, 0]])],
        "outputs": [(SERVO, [1, 0, 0], '["set_encoder", 3, 3400, 50]'),
                    (SERVO, [4, 0, 9], '["set_encoder", 6, 150, 50]')],
    },
    "freenove_car": {
        "script": "embodiments/freenove/feagi_connector_freenove/feagi_connector_freenove/controller.py",
        "package": True,
        "env": {"FAKE_CAMERA": "1"},
        "areas": [(WHEEL, [4, 1, 9]), (SERVO, [2, 1, 10]), (SWITCH, [8, 1, 1]), (CAMERA, None),
                  (MISC, None), (("imis", 0, 1), None), (DISTANCE, [1, 1, 10])],
        "inputs": [(DISTANCE, [[0, 0, 0]])],
        "outputs": [(SWITCH, [3, 0, 0], '["light", 3, '), (WHEEL, [0, 0, 0], '["pwm", 13, 15]'),
                    (WHEEL, [0, 0, 8], '["pwm", 9, 15]'), (SERVO, [0, 0, 0], '["pwm", 40, ')],
    },
    "misty": {
        "script": "embodiments/furhat_robotics/misty/controller.py",
        "args": ["--robot", "misty.test"],
        "areas": [(WHEEL, [2, 1, 9]), (SERVO, [5, 1, 10]), (CAMERA, None)],
        "outputs": [(WHEEL, [0, 0, 0], '"LinearVelocity": 100'), (WHEEL, [1, 0, 8], '"AngularVelocity": -100'),
                    (SERVO, [2, 0, 0], "/api/head"), (SERVO, [4, 0, 0], "/api/arms")],
    },
    "tello": {
        "may_say": "Emergency stop",
        "script": "embodiments/ryze_robotics/tello/controller.py",
        "areas": [(SWITCH, [7, 1, 1]), (WHEEL, [4, 1, 9]), (CAMERA, None), (ACC, None), (DISTANCE, None)],
        "inputs": [(GYRO, [])],
        "outputs": [(SWITCH, [0, 0, 0], '"takeoff"'), (WHEEL, [1, 0, 0], '["rc", 0, 50, 0, 0]'),
                    (WHEEL, [3, 0, 8], '["rc", 0, 0, 0, -50]'), (SWITCH, [2, 0, 0], '"flip f"'),
                    (SWITCH, [1, 0, 0], '"land"'), (SWITCH, [6, 0, 0], '"emergency"')],
    },
    "muse": {
        "script": "embodiments/interaxon/controller.py",
        "areas": [(MISC, [4, 1, 10])],
        "inputs": [(MISC, [[1, 0, 0], [2, 0, 9]])],
    },
    "phone": {
        "script": "embodiments/generic_mobile/controller.py",
        "udp": (1234, '{"accelerometer": {"0": 0, "1": 0, "2": 9.8}, "gyro": {"0": 10, "1": 0, "2": 0}}'),
        "areas": [(ACC, None), (GYRO, None)],
        "inputs": [(GYRO, [[0, 0, 0]])],
    },
    "microphone": {
        "script": "embodiments/neuraville/audio_capture/audio_capture.py",
        "areas": [(MISC, [64, 16, 1])],
        "inputs": [(MISC, [[33, 15, 0]])],
    },
    "webots": {
        "script": "simulators/webots/FEAGI-controller.py",
        "areas": [(WHEEL, [2, 1, 9]), (SERVO, [1, 1, 10]), (SWITCH, [1, 1, 1]), (CAMERA, None), (ACC, None),
                  (DISTANCE, None), (("ipro", 0, 1), None), (("ipro", 0, 2), None), (JOINT, [2, 1, 10]),
                  (MISC, None), (("imis", 0, 1), None), (("imis", 0, 2), None)],
        "inputs": [(GYRO, [[0, 0, 0]]), (JOINT, [[0, 0, 0]])],
        "outputs": [(WHEEL, [0, 0, 0], '["velocity", "wheel a", 10.0]'), (WHEEL, [1, 0, 8], '["velocity", "wheel b", -10.0]'),
                    (SERVO, [0, 0, 0], '["position", "arm", "1.0'), (SWITCH, [0, 0, 0], '["led", "lamp", 1]')],
    },
    "gazebo_smart_car": {
        "script": "simulators/gazebo/controller.py",
        "areas": [(WHEEL, [4, 1, 9]), (SERVO, [2, 1, 10]), (CAMERA, None), (ACC, None), (DISTANCE, None)],
        "inputs": [(GYRO, [[0, 0, 0]])],
        "outputs": [(WHEEL, [2, 0, 0], '["publish", "/M2", "data: 6"]'), (SERVO, [0, 0, 0], '["publish", "/S0", "data: 3.1"]')],
    },
    "gazebo_twist": {
        "script": "simulators/gazebo/controller.py",
        "args": ["--robot", "generic_controller"],
        "areas": [(WHEEL, [2, 1, 9]), (CAMERA, None)],
        "outputs": [(WHEEL, [1, 0, 0], "linear: {x: 0.0}, angular: {z: 1.0}")],
    },
    "bittle": {
        "script": "embodiments/petoi/bittle/controller.py",
        "env": {"FAKE_BLE": "Bittle01"},
        "areas": [(SERVO, [9, 1, 10]), (GYRO, None)],
        "inputs": [(GYRO, [[0, 0, 0]])],
        "outputs": [(SERVO, [2, 0, 0], '"i 12 90"'), (SERVO, [0, 0, 9], '"i 0 -90"')],
    },
    "lite6": {
        "script": "embodiments/ufactory/lite_6/controller.py",
        "args": ["--robot", "arm.test"],
        "areas": [(SERVO, [6, 1, 10]), (SWITCH, [4, 1, 1]), (JOINT, [6, 1, 10])],
        "inputs": [(JOINT, [[0, 0, 0], [5, 0, 9]])],
        # joint 1 and 6 stay where the arm was
        "outputs": [(SERVO, [1, 0, 0], '["move", [340, 100, 30, 0, 0, -340], 50'), (SWITCH, [0, 0, 0], '["vacuum", true]'),
                    (SWITCH, [1, 0, 0], '["vacuum", false]'), (SWITCH, [3, 0, 0], '["close"]')],
    },
    "freenove_dog": {
        "script": "embodiments/freenove/robot_dog/controller.py",
        "env": {"FAKE_CAMERA": "1"},
        "areas": [(SERVO, [16, 1, 10]), (SWITCH, [8, 1, 1]), (CAMERA, None), (DISTANCE, [1, 1, 10])],
        "inputs": [(DISTANCE, [[0, 0, 0]])],
        "outputs": [(SERVO, [15, 0, 0], '["servo", 15, 471]'), (SWITCH, [2, 0, 0], '["light", 2, 16711680]')],
    },
    "laser_scanner": {
        "script": "embodiments/hokuyo/hokuyo_uam_05lp/src/robot.py",
        "areas": [(DISTANCE, [32, 1, 10])],
        "inputs": [(DISTANCE, [[1, 0, 0]])],
    },
    "trainer": {
        "script": "embodiments/neuraville/feagi_trainer/controller.py",
        "args": ["--location"],
        "areas": [(CAMERA, None), (MISC, [10, 10, 1]), (SWITCH, [10, 10, 1]), (("omis", 0, 1), [32, 16, 1])],
        "inputs": [(MISC, [[0, 0, 0]])],
        "page": "http://127.0.0.1:4001/latest_ids",
        "outputs": [(SWITCH, [0, 0, 0], '"feagi_image_id":"0-0-0"'), (SWITCH, [3, 2, 0], '"feagi_image_id":"3-2-0"')],
    },
    "cutebot": {
        "script": "embodiments/elecfreaks/cutebot/controller.py",
        "env": {"FAKE_BLE": "BBC micro:bit [zuvat]"},
        "areas": [(WHEEL, [2, 1, 9]), (MISC, [2, 1, 1]), (("imis", 0, 1), [1, 1, 10]), (DISTANCE, None), (ACC, None)],
        "inputs": [(MISC, [[0, 0, 0]]), (("imis", 0, 1), [[0, 0, 0]])],
        "outputs": [(WHEEL, [0, 0, 0], '"000299#"'), (WHEEL, [1, 0, 8], '"199200#"')],
    },
    "template": {
        "script": "embodiments/template/controller.py",
        "areas": [(WHEEL, [2, 1, 9]), (SERVO, [2, 1, 10]), (SWITCH, [1, 1, 1]), (DISTANCE, [1, 1, 10])],
    },
}
