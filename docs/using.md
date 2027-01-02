# Using the screen

Turn the knob to choose, click to confirm. In a menu, the first row goes back.

## Before a print

Under **Print**, the file that was printed last comes first. When the knob rests on a file,
its preview, time and filament appear. The preview is the picture from the slicer, so it
needs thumbnails in PNG, best with 96 pixels or more.

Choose a file with a click. The start screen shows the model, the time and
filament from the slicer, and what is left on the spool.

Click **Layers** to scroll through the layers with the knob. Click again on a layer
to plan a pause before it.

## While printing

The model fills with color from the first to the last layer. The tiles show nozzle, bed,
speed and fan. While a heater warms up, its tile also shows the temperature it
heats to right now. If your start macro first heats to 150 and later to 200, it says 150
first.

Turn the knob for two more pages: the temperatures of the last minutes, and speed, flow,
height, filament and more. The small number like `+/-0.4°` is the largest distance from the
goal lately. If it stays above 2 degrees, it is orange, and tuning the heater can help:
*Control*, *Calibration*.

**Click** for the buttons: Tune, Pause and Stop. After 15 seconds without input
they disappear again. While the printer is still getting ready, Stop works differently:
see [Emergency stop](#emergency-stop). A planned pause is announced next to the percentage.

If nobody touches the knob for the time set in *Dim after*, the time left is shown in
large digits. Any turn or click brings the model back.

**Tune** holds speed, flow, fan, temperatures and the Z offset. *Pause at a
layer* and *Skip a part* are there too, and *Filament* while the
print is paused.

- Skipping needs at least two parts, Klipper's `[exclude_object]` and a slicer
  that labels the objects.
- Planned pauses need a `PAUSE` macro. They are forgotten when the
  print ends or Klipper restarts.

*Pressure adv.* in Tune applies until the next restart of Klipper, put the value into
`printer.cfg` to keep it.

## Emergency stop

**Hold the knob** for about three seconds. An orange card counts 3, 2, 1, then the printer
stops. Let go before that, and nothing happens. It works on every
screen and at any time, also for something that was started in Mainsail. The only exception
is measuring the Z offset, where holding the knob saves the position.

While the screen says that the printer is getting ready, there is a faster way: **click**,
then *Stop*. It stops **at once**, without a question. Klipper would only cancel the print
once your start macro has finished, too late if the nozzle digs into the bed.

It does the same as the emergency stop of Mainsail: motors and heaters are switched off
immediately. The knob does not work after that, because the mainboard ignores everything
until it is restarted. So Klipper restarts by itself after a second, and the screen comes
back with a message. The printer has to be homed again, and changes that were not saved,
like the Z offset, are lost.

Once the first plastic is extruded, *Stop* asks first and runs `CANCEL_PRINT` as usual. Use
that one to end a normal print.

This does not replace the power switch. If Klipper itself hangs, switch the printer off.

## Messages

Texts of `M117` and `M118` appear on a card at the lower edge of the main screen and the
print screen, and disappear by themselves. Any turn or click closes them, too.

- In a menu or over the print buttons nothing pops up. The newest message waits until you
  are back, for up to ten minutes
- When many arrive, only the newest one is shown, and after some seconds the tiles come back
- A text that only counts up, like `Layer 7 of 90`, pops up once and not with every layer

*Settings*, *Screen*, *Messages* turns them off.

## Filament

*Change filament* does everything on one screen: it heats, unloads, waits for the new
filament and loads it. The bar shows how far the whole change is. With Spoolman, it asks
for the new spool at the end.

If the file is for another material than the active spool, the screen asks before it
starts the print. PLA+ or PLA-CF count as PLA. This needs Spoolman.

## Calibration

Under *Control*. Not available during a print.

| Entry | What it does |
|---|---|
| Level the bed | `BED_MESH_CALIBRATE` |
| Z offset | `PROBE_CALIBRATE`: lower the nozzle until a sheet of paper only just moves, then hold the knob |
| Fan test | Runs the fan at the nozzle at full speed |
| Tune nozzle / bed heater | `PID_CALIBRATE` at 200 and 60 degrees. Cannot be stopped on the screen |

Klipper restarts to save the result, the screen asks first.

## Settings of the screen

*Settings*, *Screen*: click a row for the next value. They are kept in
`~/.config/e3v3se_ui.json` and win over `dim_after`, `screensaver` and `ui_language` in
`printer.cfg`.

## Sounds

Add `beeper_pin: PB0` to `[e3v3se_ui]` and restart Klipper. The beeper of the printer has
only one tone, so the sounds differ in length and number:

| When | Sound |
|---|---|
| Turn or click the knob | A very short click |
| Print done | Two short beeps and a long one |
| Print paused, by you or a macro | Two beeps |
| Insert the new filament | Two short beeps |
| Warning | Two beeps |
| Error | Three long beeps |
| Countdown of the emergency stop | One beep for each number |

**"pin PB0 used multiple times in config":** many configs for this printer already have an
`[output_pin beeper]`. Delete that section, and replace `SET_PIN PIN=beeper VALUE=1`, the
pause and `SET_PIN PIN=beeper VALUE=0` in your macros with `M300 P200`.

*Settings*, *Screen*, *Sounds*: all, no clicks, or off. `SCREEN_SOUND_TEST` plays every
sound, `SCREEN_SOUND_TEST CLICK=8` ten clicks of 8 ms to compare lengths.

Macros can beep with `M300 P200`, the number is the length in milliseconds. A macro
of your own with the name `M300` is kept.

## Macros

The **Macros** tile on the main screen lists your macros, a click runs one. Below the
tile, the first names are shown. Add them to `printer.cfg` as sections
`[e3v3se_display MACRO1]`, `[e3v3se_display MACRO2]` and so on, each with `gcode` and
`label`.

## Info

*Settings*, *Info*: the temperature graph, the bed mesh, statistics, sensors and the
system. *Sensors* shows the temperatures, how hard the heaters work and every
`[temperature_sensor]` of your `printer.cfg`.

*On your phone* shows two QR codes, turn the knob to switch: the address of this printer, to
open Mainsail, and the [help](../README.md#help). Errors show the second one, too, when the
text leaves room for it.

*Restart Klipper* in *Settings* asks first and is blocked during a print.

## Colors of the model

| Color | Meaning |
|---|---|
| Accent or spool color | Printed |
| Dark glass | Still to be printed |
| Red | Skipped part |

The skirt, the brim and the purge line are not shown.

## Commands

| Command | Use |
|---|---|
| `M117 text` | Shows a message for five seconds, it then stays in small letters until `M117` without a text |
| `M118 text` | Shows a message for five seconds. Needs `[respond]` in `printer.cfg` |
| `SCREEN_TIMING` | Measures how fast the display draws, takes about 30 seconds and prints the result in the console |
| `SCREEN_SPEED_TEST`, `SCREEN_COMMAND_TEST`, `SCREEN_FONT_TEST` | For development: try display commands |
| `SCREEN_LINK_TEST` | Looks for transmission errors, see [troubleshooting](troubleshooting.md) |
