# Using the screen

Turn the knob to choose, click to confirm. In a menu, the first row goes back.

## Before a print

Choose a file under **Print**. The start screen shows the model, the time and
filament from the slicer, and what is left on the spool.

Click **Layers** to scroll through the layers with the knob. Click again on a layer
to plan a pause before it.

## While printing

The model fills with color from the first to the last layer. Turn the knob for the
second page: the temperatures as a graph, speed, flow, height, fan, filament and more.

**Click** for the buttons: Tune, Pause and Stop. After 15 seconds without input
they disappear again. A planned pause is announced next to the percentage.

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
| Grey | Still to be printed |
| Red | Skipped part |

The skirt, the brim and the purge line are not shown. The plate below the model is only
a bit larger than the model, it is not the bed to scale.

## Commands

| Command | Use |
|---|---|
| `M117 text` | Shows a message on the screen |
| `SCREEN_SPEED_TEST`, `SCREEN_COMMAND_TEST`, `SCREEN_FONT_TEST` | For development: try display commands |
| `SCREEN_LINK_TEST` | Looks for transmission errors, see [troubleshooting](troubleshooting.md) |
