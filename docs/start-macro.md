# The "Preparing" screen

Between the start of a print and its first line, the screen shows heating,
homing and leveling. You do not have to change your start macro for it.

## Where the steps come from

The module reads the G-code file up to the first printed line, and every macro
that is called there, including macros inside macros. The names do not matter.

| Found | Step | Done when |
|---|---|---|
| `M140`, `M190`, `BED_TEMP=60` | Bed | the final temperature is reached |
| `M104`, `M109`, `EXTRUDER_TEMP=200` | Nozzle | the final temperature is reached |
| `G28` | Homing | `G28` has finished and Z is homed |
| `BED_MESH_CALIBRATE` | Leveling | the command has finished and the new mesh is active |
| `BED_MESH_PROFILE` | Mesh | another mesh has been loaded |

A parameter counts as the bed temperature if its name contains `BED`, and as the
nozzle temperature if it contains `EXTRUDER`, `HOTEND`, `NOZZLE` or `TOOL`.
Without parameters, the defaults of the macro are used.

The goal is the temperature of the last `M109` or `M190` that runs, because the
printer waits for it. It only counts for the percentage. The tiles show what Klipper
heats to right now: a nozzle that is kept at 150 degrees during leveling first says 150,
and the final temperature when the macro asks for it.

## The screen shows another temperature than the slicer?

Then the slicer probably calls the macro without temperatures, and the macro uses its
defaults. The purge line and the first layer start too cold or too hot in that case.
Pass the values in the start G-code of the slicer, with the parameter names of your
macro. For OrcaSlicer:

```
START_PRINT BED_TEMP=[bed_temperature_initial_layer_single] EXTRUDER_TEMP=[nozzle_temperature_initial_layer]
```

## The percentage

Every step counts as much as it takes time. After each start the real times are
saved in `~/.cache/e3v3se_ui.json`, so the second print is more accurate than the
first and also shows the time left. Delete the file to start over.

The percentage never goes back. It stays at 99% until the first plastic is extruded.

## If a step is missing or never ends

- A step your macro leaves out, for example homing when the printer is already
  homed, disappears after a while.
- Other commands, such as nozzle cleaning, have no step of their own.
- If the slicer runs the start commands in a way that is not found, open an issue
  with the macro and the first lines of the G-code file.
