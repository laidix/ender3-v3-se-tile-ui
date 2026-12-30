# Tile UI for the Ender-3 V3 SE display (Klipper)

A new interface for the stock Creality Ender-3 V3 SE screen, inspired by the
look of Prusa's printers. It draws the model on the bed layer by layer while it
prints, straight from the G-code.

> **Updating from a version before 28 December 2026, 22:30?** Flash the new
> display file first, then run `install.sh`. The display now has a drawing command
> of our own. With an older file, the model stays invisible.

> **Version 2.0 is in progress** on the branch
> [2.0](https://github.com/laidix/ender3-v3-se-tile-ui/tree/2.0): every screen in a new,
> cleaner design, filament change, calibration and more. This page describes the released
> version 1.0.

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

- An Ender-3 V3 SE that runs Klipper with Moonraker, on a Raspberry Pi or similar
- [jpcurti's Klipper fork](https://github.com/jpcurti/ender3-v3-se-klipper-with-display)
  in place of the normal Klipper: **Tile UI does not work without it**, see
  [step 0](#0-klipper-with-display-support)
- Creality's stock display file: `tjc.tft` from the folder `TJC_SET` of the
  [firmware package](https://www.creality.com/pages/download-ender-3-v3-se) 1.0.6 or
  1.1.0, it is the same in both. It belongs to Creality and is not included.
- A FAT32 microSD card for the display

## 0. Klipper with display support

Normal Klipper cannot talk to this display. The fork by jpcurti can, and it is needed
in **two places**: on the Raspberry Pi and as firmware on the printer's mainboard.
Skip this step if the original display menu already works with Klipper.

1. On the Raspberry Pi, while nothing is printing, put the fork in the place of the
   normal Klipper. The old folder is kept, `printer.cfg` is not touched:

   ```
   sudo systemctl stop klipper
   mv ~/klipper ~/klipper-original
   git clone https://github.com/jpcurti/ender3-v3-se-klipper-with-display ~/klipper
   ```

2. Flash the mainboard with the firmware of the fork. Its
   [guide](https://github.com/jpcurti/ender3-v3-se-klipper-with-display#installation)
   explains the settings, which depend on the version of your mainboard.
3. Add `[e3v3se_display]` to `printer.cfg` and start Klipper again:
   `sudo systemctl start klipper`

**Continue only when the display shows the original menu and reacts to the knob.** It
has to run Creality's display firmware from the package 1.0.6 or 1.1.0.

## 1. Display firmware

1. Open the
   **[display file page](https://laidix.github.io/ender3-v3-se-tile-ui/display/tile-ui-display.html)**.
   It also works offline: download [tile-ui-display.html](display/tile-ui-display.html).
2. Choose the color and the position of the display, select your stock file and click
   **Make tjc.tft**. The page checks both files. Nothing is uploaded.
3. Put `tjc.tft` into a folder `TJC_SET` on a FAT32 microSD card (4096 byte clusters).
4. Switch the printer off, put the card into the slot on the side of the screen, switch
   it on and wait for the update. Switch it off again and remove the card.

Keep the stock file: flashing it the same way brings back the original pictures.
You flash at your own risk.

### Sideways

The display can also be used turned by 90 degrees, with the knob on the right:

![Sideways](docs/sideways.png)

Choose **Sideways** on the page and add `layout: sideways` to `[e3v3se_ui]`. You need a
holder for it. Both have to match: with the wrong setting the screen is cut off.

## 2. Klipper module

On the Raspberry Pi, while nothing is printing:

```
git clone https://github.com/laidix/ender3-v3-se-tile-ui ~/ender3-v3-se-tile-ui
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
| `layout` | `upright` | `sideways` for a display turned by 90 degrees, needs its own display file |
| `bed_size` | from the axes | Bed size in mm, if `position_max` of X and Y does not match it |
| `model_zoom` | automatic | Camera zoom. `1` always shows the whole bed; from 1.6 to 4.4 the nearest stored view that fits is used |
| `spool_color` | `True` | Draw the model in the color of the Spoolman spool |
| `preheat_pla`, `preheat_petg`, `preheat_tpu` | `200, 60` / `230, 80` / `220, 50` | Nozzle and bed temperature |
| `load_length`, `unload_length` | `60` | Filament length in mm |
| `animations` | `True` | The model grows when it appears, loses its color at the start and is printed once more at the end |
| `fast_drawing` | `True` | Uses our own command in the display file. `False` if the model stays invisible with an older file |
| `dim_after` | `300` | Seconds until the screen dims, `0` for never |
| `screensaver` | `True` | Show a clock when idle |
| `moonraker_url` | `http://127.0.0.1:7125` | For Spoolman and statistics |

## More

- [Using the screen](docs/using.md): pages, buttons, pauses and colors
- [The "Getting ready" screen](docs/start-macro.md): how your start macro is read
- [Troubleshooting](docs/troubleshooting.md)
- [How it works](docs/how-it-works.md): the display, the layers and the speed
- [Development](docs/development.md): files, build, simulator and tests
- [Changelog](CHANGELOG.md)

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
