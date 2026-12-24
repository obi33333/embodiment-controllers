from types import SimpleNamespace

from fake_log import log
from fake_scene import picture


class Tello:
    def connect(self): log("connect")
    def streamon(self): pass
    def end(self): log("end")
    def get_frame_read(self): return SimpleNamespace(frame=picture(960, 720))
    def send_command_without_return(self, command): log("command", command)
    def send_rc_control(self, *values): log("rc", *values)

    def get_current_state(self):
        return {"pitch": 0, "roll": 90, "yaw": 0, "agx": 0.0, "agy": 0.0, "agz": -999.0, "tof": 10, "bat": 87}
