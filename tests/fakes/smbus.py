from fake_log import log


class SMBus:
    _seen = {}
    def __init__(self, bus): pass
    def write_byte(self, address, value): pass
    def read_byte(self, address): return 198  # 2.56 V, a battery at 7.7 V
    def read_byte_data(self, address, register): return 200

    def write_byte_data(self, address, register, value):
        if self._seen.get(register) != value:
            self._seen[register] = value
            log("pwm", register, value)
