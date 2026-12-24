# Gazebo

## Information
- Version: gz only
- Programming: sdf, python

# Run it

```bash
gz sim -r models/smart_car/free_world.sdf        # Mac: see Gazebo's own guide
```

In a second terminal, in this folder:

```bash
pip install -r requirements.txt
python controller.py --robot smart_car
```

`--robot taffy_bot` is the other example. If the robot is not in the open world yet, add `--add`.

# Your own robot

Copy `models/smart_car/robot.json`, name the topics of your robot, and give its path with `--robot`:

| Key | What |
|---|---|
| `wheels` | `topic`, `speed` (rad/s at full speed) |
| `servos` | `topic`, `min`, `max`, `start` |
| `drive` | `topic` of a Twist, `speed` (m/s), `turn` (rad/s). Wheel 0 is forward and back, wheel 1 turns |
| `cameras`, `motion` | topics |
| `distance` | `topic`, `max` (m) |

`gz topic -l` lists the topics of the open world. `models/generic_controller/robot.json` is an example
with one Twist topic. The `controller.py` files inside `models` are the old ones; they need the retired
`feagi_connector` library.

`gazebo_paser` turns an SDF file into the old `capabilities.json`.

# Set up instructions  
There are three different ways to install Gazebo. Fortunately, Gazebo supports all platforms. The Windows OS has a slightly unique setup for installing Gazebo since it uses WSL, which is essentially a Linux environment. So, technically, you are only installing Gazebo on Linux or Mac.

## Windows 11 set up
- wsl --install
- sudo apt-get update
- sudo apt-get install curl lsb-release gnupg
- sudo curl https://packages.osrfoundation.org/gazebo.gpg --output /usr/share/keyrings/pkgs-osrf-archive-keyring.gpg
- echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/pkgs-osrf-archive-keyring.gpg] http://packages.osrfoundation.org/gazebo/ubuntu-stable $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/gazebo-stable.list > /dev/null
- sudo apt-get update
- sudo apt-get install gz-harmonic

## Mac (Apple Silicon)
- ulimit -n unlimited 
- /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/master/install.sh)" 
- brew tap osrf/simulation
- brew install gz-ionic

## Linux (24.04)
- sudo apt-get update
- sudo apt-get install lsb-release gnupg
- sudo curl https://packages.osrfoundation.org/gazebo.gpg --output /usr/share/keyrings/pkgs-osrf-archive-keyring.gpg
- echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/pkgs-osrf-archive-keyring.gpg] http://packages.osrfoundation.org/gazebo/ubuntu-stable $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/gazebo-stable.list > /dev/null
- sudo apt-get update
- sudo apt-get install gz-ionic

# Communication using protobuf
data coming from the gazebo and their topic has a documentation which is here:
https://gazebosim.org/api/msgs/11/install.html

https://gazebosim.org/docs/latest/getstarted/

https://gazebosim.org/api/transport/14/python.html

https://gazebosim.org/api/transport/14/installation.html

This allows you to obtain directly from the python, cpp, or protobuf. As right now, it's not an easy way to set up and build the gazebo without having a cmake to be built.
