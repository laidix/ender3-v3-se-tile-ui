#!/bin/sh
# Run on the printer's Raspberry Pi. Restarts Klipper, so never while printing.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
EXTRAS="${KLIPPER_PATH:-$HOME/klipper}/klippy/extras"
if [ ! -f "$EXTRAS/e3v3se_display.py" ]; then
    echo "The Klipper fork with display support was not found in $EXTRAS"
    exit 1
fi
STATE=$(curl -s -m 5 "http://127.0.0.1:7125/printer/objects/query?print_stats" || true)
case "$STATE" in
    *'"printing"'*|*'"paused"'*) echo "A print is running. Try again later."; exit 1 ;;
esac
for name in e3v3se_ui.py e3v3se_layers.py; do
    ln -sf "$HERE/klipper/$name" "$EXTRAS/$name"
done
sudo systemctl restart klipper
echo "Installed."
