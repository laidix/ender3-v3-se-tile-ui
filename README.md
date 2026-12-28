# Tile UI for the Ender-3 V3 SE display (Klipper)

A new interface for the stock Creality Ender-3 V3 SE screen, inspired by the
look of Prusa's printers. It draws the model on the bed layer by layer while it
prints, straight from the G-code.

![Printing](docs/printing.png)
![Pages and pauses](docs/pages.png)
![Close view of small models](docs/zoom.png)
![Menus](docs/menus.png)
![Green](docs/green.png)

These pictures come from the simulator in `tests/`.

## Features

- Model on the bed at its real place and size, cut open at the current layer.
  The view moves closer for small models
- Scroll through the layers before printing, and pause before any of them
- Turn the knob while printing for a temperature graph and live details
- Heating, homing and leveling before the first line, with a progress bar that
  learns from the last print (kept in `~/.cache/e3v3se_ui.json`)
- Skip a single part of a print
- Temperature graph, bed mesh map, print statistics
- Guided filament loading and unloading
- Spoolman: choose the spool, remaining filament, model in the spool's color
- Save the Z offset from the screen
- Clock screensaver, orange or green colors

## You need

- An Ender-3 V3 SE with
  [jpcurti's Klipper fork](https://github.com/jpcurti/ender3-v3-se-klipper-with-display)
  installed and its screen working
- The stock display file `tjc.tft`. It belongs to Creality and is not included.
- On your PC: Python 3, `pip install cairocffi pillow numpy`, the
  [Inter](https://rsms.me/inter/) font (set `INTER` to the folder with its `.otf`
  files if it is not found), and the `font-tool` branch of the
  [TJC tools](https://github.com/laidix/TJC-firmware-reverse-engineering/tree/font-tool)

## 1. Display firmware

```
export TJC_TOOLS=/path/to/TJC-firmware-reverse-engineering
python3 tools/build.py stock.tft orange
```

Copy the folder `build/orange/TJC_SET` to a FAT32 microSD card (4096 byte
clusters). Switch the printer off, put the card into the slot on the side of the
screen, switch it on and wait for the update. Remove the card afterwards.

Keep the stock file: flashing it the same way brings back the original pictures.
You flash at your own risk.

## 2. Klipper module

On the Raspberry Pi, while nothing is printing:

```
git clone <this repository> ~/ender3-v3-se-tile-ui
~/ender3-v3-se-tile-ui/install.sh
```

In `printer.cfg`, rename the section `[e3v3se_display]` to `[e3v3se_ui]`. Keep it
above the `[e3v3se_display MACRO1]` sections, which stay as they are. After an
update, run `install.sh` again: the restart button of the web interface does not
load new code.

To go back to the original menu, rename the section again and restart.

## Settings

All are optional and go into `[e3v3se_ui]`.

| Setting | Default | Meaning |
|---|---|---|
| `accent` | `orange` | `orange` or `green`, must match the display firmware |
| `bed_size` | from the axes | Bed size in mm, if `position_max` of X and Y does not match it |
| `model_zoom` | automatic | Camera zoom. `1` always shows the whole bed; from 1.6 to 4.4 the nearest stored view that fits is used |
| `spool_color` | `True` | Draw the model in the color of the Spoolman spool |
| `preheat_pla`, `preheat_petg`, `preheat_tpu` | `200, 60` / `230, 80` / `220, 50` | Nozzle and bed temperature |
| `load_length`, `unload_length` | `60` | Filament length in mm |
| `dim_after` | `300` | Seconds until the screen dims, `0` for never |
| `screensaver` | `True` | Show a clock when idle |
| `moonraker_url` | `http://127.0.0.1:7125` | For Spoolman and statistics |

## How it works

- `klipper/e3v3se_ui.py` draws the screens. It extends the fork's display module.
- `klipper/e3v3se_layers.py` runs as a low-priority process. It reads the G-code
  once and stores a small picture for each layer.
- `src/` holds the module's source and the list of image slots,
  `tools/build.py` turns them into the module and the display firmware.
  Edit the files in `src/`, not `klipper/e3v3se_ui.py`.
- `tests/run.sh` runs the real module against a fake printer and an emulated
  display, and saves a picture of every screen.

## Credits

- [jpcurti](https://github.com/jpcurti/ender3-v3-se-klipper-with-display): the
  Klipper fork and display driver this module builds on
- [eduard-sukharev](https://github.com/eduard-sukharev/TJC-firmware-reverse-engineering):
  decoding the display firmware
- [Inter](https://rsms.me/inter/) by Rasmus Andersson, SIL Open Font License
- [Klipper](https://github.com/Klipper3d/klipper)

Made by [laidix](https://github.com/laidix) together with Claude, an AI by
Anthropic, which wrote most of the code.

Not affiliated with Creality or Prusa Research. License: GPLv3.
