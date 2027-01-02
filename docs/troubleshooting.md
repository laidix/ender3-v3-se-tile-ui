# Troubleshooting

## Wrong pictures or labels

The display file and the module do not match. Flash the display file built from
the same version, then run `install.sh` again.

## The new version does not show up

Klipper loads Python code only when its service starts. Use `install.sh` or
`sudo systemctl restart klipper`, not the restart button of the web interface.

## The display does not take the file

- Power off, card into the slot on the side of the screen, power on.
- The card must be FAT32 with 4096 byte clusters. A card of 32 GB or less
  is the safest choice.
- Put the file into a folder: `TJC_SET/tjc.tft`.
- To go back, flash the stock file in the same way.

## Lines or patches in the wrong color

Single commands were damaged on the way to the display. They disappear with the
next full redraw and do not affect the print.

Run `SCREEN_LINK_TEST` in the console while nothing is printing. The screen turns
orange above and black below and is repainted 4000 times. Every mark is an error.
Click to repeat it slowly.

| Marks | Likely cause |
|---|---|
| Only in the fast test | The commands come too quickly, please open an issue |
| In both | Interference or a loose display cable |
| None | The link is fine while the printer is idle |

## "Reading file..." takes long

Large files need time on a small Raspberry Pi. The work runs with low priority so
that it does not disturb the print. The cube shows how far it is. You can start the
print at any time: until the model is ready, the print screen shows the thumbnail of
the slicer. Files that are too complex keep the thumbnail.

## No Spoolman, no statistics

Both come from Moonraker. Check `moonraker_url` in the settings.

## Reporting a problem

Please add a photo of the screen and the lines with `e3v3se_ui` from
`klippy.log`. Remove private data such as addresses and keys first. If it is about
the model, the G-code file helps most.
