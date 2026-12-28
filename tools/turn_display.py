"""Turn a display file by 90 degrees, so that the screen has 320 x 240 pixels.

Changes the direction in the file header, the size of the pages and the setup of
the panel. PROGRAM.md of TJC_TOOLS describes the places. The start picture and
the percentages also get another shape in the resource table, their slots stay.
"""
import os
import struct
import sys

RESOURCES = 0x38cf4
PERCENT, PERCENT_SIZE = 2527, (92, 40)


def replace(fw, old, new, count):
    if bytes(fw).count(old) != count or len(old) != len(new):
        sys.exit("This display file cannot be turned")
    return bytearray(bytes(fw).replace(old, new))


def turn(fw):
    if struct.unpack_from("<4HB", fw, 0x0c) != (320, 240, 240, 320, 0):
        sys.exit("This display file cannot be turned")
    struct.pack_into("<2HB", fw, 0x10, 320, 240, 1)
    fw = replace(fw, struct.pack("<6H", 0, 0, 240, 320, 239, 319),
                 struct.pack("<6H", 0, 0, 320, 240, 319, 239), 3)
    fw = replace(fw, b"0036 0001 0000", b"0036 0001 0060", 1)
    sizes = {0: (320, 240)}
    sizes.update((PERCENT + n, PERCENT_SIZE) for n in range(101))
    at = RESOURCES
    while sizes:
        magic, number = struct.unpack_from("<II", fw, at)
        if number in sizes:
            struct.pack_into("<2H", fw, at + 12, *sizes.pop(number))
        at += 24
        if at > RESOURCES + 24 * 4000:
            sys.exit("Pictures are missing in this display file")
    return fw


def main(source, target):
    sys.path.insert(0, os.environ["TJC_TOOLS"])
    import tjc_checksums
    with open(source, "rb") as f:
        fw = turn(bytearray(f.read()))
    sealed = tjc_checksums.reseal(fw)
    with open(target, "wb") as f:
        f.write(fw if sealed is None else sealed)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
