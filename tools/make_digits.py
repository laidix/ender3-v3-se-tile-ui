#!/usr/bin/env python3
"""The large digits of the clock as rectangles: src/big_digits.json

Usage: make_digits.py > src/big_digits.json, needs INTER
"""
import json
import os

from PIL import Image, ImageDraw, ImageFont

INTER = os.environ.get("INTER", "/usr/share/fonts/opentype/inter")
SIZE, HEIGHT, ZOOM = 72, 64, 8


def rectangles(rows):
    """Runs of set points, equal ones below each other as one rectangle."""
    active, result = {}, []
    for y, row in enumerate(rows + [[]]):
        runs, x = set(), 0
        while x < len(row):
            start = x
            while x < len(row) and row[x]:
                x += 1
            if x > start:
                runs.add((start, x - 1))
            x += 1
        for run in [r for r in active if r not in runs]:
            result.append((run[0], active.pop(run), run[1], y - 1))
        for run in runs:
            active.setdefault(run, y)
    return sorted(result, key=lambda r: (r[1], r[0]))


def main():
    face = ImageFont.truetype(INTER + "/Inter-Bold.otf", SIZE * ZOOM)
    wide = max(face.getlength(c) for c in "0123456789")
    digits = {}
    for char in "0123456789:":
        width = int((wide if char != ":" else face.getlength(char)) / ZOOM + .5)
        image = Image.new("L", (width * ZOOM, HEIGHT * ZOOM))
        ImageDraw.Draw(image).text(
            (width * ZOOM // 2, (HEIGHT - 6) * ZOOM), char, 255, face, "ms")
        small = image.resize((width, HEIGHT), Image.BOX)
        rows = [[small.getpixel((x, y)) > 127 for x in range(width)]
                for y in range(HEIGHT)]
        digits[char] = (width, bytes(sum(rectangles(rows), ())).hex())
    print(json.dumps(digits))


if __name__ == "__main__":
    main()
