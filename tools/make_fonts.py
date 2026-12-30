"""Put fonts with letters of different width into a display file.

The stock file has eight fonts, the menu can use the first seven. Number 1 stays
the one of the test pages. The next five get the sizes of the UI. All letters of
a size are equally wide: the sizes are chosen so that this is a whole number.
Usage: make_fonts.py IN.tft OUT.tft, needs TJC_TOOLS
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# name: (number, weight, size, height, baseline, characters or all)
FONTS = {
    "small": (2, "SemiBold", 11.67, 18, 14, None),
    "text": (3, "Bold", 15, 22, 17, None),
    "large": (4, "Bold", 25, 36, 28, None),
    "huge": (5, "ExtraBold", 56.67, 48, 45, "0123456789"),
    "title": (6, "Bold", 18.33, 26, 20, None),
}
ZOOM = 8
# Signs in the place of characters that the UI does not need: ` and ^
SIGNS = {96: "\u00b0", 94: "\u203a"}
# Letters for other languages in the place of signs that are hardly ever needed.
# The same list is in src/e3v3se_ui.template.py
SIGNS.update((ord(sign), letter) for letter, sign in zip(
    "\u00e4\u00f6\u00fc\u00c4\u00d6\u00dc\u00df\u00e0\u00e8\u00e9\u00ec\u00f2\u00f9",
    "{|}~\\$@<>=&*;"))


def load(weight, size):
    from PIL import ImageFont
    return ImageFont.truetype("%s/fonts/JetBrainsMono-%s.ttf" % (HERE, weight),
                              size * ZOOM)


def render(face, char, height, baseline):
    """Width of one letter and its pixels, 0 to 8."""
    from PIL import Image, ImageDraw
    width = max(1, round(face.getlength(char) / ZOOM))
    image = Image.new("L", (width * ZOOM, height * ZOOM))
    slack = (width * ZOOM - face.getlength(char)) / 2
    ImageDraw.Draw(image).text((slack, baseline * ZOOM), char, 255, face, anchor="ls")
    small = image.resize((width, height), Image.BOX)
    return width, [(v * 8 + 127) // 255 for v in small.tobytes()]


def widths():
    """What the module needs to align text."""
    result = {}
    for name, (number, weight, size, height, baseline, chars) in FONTS.items():
        face = load(weight, size)
        row = []
        for code in range(32, 127):
            char = SIGNS.get(code, chr(code))
            row.append(1 if chars and char not in chars else
                       render(face, char, 1, 1)[0])
        result[name] = [number, height, row]
    return result


def main(source, target):
    sys.path.insert(0, os.environ["TJC_TOOLS"])
    import tjc_fonts
    with open(source, "rb") as f:
        fw = f.read()
    fonts = tjc_fonts.read(fw)
    for name, (number, weight, size, height, baseline, chars) in FONTS.items():
        font = fonts[number]
        face = load(weight, size)
        font.height = font.header[7] = height
        for glyph in font.glyphs:
            char = SIGNS.get(glyph[0], chr(glyph[0]))
            width, pixels = 1, [0] * height
            if not chars or char in chars:
                width, pixels = render(face, char, height, baseline)
            glyph[1], glyph[2] = width, b"\0\0"
            glyph[3] = tjc_fonts.pack(pixels)
    # Never used, but the stock file needs eight
    for glyph in fonts[7].glyphs:
        glyph[1], glyph[3] = 1, tjc_fonts.pack([0] * fonts[7].height)
    result, spare = tjc_fonts.write(fw, fonts)
    with open(target, "wb") as f:
        f.write(result)
    print("wrote %s, %d bytes left for fonts" % (target, spare))


if __name__ == "__main__":
    if len(sys.argv) == 1:
        print(json.dumps(widths()))
    else:
        main(*sys.argv[1:])
