"""Write display/tile-ui-display.html: makes the display files in the browser.

Usage: python3 tools/make_page.py STOCK.tft VERSION, after building all four
variants. The page holds only the bytes that differ from the stock file.
"""
import base64
import json
import os
import struct
import sys
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VARIANTS = ("orange", "green", "orange-sideways", "green-sideways")


def difference(old, new, gap=8):
    """Changed places as offset, length and the new bytes."""
    if len(old) != len(new):
        raise ValueError("files differ in size")
    places, n, size = [], 0, len(old)
    while n < size:
        if old[n:n + 4096] == new[n:n + 4096]:
            n += 4096
            continue
        end = min(size, n + 4096)
        while n < end:
            if old[n] == new[n]:
                n += 1
                continue
            if places and n - places[-1][1] <= gap:
                places[-1][1] = n + 1
            else:
                places.append([n, n + 1])
            n += 1
    return b"".join(struct.pack("<II", a, b - a) + new[a:b] for a, b in places)


def main():
    with open(sys.argv[1], "rb") as f:
        stock = f.read()
    data = {"size": len(stock), "stock": zlib.crc32(stock), "variants": {}}
    for name in VARIANTS:
        with open(os.path.join(ROOT, "build", name, "TJC_SET", "tjc.tft"),
                  "rb") as f:
            new = f.read()
        packed = zlib.compress(difference(stock, new), 9)
        data["variants"][name] = {"crc": zlib.crc32(new),
                                  "patch": base64.b64encode(packed).decode()}
        print("%-16s %4d KB" % (name, len(packed) // 1024))
    with open(os.path.join(ROOT, "src", "display_page.html")) as f:
        page = f.read()
    page = page.replace("@@VERSION@@", sys.argv[2]).replace(
        "@@DATA@@", json.dumps(data))
    os.makedirs(os.path.join(ROOT, "display"), exist_ok=True)
    out = os.path.join(ROOT, "display", "tile-ui-display.html")
    with open(out, "w") as f:
        f.write(page)
    print("%s, %d KB" % (out, len(page) // 1024))


if __name__ == "__main__":
    main()
