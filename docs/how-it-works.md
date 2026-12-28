# How it works

```
G-code file --> e3v3se_layers.py --> one small picture per layer
                                              |
Klipper ------> e3v3se_ui.py <----------------+
                    |  drawing commands, 115200 baud
                    v
             printer board --> display (its own pictures and fonts)
```

## The display

The screen has its own processor. Creality's display file lets it understand
simple commands: show the stored picture 12 here, fill this rectangle, write this
text. The Raspberry Pi cannot send whole pictures, that would take far too long.

So everything that never changes (icons, labels, large digits, the bed) is stored
in the display. Only the rest is sent. That is why the project has two parts, and
why both have to match.

All commands are described in
[PROGRAM.md](https://github.com/laidix/TJC-firmware-reverse-engineering/blob/menu-program/PROGRAM.md),
read from the program inside the display file.

The file `tjc.tft` has a fixed size and fixed picture slots. We replace pictures
in slots of the other languages, and one of the fonts with
[Inter](https://rsms.me/inter/). A second font is simplified to make room. The
English pictures stay untouched.

Two things in Creality's program are changed by `tools/patch_program.py`: the title
bar rule below is off, and a command without a use now fills up to 12 rectangles at
once.

One oddity: a filled rectangle that starts at the top left corner, is wider than 230
and lower than 40 pixels gets the color of Creality's title bar, whatever color was
asked for. The module
sends such rectangles in two halves.

## The model

`e3v3se_layers.py` runs once per file, as a separate process with the lowest
priority. It reads all extrusion moves, looks at them from the front corner of
the bed and draws them into a 240 x 226 picture. Hidden lines are left out by
comparing layer heights. For files with many layers, thin ones are combined.

The slicer's `;TYPE:` comments decide the shading: outer walls by their
direction, top surfaces brightest, infill darker.

While printing, Klipper reports the position in the file. That gives the layer,
and only the pixels that differ from the last picture are sent, as rectangles.

Small models are shown larger. There are seven zoom steps, because the grid of
the bed is a stored picture and the display cannot scale it. It exists in
several positions, eight pixels apart, and four pictures cover the screen.

## Speed

A normal command takes 3 to 6 ms and paints one rectangle. The model uses a command
of our own that paints up to 12 of one color at once, about four times as fast. The code never sends faster than the display link
allows, so the printer board's small buffer cannot overflow. Text and menus go
first, the model fills in afterwards.

Calculated for the link, not measured on the display:

| What | Time |
|---|---|
| Menu | 0.3 s |
| New layer | about 0.3 s |
| Whole model, close view | about 0.5 s |

## Pause at a layer

Klipper has no command for it. The module stands between the file reader and the
G-code parser. Right before the first line of the chosen layer it runs `PAUSE`
and tells the reader to read that line again after the resume.
