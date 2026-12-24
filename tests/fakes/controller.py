"""Webots' own module, with one robot that has a device of every kind."""
import math
import time
from types import SimpleNamespace

from fake_log import log
from fake_scene import picture


class Device:
    def __init__(self, name): self.name = name
    def getName(self): return self.name  # noqa: N802
    def enable(self, step): self.enabled = True


class Motor(Device):
    def __init__(self, name, low, high): super().__init__(name); self.low, self.high = low, high
    def getMinPosition(self): return self.low  # noqa: N802
    def getMaxPosition(self): return self.high  # noqa: N802
    def getMaxVelocity(self): return 10.0  # noqa: N802
    def setPosition(self, p): log("position", self.name, str(p))  # noqa: N802
    def setVelocity(self, v): log("velocity", self.name, round(v, 2))  # noqa: N802


class LED(Device):
    on = 0

    def set(self, value):
        if value != self.on:
            self.on = value
            log("led", self.name, value)


class Camera(Device):
    def getWidth(self): return 64  # noqa: N802
    def getHeight(self): return 48  # noqa: N802
    def getImage(self):  # noqa: N802
        import numpy as np
        return np.dstack([picture(64, 48), np.full((48, 64), 255, np.uint8)]).tobytes()


class Accelerometer(Device):
    def getValues(self): return [0.0, 0.0, 9.8]  # noqa: N802
class Gyro(Device):
    def getValues(self): return [10.0, 0.0, 0.0]  # noqa: N802
class Compass(Device):
    def getValues(self): return [1.0, 0.0, 0.0]  # noqa: N802
class InertialUnit(Device):
    def getRollPitchYaw(self): return [math.pi, 0.0, 0.0]  # noqa: N802


class DistanceSensor(Device):
    def getLookupTable(self): return [0.0, 1000.0, 0.0, 0.1, 0.0, 0.0]  # noqa: N802
    def getValue(self): return 1000.0  # noqa: N802


class PositionSensor(Device):
    def __init__(self, name, motor): super().__init__(name); self.motor = motor
    def getMotor(self): return self.motor  # noqa: N802
    def getValue(self): return 1.0 if self.motor.low else math.nan  # noqa: N802


class TouchSensor(Device):
    def getType(self): return 0  # noqa: N802
    def getValue(self): return 1.0  # noqa: N802


class Lidar(Device):
    def getHorizontalResolution(self): return 100  # noqa: N802
    def getMaxRange(self): return 5.0  # noqa: N802
    def getRangeImage(self): return [0.0] * 3 + [math.inf] * 97  # noqa: N802


class Radar(Device):
    def getMaxRange(self): return 50.0  # noqa: N802
    def getTargets(self): return [SimpleNamespace(distance=0.0)]  # noqa: N802


class Robot:
    def __init__(self):
        wheel, arm = Motor("wheel a", 0, 0), Motor("arm", -1.0, 1.0)
        self.devices = [Motor("wheel b", 0, 0), wheel, arm, LED("lamp"), Camera("eye"),
                        Accelerometer("acc"), Gyro("gyro"), Compass("compass"), InertialUnit("imu"),
                        DistanceSensor("near"), PositionSensor("arm at", arm), PositionSensor("wheel at", wheel),
                        TouchSensor("bumper"), Lidar("lidar"), Radar("radar")]

    def getBasicTimeStep(self): return 32.0  # noqa: N802
    def getNumberOfDevices(self): return len(self.devices)  # noqa: N802
    def getDeviceByIndex(self, i): return self.devices[i]  # noqa: N802
    def step(self, ms): time.sleep(ms / 1000); return 0
