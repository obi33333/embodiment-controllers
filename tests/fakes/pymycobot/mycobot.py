from fake_log import log


class MyCobot:
    def __init__(self, port, baud): log("arm", port, baud)
    def set_encoder(self, joint, step, speed): log("set_encoder", joint, step, speed)
    def get_encoder(self, joint): return {1: 3600, 6: -1}.get(joint, 2048)
    def release_all_servos(self): log("release")
