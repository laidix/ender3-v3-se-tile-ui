# Changelog

## 2.1 (in progress)

- Sounds: clicks of the knob, print done, pause, filament, warnings and errors. They need
  `beeper_pin: PB0` in `[e3v3se_ui]`. *Settings*, *Screen*, *Sounds* turns them off
- `M300 P200` beeps from a macro

## 2.0

Every screen is new: cleaner, faster, and with help when something goes wrong.

**Updating from 1.0:** flash the new
[display file](https://laidix.github.io/ender3-v3-se-tile-ui/display/tile-ui-display.html)
and update the module, one without the other shows wrong pictures. Your `printer.cfg` stays
as it is. [How to update](https://github.com/laidix/ender3-v3-se-tile-ui#updating-from-10)

Tested on one printer: an Ender-3 V3 SE with jpcurti's Klipper fork on a Raspberry Pi 4B,
sideways. The upright screens of this version are only tested in the simulator.

- The display looks for commands every 10 instead of 50 ms, and the module waits only as
  long as the display really needs, measured with the new command `SCREEN_TIMING`
- Every screen is new: large text, no lines, one orange thing at a time
- New font: JetBrains Mono, all letters are equally wide and clear on the large pixels
- The model is solid, in the middle of a grey card. It fills with color layer by layer, so
  there is no progress bar any more. A new layer appears about five times faster
- New start-up picture with the version: empty tiles that turn into the main
  screen one after another
- Info, System shows the version and the build, for example `2.0 1850a97`
- New main screen: tiles of different sizes, the name of the selected one in large letters
- Macros have their own tile on the main screen, with their names below it. Info is the
  last row of Settings
- Menus sorted by what you want to do: Control has everything that moves or heats the
  printer, Filament has its own tile, Settings has the Z offset, the spool and the restart
- New print screen: the model, the percentage, the time, and tiles for nozzle, bed, speed
  and fan. A click only replaces the tiles with buttons, the rest stays
- While printing, a turn of the knob shows the temperatures as a large graph and how far
  they swing around the goal. The next page has live numbers
- The time left in large digits when nobody has touched the knob for a while during a
  print. *Settings*, *Screen*, *Big time left* turns it off
- The file list shows a preview, the time and the filament of the selected file as soon as
  the knob rests. The last print comes first, and Back returns to the same file
- The main screen shows the name of the last print, from the history of Moonraker
- New last screen of a print: a check mark, the time, the filament and the layers, with
  Print again and Close
- Accents in file names are left out instead of shown as question marks
- An orange frame shows the selected row and moves without drawing any text again
- Long lists turn a page at the edge instead of moving all rows with every step
- The module waits for the display to finish drawing. Turning the knob fast in a list
  could fill its memory, and the screen showed garbage
- Small animations: the frame stretches to the next row and the round bars grow smoothly. Texts and
  the model never move, the display is too slow for that
- Change filament: heat, unload, swap and load on one screen, with one progress bar
- Calibration menu: bed leveling, Z offset with a sheet of paper, fan test, tuning of both heaters
- A question before the print if the spool in Spoolman is another material than the file is for
- ABS and ASA in Preheat, and materials of your own
- Settings for the screen: order of the files, when menus close and the screen dims, idle clock, animations
- Purge in the Filament menu
- German, Dutch and Italian: *Settings*, *Screen*, *Language*, or `ui_language` in
  `printer.cfg`. Each language is a file in `klipper/languages`
- The fonts have ä ö ü ß à è é ì ò ù, also for file names. This needs the display file of 2.0
- A start page with help for errors: https://laidix.github.io/ender3-v3-se-tile-ui/
- QR codes: *Info*, *On your phone* opens Mainsail of this printer or the help, and errors
  show the way to the help
- Questions, warnings and messages have a colored sign, and numbers that help to decide:
  what is lost when a print is stopped, the old and the new Z offset
- Heater tuning shows the temperature as a graph, the round and the time left
- Messages of `M117` and `M118` pop up at the lower edge and close by themselves. Only the
  newest one is shown when many arrive. *Settings*, *Screen*, *Messages* turns them off
- Emergency stop: hold the knob for three seconds, a card counts down and letting go
  cancels it. While the printer is getting ready, *Stop* works at once, too, instead of
  after the start macro. Klipper restarts by itself
- "Getting ready" no longer waits for a leveling that is switched off with a `;` in the
  start macro
- "Getting ready" shows the temperature that Klipper heats to right now, not the final one
  from the file. "Heating" is only shown while something really heats up
- "Getting ready" shows the leveling also when there was no old bed mesh, for example right
  after a restart of Klipper. It said "Heating"
- A file uploaded again under the same name is read again. Before, the screen kept the old
  preview, model and time, and a pause at a layer could happen at the wrong place

## 1.0.1

- "Getting ready" shows the temperature the printer waits for. It took the highest
  number in the start of the file before

You only need to update the Klipper module, the display file is the same as in 1.0.

## 1.0

The first release. Tested on one printer: an Ender-3 V3 SE with jpcurti's Klipper fork
on a Raspberry Pi 4B, upright and sideways.

**New since the first versions on GitHub**

- The display file is made in your browser from your own stock file, without Python
- Sideways layout: the model over the whole width, name, time and percentage below it
- The percentage and the time left follow the printing time, not the position in the file
- The model grows when it appears, loses its color at the start (sideways) and is
  printed once more at the end. `animations: False` turns this off
- A cube shows how far a large file has been read
- Menus: sensors, restart of Klipper, fan in Preheat, pressure advance in Tune

**Good to know**

- Normal Klipper is not enough, see step 0 of the README
- Whoever flashed a display file before 28 December 2026, 22:30 has to flash the new one
- A damaged picture, a white area or a line, was seen twice when a print ended. The
  screen now waits a moment and draws itself again. It has not come back since, but the
  cause is not proven. Please report it with a photo if you see it
- You flash at your own risk
