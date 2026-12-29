"""Give free picture slots of the stock file the sizes of the tiles.

The size of a picture is written in the resource table. A slot can hold any
size as long as the compressed picture fits, so unused ones become tiles.
Usage: shape_slots.py IN.tft OUT.tft upright|sideways
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TABLE = 0x38cf4
NAME_SIZE = (190, 32)
# Unused pictures of the stock menu, all large ones
SLOTS = (208, 64), (192, 64)


def sizes(layout):
    with open(HERE + "/../src/tiles.json") as f:
        tiles = json.load(f)[layout]
    result = {}
    for name, (x, y, w, h) in tiles.items():
        result["tile_" + name] = result["pick_" + name] = (w, h)
    for name in tiles:
        result["name_" + name] = NAME_SIZE
    return result


def slots(fw):
    """Name of each picture -> (library, picture, resource number)."""
    sys.path.insert(0, os.environ["TJC_TOOLS"])
    from build_firmware import resource_index
    index = resource_index(fw)
    with open(HERE + "/../src/image_map.json") as f:
        used = {tuple(v) for k, v in json.load(f).items()
                if not k.startswith(("tile_", "pick_", "name_"))}
    free = []
    for lib, base in ((6, 582), (9, 782), (12, 982), (15, 1182), (17, 1382)):
        for pic in range(1, 177):
            entry = index.get(base + pic)
            if entry and entry[1:3] in SLOTS and (lib, pic) not in used:
                free.append((-entry[3], lib, pic, base + pic))
    free.sort()
    names = sorted(sizes("sideways"), key=lambda n: (
        not n.endswith("_print"), n.startswith("name_"), n))
    return {name: free[n][1:] for n, name in enumerate(names)}


def main(source, target, layout):
    with open(source, "rb") as f:
        fw = bytearray(f.read())
    wanted = {slot[2]: sizes(layout)[name] for name, slot in slots(bytes(fw)).items()}
    at = TABLE
    while wanted:
        number, = struct.unpack_from("<I", fw, at + 4)
        if number in wanted:
            struct.pack_into("<2H", fw, at + 12, *wanted.pop(number))
        at += 24
        if at > TABLE + 24 * 4000:
            sys.exit("Pictures are missing in this display file")
    import tjc_checksums
    sealed = tjc_checksums.reseal(fw)
    with open(target, "wb") as f:
        f.write(fw if sealed is None else sealed)


if __name__ == "__main__":
    main(*sys.argv[1:])
