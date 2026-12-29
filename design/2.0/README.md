# Tile UI 2.0: design

## The standard for every screen

![Sideways](standard/tile-ui-2-clean-sideways.png)

Upright: `standard/tile-ui-2-clean-upright.png`.

- One orange thing per screen: what is selected, or the progress. The rest is white or grey
- No lines, no icons in lists, no panel at the bottom. Temperatures and clock at the top
- A value turns its row white while it is changed
- Text from our own fonts, each letter as wide as it needs (`tools/make_fonts.py`)
- While printing, the second page shows other facts than the first, not the progress again

The main screen became the tiles that `src/tiles.json` describes. The pictures below are
ideas from before that; the menus and pop-ups are still to be built.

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

- Top and bottom panel in the new style, the same on every screen
- Rows with round corners, file list, pop-ups
- Animations, last

## Still open

- Selected row in the menus: orange like the main screen, or white as drawn here.
- Before a print: small model with numbers beside it, or the big model as in 1.0.
- New functions these pictures show: purge, print again, print sheets, wrong filament warning, switches.

2.0 needs a new display file, so it has to be flashed once.

The pictures come from `menus.py`, `more.py`, `files.py` and `main_screen.py` (`INTER` is the folder with the Inter font).
The structure is inspired by Prusa's menus; icons and pictures are our own.
