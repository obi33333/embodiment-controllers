# Raspberry Pi

Run this on the Pi itself. FEAGI may run on another computer.

```bash
pip install -r requirements.txt
python controller.py --ip <FEAGI's address> --outputs 17,22 --inputs 18,23
```

Pin numbers are the BCM ones (GPIO17 is 17). Without `--outputs` and `--inputs`, these are used:

![image](_static/GPIO.png)

- Outputs: 2, 3, 4, 5, 6, 17, 22, 27
- Inputs: 15, 16, 18, 20, 21, 23, 24, 25

The brain gets one voxel for each pin, **in the order you give them**: with `--outputs 17,22`, voxel 0
is GPIO17 and voxel 1 is GPIO22. A pin is on while its neuron fires. `--analog 8` also reads an
MCP3008 chip.

## Example with LED
You can utilize various examples available in Raspberry PI tutorials. For instance, I obtained the sample image from [here](https://projects.drogon.net/raspberry-pi/gpio-examples/tux-crossing/gpio-examples-1-a-single-led/). You can see it here:

![image](_static/led_sample.jpg)

The key distinction between tutorials and FEAGI is that you don't have to be concerned about the coding aspect. 
All you need to do is connect your electronics or follow the provided diagram, as shown above. 
It will function instantly. You can also plug and unplug in real-time. 
Returning to the LED example, you connect the positive end to pin 17 (GPIO17) and the ground to the negative end. 
Run `python controller.py --outputs 17` and fire voxel 0 of the output area: the LED lights up.

## Example with switch button

Using the image from [here](http://razzpisampler.oreilly.com/ch07.html).

![image](_static/switch_button.png)

Run `python controller.py --inputs 18`. Since this switch button will return 
`False` if you press the button, 
cutting off the electricity, that's how it is set up in the diagram. You can adjust it to meet your needs. 
FEAGI is extremely flexible for that. 
So, using the diagram above, the voxel of the input area fires until you press the button, at which point the red voxel will disappear.
