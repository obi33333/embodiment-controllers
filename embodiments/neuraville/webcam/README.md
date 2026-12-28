# Webcam

Sends a webcam into a FEAGI brain. It also takes video files, pictures and your screen.

## Set up

Python 3.10 or newer, once:

```bash
cd embodiment-controllers/embodiments/neuraville/webcam
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Use

Start FEAGI, then:

```bash
python controller.py                          # first webcam
python controller.py --device 1               # another webcam
python controller.py --device 0,1             # two webcams
python controller.py --video clip.mp4 --loop  # a video or GIF
python controller.py --image photo.png        # one picture
python controller.py --screen                 # your screen (pip install mss)
python controller.py --preview                # also show what the brain gets
```

The controller finds FEAGI's ports itself. For another computer or port, add `--ip` and `--port`.
`Ctrl+C` stops it. If you load another brain or restart FEAGI, it connects again by itself.

## What the brain gets

| Brain | Result |
|---|---|
| Has no vision | Gets one **simple vision** area, 64x64 in colour. `--size` changes that |
| Has simple or segmented vision | The areas it has are used, at their own size |
| Has another device with a camera, such as a robot | The next vision number is used, and the connector says which. `--group` picks one yourself |

`--vision segmented` adds the nine areas of segmented vision instead. `--center` sets how much of
the picture the middle one shows.

**The area looks almost empty?** Only pixels brighter than the area's firing threshold fire. New
areas start at 150 of 255, which is a lot for a normal room. Lower it to about 60.

## Tests

`python -m pytest` needs no camera and no FEAGI.
