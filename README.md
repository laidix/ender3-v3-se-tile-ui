<h1 align="center"><img src="docs/banner.png" alt="Tile UI, a clean screen for the Ender-3 V3 SE with Klipper"></h1>

<p align="center">
<a href="#you-need"><b>Install</b></a> ·
<a href="https://laidix.github.io/ender3-v3-se-tile-ui/display/tile-ui-display.html"><b>Display file</b></a> ·
<a href="docs/using.md"><b>Using it</b></a> ·
<a href="#help"><b>Help</b></a> ·
<a href="CHANGELOG.md"><b>Changelog</b></a>
</p>

A clean, modern interface for the stock Creality Ender-3 V3 SE screen. The model you
print is the progress bar: it fills with color layer by layer, straight from the G-code.

![Main screen, getting ready, printing, temperature graph, pause, time left, message, done](docs/printing.png)

## Features

<table>
<tr>
<td align="center" width="33%"><img src="docs/icons/print.png" width="56" alt=""><br><b>The model fills with color</b><br>layer by layer</td>
<td align="center" width="33%"><img src="docs/icons/pause.png" width="56" alt=""><br><b>Pause at any layer</b><br>before or while printing</td>
<td align="center" width="33%"><img src="docs/icons/stop.png" width="56" alt=""><br><b>Emergency stop</b><br>hold the knob</td>
</tr>
<tr>
<td align="center" width="33%"><img src="docs/icons/preheat.png" width="56" alt=""><br><b>Temperature graph</b><br>nozzle and bed</td>
<td align="center" width="33%"><img src="docs/icons/macro.png" width="56" alt=""><br><b>Your macros</b><br>on their own tile</td>
<td align="center" width="33%"><img src="docs/icons/settings.png" width="56" alt=""><br><b>Your setup</b><br>two layouts, four languages</td>
</tr>
</table>

<details>
<summary><b>All features</b></summary>
<br>

**Printing**

- The model fills with color up to the current layer, no matter how small or large it is
- Scroll through the layers before printing, and pause before any of them
- Turn the knob while printing for a temperature graph and live numbers
- Heating, homing and leveling before the first line, with a percentage that learns
  from the last print (kept in `~/.cache/e3v3se_ui.json`)
- Skip a single part, print the same file again
- File list with previews
- English, German, Dutch and Italian. [Add your own language](docs/languages.md)

**Filament**

- Change filament on one screen, with one progress bar for all steps
- Load, unload and purge
- Spoolman: choose the spool, see what is left, model in the spool's color
- A question before the print if the spool is another material than the file needs

**Printer**

- Calibration: bed leveling, Z offset with a sheet of paper, fan test, heater tuning
- Preheat for PLA, PETG, ABS, ASA, TPU and materials of your own
- Your macros on their own tile of the main screen
- Bed mesh map, temperature graph, sensors, print statistics

**Screen**

- Upright or sideways, orange or green
- Start-up picture with the version, the time left in large digits while printing
- Clock when idle; order of the files, dimming, language and animations can be set on the screen
- QR codes for Mainsail and the help, errors show the way to it

</details>

![Files, tune, heater tuning, bed mesh, stop, emergency stop, error, QR code](docs/menus.png)

<details>
<summary><b>More pictures</b>: filament, green</summary>
<br>

![Changing filament](docs/filament.png)
![Green](docs/green.png)

</details>

These pictures come from the simulator in `tests/`.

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

Choose **Sideways** on the page and add `layout: sideways` to `[e3v3se_ui]`. Both have to
match: with the wrong setting the screen is cut off.

The display needs a holder for it, you can print
**[this mount](https://www.printables.com/model/1997029-ender-3-v3-se-horizontal-screen-mount-for-tile-ui)**.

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

### Updating from 1.0

2.0 needs a **new display file** and the new module, one without the other shows wrong
pictures. Make and flash the file as in [step 1](#1-display-firmware), then on the
Raspberry Pi, while nothing is printing:

```
cd ~/ender3-v3-se-tile-ui && git checkout main && git pull && ./install.sh
```

Your `printer.cfg` stays as it is.

## Settings

All are optional and go into `[e3v3se_ui]`.

| Setting | Default | Meaning |
|---|---|---|
| `accent` | `orange` | `orange` or `green`, must match the display firmware |
| `layout` | `upright` | `sideways` for a display turned by 90 degrees, needs its own display file |
| `bed_size` | from the axes | Bed size in mm, if `position_max` of X and Y does not match it |
| `model_zoom` | automatic | Largest zoom of the model. Smaller numbers keep small models small; `1` is the scale at which the whole bed would fit |
| `spool_color` | `True` | Draw the model in the color of the Spoolman spool |
| `preheat_pla`, `preheat_petg`, `preheat_abs`, `preheat_asa`, `preheat_tpu` | `200, 60` / `230, 80` / `240, 90` / `250, 95` / `220, 50` | Nozzle and bed temperature. Any other name adds a material of your own, for example `preheat_nylon: 250, 70` |
| `load_length`, `unload_length` | `60` | Filament length in mm |
| `animations` | `True` | The frame of the selected row stretches to the next one, bars grow smoothly. Can also be set on the screen |
| `fast_drawing` | `True` | Uses our own command in the display file. `False` if the model stays invisible with an older file |
| `dim_after` | `300` | Seconds until the screen dims, `0` for never |
| `screensaver` | `True` | Show a clock when idle |
| `beeper_pin` | none | Turns the sounds on. `PB0` for the mainboard of the Ender-3 V3 SE. Remove other sections that use this pin |
| `ui_language` | `en` | `de`, `nl` or `it`. Can also be set on the screen: *Settings*, *Screen*, *Language* |
| `moonraker_url` | `http://127.0.0.1:7125` | For Spoolman and statistics |

## Help

The QR code on the screen leads to the same list on the
[start page](https://laidix.github.io/ender3-v3-se-tile-ui/#help).

What Klipper says, and what usually helps:

| Message | What to do |
|---|---|
| Must home axis first | *Control*, *Auto home* |
| Move out of range | The file is too large for the bed, or the wrong printer is chosen in the slicer |
| Extrude below minimum temp | Heat the nozzle first, *Preheat* |
| Extrude only move too long | The slicer or a macro loads more filament at once than `max_extrude_only_distance` allows |
| Unknown command | A macro is missing in `printer.cfg`, or its name is misspelled |
| No trigger on probe after full movement | Look at the probe and its cable, and if the nozzle can reach the bed |
| Probe triggered prior to movement | Something touches the probe, or its pin is bent or dirty |
| Heater not heating at expected rate | Switch the printer off. Look at the heater and the sensor, if one is loose or has a broken cable |
| ADC out of range | Switch the printer off. A temperature sensor is broken or not connected |
| Lost communication with MCU | The USB cable, or the power supply of the Raspberry Pi is too weak |

- **After an emergency stop:** look if the nozzle touches the bed. Home the printer before you
  do anything else. More in [docs/using.md](docs/using.md#emergency-stop)
- **Something is wrong with the screen:** [docs/troubleshooting.md](docs/troubleshooting.md)
- **All functions:** [docs/using.md](docs/using.md)

## More

- [Using the screen](docs/using.md): printing, filament, calibration and settings
- [The "Preparing" screen](docs/start-macro.md): how your start macro is read
- [Troubleshooting](docs/troubleshooting.md)
- [How it works](docs/how-it-works.md): the display, the layers and the speed
- [Development](docs/development.md): files, build, simulator and tests
- [Changelog](CHANGELOG.md)

## Credits

- [jpcurti](https://github.com/jpcurti/ender3-v3-se-klipper-with-display): the
  Klipper fork and display driver this module builds on
- [eduard-sukharev](https://github.com/eduard-sukharev/TJC-firmware-reverse-engineering):
  decoding the display firmware
- [JetBrains Mono](https://github.com/JetBrains/JetBrainsMono), SIL Open Font License,
  included in `tools/fonts`
- [Klipper](https://github.com/Klipper3d/klipper)

Made by [laidix](https://github.com/laidix) together with Claude, an AI by
Anthropic, which wrote most of the code.

Not affiliated with Creality or Prusa Research. License: GPLv3.
