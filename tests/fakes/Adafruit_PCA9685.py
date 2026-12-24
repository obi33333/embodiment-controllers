from fake_log import log


class PCA9685:
    def set_pwm_freq(self, hz): log("hz", hz)
    def set_pwm(self, channel, on, off): log("servo", channel, off)
    def set_all_pwm(self, on, off): log("all", off)
