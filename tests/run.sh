#!/bin/sh
# Usage: TJC_TOOLS=... KLIPPER=... tests/run.sh
set -e
cd "$(dirname "$0")/.."
screens() {
    # A pipe would hide a failed run
    python3 -W ignore tests/test_screens.py > build/screens.log || {
        tail -5 build/screens.log; exit 1; }
    tail -1 build/screens.log
}
python3 tests/test_commands.py
python3 -W ignore tests/test_config.py
python3 tests/test_layers.py
python3 tests/test_start.py
python3 tests/test_pause.py
python3 tests/test_sound.py
python3 tools/texts.py
for accent in orange green; do
    [ -f "build/$accent/TJC_SET/tjc.tft" ] || continue
    export ACCENT=$accent LAYOUT=upright; screens
done
for accent in orange green; do
    [ -f "build/$accent-sideways/TJC_SET/tjc.tft" ] || continue
    export ACCENT=$accent LAYOUT=sideways; screens
done
# The other languages: everything has to fit
export ACCENT=orange
for layout in upright sideways; do
    folder=build/orange; [ $layout = sideways ] && folder=$folder-sideways
    [ -f "$folder/TJC_SET/tjc.tft" ] || continue
    for language in de nl it; do
        export UI_LANG=$language LAYOUT=$layout; screens
    done
done
