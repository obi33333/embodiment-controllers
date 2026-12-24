# Webots 
A python-based Webots controller that connects Webots to FEAGI. The controller automatically generates cortical areas based on the sensors and actuators that the Webots robot has. The user can then create the desired connections between cortical areas using the FEAGI Playground/Brain Visualizer.

## Setting Up FEAGI
Instructions on setting up FEAGI can be found [here](https://github.com/feagi/feagi/wiki/Deployment)

## Installing Webots
- Download and install [Webots](https://cyberbotics.com/doc/guide/installation-procedure)
- Compatible with Windows, macOS, and Linux
- Recommended: Install latest stable version
- Ensure Python 3.8 or higher is installed on your system

## Running the Controller
### Running the Controller Externally
  1. Ensure that FEAGI is running
  2. In Webots, click the drop down arrow next to the robot node in the scene tree (the panel on the left)
  3. Click on controller, then click on select
  4. In the window that pops up, choose "<extern\>" then hit OK
  5. In a terminal, navigate to bin directory of webots. On Windows, you can get the path by clicking "Open file location" after right clicking the Webots desktop shortcut
  6. Type the following command, depending on your operating system. \
    Windows: `webots-controller.exe [options] path/to/controller/file` \
    macOS: `$WEBOTS_HOME/Contents/MacOS/webots-controller [options] path/to/controller/file` \
    Linux: `$WEBOTS_HOME/webots-controller [options] path/to/controller/file` 

   More information about running an external controller in Webots, such as options can be found [here](https://cyberbotics.com/doc/guide/running-extern-robot-controllers?version=released)


The controller is `FEAGI-controller.py`. Install `requirements.txt` first, and give FEAGI's address with
`--ip` and `--port` if it is on another computer.

## What works

The controller looks at the robot's own devices. Devices of one kind are in the order of their names.

- To the brain: Accelerometer, Gyro, Camera, Compass, DistanceSensor, InertialUnit, Lidar (32 directions),
  PositionSensor, Radar (the nearest target), TouchSensor
- From the brain: LED, motors with limits (as servos) and motors without limits (as wheels)

Give a motor `minPosition` and `maxPosition` to make it a servo. Not used yet: GPS, LightSensor, RangeFinder,
Receiver, Brake, Connector, Display, Emitter, Muscle, Pen, Propeller, Speaker, Track.

`generic_controller.py`, `capabilities_generator.py` and `standalone_generate_capabilities.py` are the old version.
