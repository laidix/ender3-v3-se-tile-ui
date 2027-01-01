#!/usr/bin/env python3
"""Pictures of the README and the start page, from the screens of the simulator.

Run tests/run.sh first, it saves the screens in build/. Needs Google Chrome or Chromium.

Usage: make_pictures.py
"""
import glob
import os
import shutil
import subprocess
import tempfile

import drawing
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UP, SIDE, GREEN = "screens-orange", "screens-orange-sideways", "screens-green"
ICONS = ("print", "pause", "stop", "bed", "macro", "info", "settings", "nozzle", "home",
         "speed", "preheat")
STYLE = """
@font-face { font-family: JB; src: url(%(root)s/tools/fonts/JetBrainsMono-Bold.ttf); font-weight: 700; }
@font-face { font-family: JB; src: url(%(root)s/tools/fonts/JetBrainsMono-SemiBold.ttf); font-weight: 600; }
@font-face { font-family: JB; src: url(%(root)s/tools/fonts/JetBrainsMono-ExtraBold.ttf); font-weight: 800; }
* { box-sizing: border-box; margin: 0; }
html, body { background: transparent; }
body { font: 600 15px/1.45 JB; color: #f8fcf8; }
#all { background: #000; border-radius: 20px; overflow: hidden; }
.tile { background: #282828; border-radius: 10px; }
.grey { color: #a6a6a6; }
"""
BANNER = """
<div id="all" style="width:1200px;height:470px;display:flex;align-items:center;padding:0 40px 0 48px;gap:24px">
<div style="flex:1;white-space:nowrap">
<div style="display:flex;gap:8px;margin-bottom:26px">%(tiles)s</div>
<div style="font-size:72px;font-weight:800;line-height:1;letter-spacing:-2px">Tile UI<span style="color:#f86c10">.</span></div>
<div style="font-size:21px;margin-top:20px">A clean screen for the<br>Ender-3 V3 SE with Klipper</div>
<div class="grey" style="margin-top:16px">Your model is the progress bar.</div>
</div>
%(device)s</div>"""
# The housing of the display, measured from its CAD model
DEVICE = """
<svg %s width="740.8" viewBox="0 0 926 541" style="display:block;flex:none;background:none;border-radius:0">
<defs>
<filter id="soft" x="-5%%" y="-5%%" width="110%%" height="110%%"><feGaussianBlur stdDeviation="5"/></filter>
<clipPath id="body"><rect x="1" y="1" width="924" height="539" rx="38"/></clipPath>
<clipPath id="window"><rect x="109" y="70" width="523" height="400" rx="19"/></clipPath>
<linearGradient id="face" x2="0" y2="1"><stop stop-color="#1f1f1f"/><stop offset="1" stop-color="#181818"/></linearGradient>
<linearGradient id="rise" x2="1" y2="1"><stop stop-color="#4c4c4c"/><stop offset=".5" stop-color="#262626"/><stop offset="1" stop-color="#0c0c0c"/></linearGradient>
<linearGradient id="cap" x2="1" y2="1"><stop stop-color="#303030"/><stop offset="1" stop-color="#1c1c1c"/></linearGradient>
</defs>
<g clip-path="url(#body)"><g filter="url(#soft)">
<rect x="-20" y="-20" width="966" height="581" fill="#2a2a2a"/>
<path d="M-20-20H946L900 40H40z" fill="#484848"/><path d="M-20-20V561L40 500V40z" fill="#3c3c3c"/>
<path d="M946-20V561L886 500V40z" fill="#121212"/><path d="M-20 561H946L886 500H40z" fill="#0e0e0e"/>
</g></g>
<rect x="17" y="17" width="892" height="507" rx="23" fill="url(#face)"/>
<g clip-path="url(#window)"><g filter="url(#soft)">
<rect x="100" y="60" width="540" height="420" fill="#1c1c1c"/>
<path d="M89 50H652L600 110H140z" fill="#080808"/><path d="M89 50V490L140 440V110z" fill="#0c0c0c"/>
<path d="M652 50V490L600 440V110z" fill="#353535"/><path d="M89 490H652L600 440H140z" fill="#3e3e3e"/>
</g></g>
<rect x="121" y="82" width="500" height="376" rx="7" fill="#000"/>
<image href="%s" x="121" y="82.5" width="500" height="375" style="image-rendering:pixelated"/>
<g transform="translate(786 270)">
<circle r="96" fill="url(#rise)"/><circle r="80" fill="#0b0b0b"/><circle r="75" fill="#232323"/>
<circle r="68" fill="#0b0b0b"/><circle r="65" fill="url(#rise)"/><circle r="57" fill="url(#cap)"/>
</g>
<rect x="1" y="1" width="924" height="539" rx="38" fill="none" stroke="#303030" stroke-width="1.5"/>
</svg>"""


def screen(folder, name):
    for path in glob.glob("%s/build/%s/*.png" % (ROOT, folder)):
        if os.path.basename(path)[:-4].split(" ", 1)[1] == name:
            return path
    raise SystemExit("No screen %r in %s, run tests/run.sh" % (name, folder))


def sheet(folder, columns, screens):
    width = 264 if folder != SIDE else 360
    cells = "".join(
        '<div style="width:%dpx"><img src="%s" style="width:100%%;display:block;'
        'border-radius:8px;outline:1px solid #333"><div style="padding:10px 2px 0">%s</div>'
        "</div>" % (width, screen(folder, name), text) for name, text in screens)
    return ('<div id="all" style="width:%dpx;padding:28px;display:flex;flex-wrap:wrap;'
            'gap:28px 24px">%s</div>' % (columns * (width + 24) + 32, cells))


def main():
    from playwright.sync_api import sync_playwright
    chrome = next(filter(None, map(shutil.which, (
        "google-chrome", "chromium", "chromium-browser"))), None)
    os.makedirs(ROOT + "/docs/icons", exist_ok=True)
    for name in ICONS:
        drawing.icon(name, 96, 96).save("%s/docs/icons/%s.png" % (ROOT, name), optimize=True)
    tiles = "".join('<div class="tile" style="width:54px;height:54px;overflow:hidden">'
                    '<img src="%s/docs/icons/%s.png" style="width:54px"></div>' % (ROOT, name)
                    for name in ("print", "preheat", "nozzle", "macro", "settings"))
    pages = {
        "banner": BANNER % {"tiles": tiles, "device": DEVICE % ("", screen(SIDE, "60%"))},
        "device": DEVICE % ('id="all"', screen(SIDE, "60%")),
        "printing": sheet(UP, 4, [
            ("Home", "Main screen"), ("Getting ready", "Getting ready"),
            ("60%", "The model fills with color"),
            ("Temperatures while printing", "Temperature graph"),
            ("Printing with a pause", "Pause at any layer"), ("Time left 62", "Time left"),
            ("Message while printing", "Messages of macros"), ("Done", "Done")]),
        "menus": sheet(UP, 4, [
            ("Files thumb3", "Files with previews"), ("Tune", "Tune while printing"),
            ("Heater tuning running", "Heater tuning"), ("Bed mesh", "Bed mesh"),
            ("Stop, what is lost".replace(",", ""), "Stop, and what you lose"),
            ("Hold for the emergency stop", "Hold for an emergency stop"),
            ("Error with code", "Errors with a way to help"),
            ("QR code of the printer", "Mainsail on your phone")]),
        "filament": sheet(UP, 4, [
            ("Change heating", "Change filament"), ("Change swap", "One step at a time"),
            ("Choose spool", "Spools of Spoolman"), ("Wrong filament", "Wrong material")]),
        "sideways": sheet(SIDE, 3, [
            ("Home", "Main screen"), ("60%", "Printing"),
            ("Temperatures while printing", "Temperature graph"),
            ("Getting ready", "Getting ready"), ("Hold for the emergency stop", "Emergency stop"),
            ("QR code of the printer", "Mainsail on your phone")]),
        "green": sheet(GREEN, 4, [
            ("Home", "Main screen"), ("60%", "Printing"),
            ("Temperatures while printing", "Temperature graph"), ("Control", "Control")]),
    }
    with sync_playwright() as p, tempfile.TemporaryDirectory() as folder:
        browser = p.chromium.launch(executable_path=chrome)
        page = browser.new_page(viewport={"width": 1400, "height": 1200},
                                device_scale_factor=1.6)
        for name, body in pages.items():
            with open(folder + "/page.html", "w") as f:
                f.write("<!DOCTYPE html><meta charset=utf-8><style>%s</style>%s" % (
                    STYLE % {"root": "file://" + ROOT}, body))
            page.goto("file://" + folder + "/page.html")
            page.evaluate("document.fonts.ready")
            path = "%s/docs/%s.png" % (ROOT, name)
            page.locator("#all").screenshot(path=path, omit_background=True)
            picture = Image.open(path)
            if name not in ("banner", "device"):    # their shading needs all colors
                picture = picture.quantize(256, method=Image.Quantize.FASTOCTREE)
            picture.save(path, optimize=True)
            print(path, os.path.getsize(path) // 1024, "KB")
        browser.close()


if __name__ == "__main__":
    main()
