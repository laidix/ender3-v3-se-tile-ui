# Using the screen

Turn the knob to choose, click to confirm. In a menu, the first row goes back.

## Before a print

Choose a file under **Print**. The start screen shows the model, the time and
filament from the slicer, and what is left on the spool.

Turn to the information on the right and click it to scroll through the layers.
Click again on a layer to plan a pause before it. Planned pauses are white marks
on the progress bar.

## While printing

| Page | Shows |
|---|---|
| 1 | Model, time left, layer, end time |
| 2 | Temperature graph |
| 3 | Speed, flow, height, fan, filament used and more |

![The pages](pages.png)

Turn the knob to change the page. The small dots next to the percentage show
where you are.

**Click** for the buttons: Tune, Pause and Stop. The line above them changes
every two seconds: end time, time left, printing time, layer, filament left.
After 15 seconds without input the model comes back.

![Printing, paused and finished](printing.png)

**Tune** holds speed, flow, fan, temperatures and the Z offset. *Pause at a
layer* and *Skip a part* are there too, and *Filament* while the
print is paused.

- Skipping needs at least two parts, Klipper's `[exclude_object]` and a slicer
  that labels the objects.
- Planned pauses need a `PAUSE` macro. They are forgotten when the
  print ends or Klipper restarts.

*Pressure adv.* in Tune applies until the next restart of Klipper, put the value into
`printer.cfg` to keep it.

## Info

*Sensors* shows the temperatures, how hard the heaters work and every
`[temperature_sensor]` of your `printer.cfg`. *Restart Klipper* asks first and is
blocked during a print.

## Colors of the model

| Color | Meaning |
|---|---|
| Accent or spool color | Printed |
| Lighter | The current layer |
| Grey | Still to be printed |
| Red | Skipped part |

The skirt, the brim and the purge line are not shown.

## Commands

| Command | Use |
|---|---|
| `M117 text` | Shows a message on the screen |
| `SCREEN_SPEED_TEST`, `SCREEN_COMMAND_TEST`, `SCREEN_FONT_TEST` | For development: try display commands |
| `SCREEN_LINK_TEST` | Looks for transmission errors, see [troubleshooting](troubleshooting.md) |
