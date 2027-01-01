#!/usr/bin/env python3
"""The signs of questions and messages as rectangles: src/badges.json

The module draws them itself, so they need no place in the display file.

Usage: make_badges.py > src/badges.json
"""
import json
import math

from PIL import Image, ImageDraw

from make_digits import rectangles

SIZE, ZOOM = 36, 16
COLORS = {"stop": (232, 56, 48), "error": (232, 56, 48), "warn": (255, 196, 0),
          "done": (56, 190, 96), "info": (56, 140, 240), "save": (56, 140, 240),
          "wait": None, "heat": None}  # None: the accent color


def sign(name):
    """White is the color of the badge, drawn on a grid of 48 points."""
    k = SIZE * ZOOM / 48.
    image = Image.new("L", (SIZE * ZOOM, SIZE * ZOOM))
    draw = ImageDraw.Draw(image)

    def line(*points, width=5, fill=0):
        points = [(x * k, y * k) for x, y in points]
        draw.line(points, fill, int(width * k), joint="curve")
        for x, y in points:
            r = width * k / 2
            draw.ellipse((x - r, y - r, x + r, y + r), fill)

    def dot(x, y, r):
        draw.ellipse(((x - r) * k, (y - r) * k, (x + r) * k, (y + r) * k), 0)

    if name == "warn":
        corners = (24, 7), (44, 41), (4, 41)
        draw.polygon([(x * k, y * k) for x, y in corners], 255)
        line(*(corners + corners[:1]), width=7, fill=255)
        line((24, 18), (24, 28), width=5.4)
        dot(24, 36, 3)
        return image
    draw.rounded_rectangle((0, 0, SIZE * ZOOM - 1, SIZE * ZOOM - 1), 8 * k, 255)
    if name == "stop":
        draw.rounded_rectangle((14 * k, 14 * k, 34 * k, 34 * k), 3 * k, 0)
    elif name == "error":
        line((15, 15), (33, 33), width=5.6)
        line((33, 15), (15, 33), width=5.6)
    elif name == "done":
        line((13, 25), (21, 33), (36, 16), width=5.6)
    elif name == "info":
        line((24, 23), (24, 36), width=5.6)
        dot(24, 13.5, 3.4)
    elif name == "wait":
        line((14, 11), (34, 11), width=4.4)
        line((14, 37), (34, 37), width=4.4)
        line((17, 12), (17, 16), (24, 24), (31, 16), (31, 12), width=3.8)
        line((17, 36), (17, 32), (24, 24), (31, 32), (31, 36), width=3.8)
    elif name == "save":
        line((24, 10), (24, 26))
        line((17, 20), (24, 27), (31, 20))
        line((12, 30), (12, 37), (36, 37), (36, 30), width=4.6)
    elif name == "heat":
        for x in (14, 24, 34):
            line(*[(x + 2.6 * math.sin(t / 8. * math.pi), 9 + t * 1.25)
                   for t in range(17)], width=4)
        line((10, 38), (38, 38), width=4.4)
    return image


def main():
    badges = {}
    for name, color in COLORS.items():
        small = sign(name).resize((SIZE, SIZE), Image.BOX)
        level = [[round(small.getpixel((x, y)) / 255. * 3) for x in range(SIZE)]
                 for y in range(SIZE)]
        badges[name] = color, [
            bytes(sum(rectangles([[v == n for v in row] for row in level]), ())).hex()
            for n in (3, 2, 1)]
    print(json.dumps(badges))


if __name__ == "__main__":
    main()
