"""Build the Klipper module and, given a stock display file, the firmware.

Usage:
  build.py                       only klipper/e3v3se_ui.py
  build.py STOCK.tft [orange|green]   also build/<color>/TJC_SET/tjc.tft
  build.py STOCK.tft orange sideways  build/<color>-sideways for a turned screen

TJC_TOOLS must point to a checkout of
https://github.com/laidix/TJC-firmware-reverse-engineering (branch menu-program)
"""
import json
import os
import subprocess
import sys
import textwrap

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def module():
    with open(ROOT + "/src/image_map.json") as f:
        images = json.load(f)
    with open(ROOT + "/src/big_digits.json") as f:
        digits = json.load(f)
    with open(ROOT + "/src/e3v3se_ui.template.py") as f:
        source = f.read()
    entries = ", ".join('"%s":~(%d,~%d)' % (k, v[0], v[1])
                        for k, v in sorted(images.items())
                        if k.startswith(("tile_", "pick_", "stat_")) or '"%s"' % k in source)
    table = "{\n" + textwrap.fill(
        entries, 78, initial_indent="    ", subsequent_indent="    ",
        break_long_words=False, break_on_hyphens=False).replace("~", " ") + "}"
    clock = "{\n"
    for char, (width, data) in digits.items():
        clock += '    "%s": (%d,\n' % (char, width)
        clock += "\n".join('        "%s"' % p for p in textwrap.wrap(data, 64))
        clock += "),\n"
    with open(ROOT + "/src/tiles.json") as f:
        tiles = json.load(f)
    places = "{\n" + "".join('    "%s": (\n%s    ),\n' % (layout, "".join(
        '        ("%s", %d, %d),\n' % (name, x, y)
        for name, (x, y, w, h) in tiles[layout].items())) for layout in tiles) + "}"
    sizes = "{\n" + "".join('    "%s": {\n%s    },\n' % (layout, "".join(
        '        "%s": (%d, %d),\n' % (name, w, h)
        for name, (x, y, w, h) in tiles[layout].items())) for layout in tiles) + "}"
    with open(ROOT + "/src/fonts.json") as f:
        fonts = json.load(f)
    letters = "{\n" + "".join('    "%s": (%d, %d, bytes((\n%s))),\n' % (
        name, number, height, textwrap.fill(
            ", ".join(map(str, row)), 78, initial_indent="        ",
            subsequent_indent="        "))
        for name, (number, height, row) in fonts.items()) + "}"
    with open(ROOT + "/src/badges.json") as f:
        badges = "{\n" + "".join('    "%s": (%r, (\n%s    )),\n' % (
            name, color and tuple(color), "".join("".join(
                "        %s%s\n" % (json.dumps(text[n:n + 76]), "," if n + 76 >= len(text) else "")
                for n in range(0, max(1, len(text)), 76)) for text in levels))
            for name, (color, levels) in json.load(f).items()) + "}"
    source = source.replace("@@BADGES@@", badges).replace("@@FONTS@@", letters).replace("@@TILES@@", places).replace("@@SIZES@@", sizes).replace("@@MAP@@", table).replace("@@BIG@@", clock + "}")
    with open(ROOT + "/klipper/e3v3se_ui.py", "w") as f:
        f.write(source)


def firmware(stock, theme, layout):
    tools = os.environ["TJC_TOOLS"]
    stock = os.path.abspath(stock)
    folder = "%s/build/%s" % (ROOT, theme)
    if layout == "sideways":
        folder += "-sideways"
    images, target = folder + "/images", folder + "/TJC_SET"
    os.makedirs(target, exist_ok=True)
    if layout == "sideways":
        subprocess.run([sys.executable, ROOT + "/tools/turn_display.py", stock,
                        folder + "/turned.tft"], check=True)
        stock = folder + "/turned.tft"
    subprocess.run([sys.executable, ROOT + "/tools/shape_slots.py", stock,
                    folder + "/shaped.tft", layout], check=True)
    plain, stock = stock, folder + "/shaped.tft"
    env = dict(os.environ, PLAIN_TFT=plain, STOCK_TFT=stock, THEME=theme, LAYOUT=layout)
    subprocess.run([sys.executable, ROOT + "/tools/make_images.py", images],
                   env=env, check=True)
    subprocess.run([sys.executable, tools + "/build_firmware.py", "-f", stock,
                    "-a", images, "-o", target + "/tjc.tft"], cwd=tools, check=True)
    subprocess.run([sys.executable, tools + "/tjc_fonts.py", "replace",
                    target + "/tjc.tft", target + "/tjc.tft", "1",
                    "--ttf", ROOT + "/tools/fonts/JetBrainsMono-SemiBold.ttf", "--size", "12.8",
                    "--flatten", "7"], check=True)
    subprocess.run([sys.executable, ROOT + "/tools/make_fonts.py",
                    target + "/tjc.tft", target + "/tjc.tft"], check=True)
    sizes = subprocess.run([sys.executable, ROOT + "/tools/make_fonts.py"],
                           check=True, stdout=subprocess.PIPE).stdout
    with open(ROOT + "/src/fonts.json", "wb") as f:
        f.write(sizes)
    subprocess.run([sys.executable, ROOT + "/tools/patch_program.py",
                    target + "/tjc.tft"], check=True)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        with open(ROOT + "/src/image_map.json") as f:
            before = f.read()
        firmware(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "orange",
                 sys.argv[3] if len(sys.argv) > 3 else "upright")
        with open(ROOT + "/src/image_map.json") as f:
            if f.read() != before:
                print("The pictures have new places: build the other display"
                      " files again, too")
    module()
