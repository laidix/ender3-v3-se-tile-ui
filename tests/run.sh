#!/bin/sh
# Usage: TJC_TOOLS=... KLIPPER=... tests/run.sh
set -e
cd "$(dirname "$0")/.."
python3 tests/test_commands.py
python3 -W ignore tests/test_config.py
python3 tests/test_layers.py
python3 tests/test_start.py
python3 tests/test_pause.py
for accent in orange green; do
    [ -f "build/$accent/TJC_SET/tjc.tft" ] || continue
    ACCENT=$accent python3 -W ignore tests/test_screens.py | tail -1
done
for accent in orange green; do
    [ -f "build/$accent-sideways/TJC_SET/tjc.tft" ] || continue
    ACCENT=$accent LAYOUT=sideways python3 -W ignore tests/test_screens.py | tail -1
done
