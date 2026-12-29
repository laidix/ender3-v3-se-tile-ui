# Tile UI 2.0: design

## The standard for every screen

![Sideways](standard/tile-ui-2-clean-sideways.png)

Upright: `standard/tile-ui-2-clean-upright.png`. What the program really draws:

![Built](standard/tile-ui-2-real-sideways.png)

- One orange thing per screen: what is selected, or the progress. The rest is white or grey
- No lines, no icons in lists, no panel at the bottom. Temperatures and clock at the top
- The selected row has an orange frame. It must not touch the text, because the display needs 50 ms to draw a long name again. Buttons and tiles are filled
- A value turns its row white while it is changed
- Text from our own fonts, each letter as wide as it needs (`tools/make_fonts.py`)
- While printing, the second page shows other facts than the first, not the progress again

- The model is solid and fills with color from below: it is the progress bar
- It has a grey card with round corners behind it, like the tiles. What is not printed yet looks like dark glass

All screens are built this way now. The main screen became the tiles that
`src/tiles.json` describes. The pictures below are ideas from before that.

## Main screen (earlier idea)

Print is the big tile and shows the last model, the other five items are beside or below it.

![Sideways](chosen-sideways.png) ![Upright](chosen-upright.png)

`main-*.png` shows the four ideas this was chosen from (B).

## Menus and pop-ups (idea)

![Menus](menus-sideways.png)
![More screens](more-sideways.png)

The same screens upright: `menus-upright.png`, `more-upright.png`.

- Rows with round corners, a thin line between them, a simple top line.
- A value turns orange in its row while it is changed. Z offset has its own screen.
- Pop-ups: orange title, thin line, text, round buttons. The safe answer is selected first.

## File list (idea)

![File list](files-sideways.png)

- Only folders have an icon, and there is no line with temperatures, so more names fit.
- The selected file shows its print time and a long name scrolls. Both start only when the knob rests.

Upright: `files-upright.png`.

## Still to do

- Test on the printer
- More animations, last

## Ideas

- The last model on the Print tile, the color of the spool as accent
- Calm warnings: wrong filament, unusual temperatures
- A clock that shows the time left during a print
- Print sheets

2.0 needs a new display file, so it has to be flashed once.

The pictures come from `menus.py`, `more.py`, `files.py` and `main_screen.py` (`INTER` is the folder with the Inter font).
The structure is inspired by Prusa's menus; icons and pictures are our own.
