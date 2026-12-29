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
for accent in orange green; do
    [ -f "build/$accent/TJC_SET/tjc.tft" ] || continue
    export ACCENT=$accent LAYOUT=upright; screens
done
for accent in orange green; do
    [ -f "build/$accent-sideways/TJC_SET/tjc.tft" ] || continue
    export ACCENT=$accent LAYOUT=sideways; screens
done
