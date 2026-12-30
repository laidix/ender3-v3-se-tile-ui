# How it works

```
G-code file --> e3v3se_layers.py --> one picture, and the layer of each point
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

So the tiles with their icons, the start-up picture and the fonts are stored in the
display. Only the rest is sent. That is why the project has two parts, and
why both have to match.

All commands are described in
[PROGRAM.md](https://github.com/laidix/TJC-firmware-reverse-engineering/blob/menu-program/PROGRAM.md),
read from the program inside the display file.

The file `tjc.tft` has a fixed size and fixed picture slots. We replace pictures
in slots of the other languages, and the fonts with [JetBrains Mono](https://github.com/JetBrains/JetBrainsMono) in
several sizes. The font table has a width for each letter, so the letters do not
need cells of the same width. The English pictures stay untouched.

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
the bed and keeps the finished surface: a tone for each point of the picture, and the
number of the layer that made it.

The slicer's `;TYPE:` comments decide the shading: outer walls by their
direction, top surfaces brightest, infill darker.

While printing, Klipper reports the position in the file. That gives the layer. All
points up to this layer are drawn in color, the others in dark grey, and only those
that changed are sent, as rectangles.

The model is as large as the screen allows and always in the middle.

## Speed

A normal command takes 3 to 6 ms and paints one rectangle. The model uses a command
of our own that paints up to 12 of one color at once, about four times as fast. The code never sends faster than the display link
allows, so the printer board's small buffer cannot overflow. Text and menus go
first, the model fills in afterwards.

The display itself can be slower than the link. `SCREEN_TIMING` measures that: Creality's
program answers a handshake after everything before it is drawn. On one printer:

| Command | Time |
|---|---|
| Text in a menu, 24 / 12 / 6 letters | 29 / 18 / 11 ms |
| 6 large letters, 2 huge digits | 12 / 9 ms |
| Area of 200 x 32 / 200 x 150 | 6 / 12 ms |
| 12 small areas at once | 9 ms |
| Tile picture | 5 to 8 ms |

About 2 ms of each are the answer itself. The program looks for commands with a
timer, and then works through all that wait. Creality set the timer to 50 ms, our
display file to 10. The manual calls 50 the minimum, but the display accepts less: an
answer comes after 12.5 instead of 26.7 ms on average.

What arrives in the meantime is kept, but the memory is limited, and when it is full,
parts of commands get lost and the rest is drawn as garbage. So the code estimates how
long each command takes and never lets more than one wait. This is also why lists do
not glide: one step would be a quarter of a second.

Calculated with these numbers:

| What | Time |
|---|---|
| Menu with long names | 0.2 s |
| New layer | about 0.1 s |
| Whole model | 0.3 to 0.5 s |

## Pause at a layer

Klipper has no command for it. The module stands between the file reader and the
G-code parser. Right before the first line of the chosen layer it runs `PAUSE`
and tells the reader to read that line again after the resume.
