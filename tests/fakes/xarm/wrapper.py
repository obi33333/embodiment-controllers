from fake_log import log


class XArmAPI:
    error_code = 0
    def __init__(self, address): log("arm", address)
    def motion_enable(self, enable): log("enable", enable)
    def set_mode(self, mode): log("mode", mode)
    def set_state(self, state): log("state", state)
    def get_servo_angle(self): return 0, [340.0, 0.0, 30.0, 0.0, 0.0, -340.0, 0.0]
    def set_servo_angle(self, angle, speed, wait): log("move", [round(a) for a in angle], speed)
    def set_vacuum_gripper(self, on): log("vacuum", on)
    def open_lite6_gripper(self): log("open")
    def close_lite6_gripper(self): log("close")
    def disconnect(self): log("disconnect")
