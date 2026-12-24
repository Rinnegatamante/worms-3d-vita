# Worms 3D Vita

<img src="shot1.png"></img><br>

Port of Worms 3D (PS2) for PSVita through a custom static recompiler.

## Features

- 960x544 internal resolution with MSAA 4x.
- Up to 60 FPS with optional framelock at 30 (Enabled by default)
- True widescreen support (Enabled by default).
- Possibility to invert Y axis.

## Special Controls

- L2 / R2 are mapped to the left / right half of the rear touchpad.
- L3 / R3 are mapped to the bottom left / bottom right corners of the touchscreen.
- Tapping the top left corner of the touchscreen opens the port's own options menu.

## How to Install

- Install the vpk from the Release tab.
- Place the iso file of `Worms 3D (SLUS-20894 NTSC-U)` for PS2 named as `worms3d.iso` in `ux0:data/worms3d`. Other versions of the game are not supported.
- (Optional) Convert the game videos. Without this step, the game will just skip them:
  - Install [Python](https://www.python.org/) 3.8 or newer and [FFmpeg](https://ffmpeg.org/) on your PC.
  - Download [make_movies.py](make_movies.py) and run `python make_movies.py "worms3d.iso"`.
  - Copy the resulting `movies` folder in `ux0:data/worms3d`.

## Changelog

### v.1.0.1

- Added two new settings in the options menu: `Invert Y Axis (Aim)` for the first person view and `Invert Y Axis (Movement)` for the third person camera.
- Fixed a bug causing some lighting bugs under certain camera angulations.
- Fixed a bug causing some models to flicker due to incorrect frame interpolation across mid-frames.

### v.1.0

- Initial release.

## Credits

- Maxx for the Livearea assets.
