"""Change the menu program inside a display file.

Two changes, both without moving anything:
- A bar across the top keeps its color. The stock program paints it like the
  title bar of the stock menu.
- Command 09, which has no effect on this display, becomes a fast fill:
  AA 09, color (2 bytes), then x, y, width, height (1 byte each) for up to
  12 rectangles, CC 33 C3 3C.

The stock lines are recognized by a checksum, so that no part of them has to be
stored here. TJC_TOOLS explains the encoding in PROGRAM.md.
"""
import hashlib
import os
import struct
import sys

PROGRAM = 0x710296 - 0x3ab6  # so that addresses match tjc_program.py
FILL = (0x3faa, 0x414b, "3e7063d6a6559b75")
TITLE = (0x4921, 0x4930, "006fd00a70bab6a8")
NEXT_FRAME = 0x5111

COLOR, INDEX, LAST, LENGTH = 0x34, 0x54, 0x58, 0x18
X, Y, WIDTH, HEIGHT = 0x1c, 0x20, 0x24, 0x28


def var(offset):
    return b"\x05" + struct.pack("<I", offset)


def number(value):
    return b"\x03" + struct.pack("<I", value & 0xffffffff)


def assemble(start, end):
    """The fast fill, padded with a line that is never reached."""
    def byte(target, offset):
        plus = b"+%d" % offset if offset else b""
        return var(target) + b"=u[" + var(INDEX) + plus + b"]"
    loop = 3
    lines = [
        var(COLOR) + b"=u[2]<<8+u[3]",
        var(INDEX) + b"=4",
        var(LAST) + b"=" + var(LENGTH) + b"-8",
        ("unless", NEXT_FRAME),
        byte(X, 0), byte(Y, 1), byte(WIDTH, 2), byte(HEIGHT, 3),
        b"\x09\x0d\x04" + b",".join(var(v) for v in (X, Y, WIDTH, HEIGHT, COLOR)),
        var(INDEX) + b"+=4",
        ("goto", loop)]

    def encode(line, after):
        if not isinstance(line, tuple):
            return line
        kind, target = line
        if kind == "goto":
            return b"T " + number(places[target] - after)
        return (b"\x09\x00\x04" + var(INDEX) + b"," + var(LAST) + b",4,"
                + number(target - after))
    def length(line):
        return {"goto": 7, "unless": 22}[line[0]] if isinstance(line, tuple) else (
            len(line))

    places, at = [], start
    for line in lines:
        places.append(at)
        at += 4 + length(line)
    result = b""
    for place, line in zip(places + [at], lines):
        after = place + 4 + length(line)
        data = encode(line, after)
        assert start + len(result) == place and place + 4 + len(data) == after
        result += struct.pack("<I", len(data)) + data
    left = end - start - len(result)
    assert left >= 16
    filler = var(INDEX) + b"="
    filler += b"0" * (left - 4 - len(filler))
    return result + struct.pack("<I", len(filler)) + filler


def timer(fw, milliseconds):
    """How often the program looks for commands, 50 ms in the stock file.

    The attributes of the timer are stored twice: interval and "enabled".
    """
    fw = bytearray(fw)
    for place in (0x711b82, 0x711c8e):
        if struct.unpack_from("<HH", fw, place) != (50, 1):
            raise ValueError("the timer is not where it was expected")
        struct.pack_into("<H", fw, place, milliseconds)
    return bytes(fw)


def patch(fw):
    title = struct.pack("<I", 11) + var(COLOR) + b"=" + var(COLOR)
    for (start, end, known), new in ((FILL, assemble(*FILL[:2])), (TITLE, title)):
        a, b = PROGRAM + start, PROGRAM + end
        assert len(new) == b - a
        if hashlib.sha1(fw[a:b]).hexdigest()[:16] != known:
            sys.exit("The program in this display file is not the known one")
        fw[a:b] = new
    return fw


def main(path):
    sys.path.insert(0, os.environ["TJC_TOOLS"])
    import tjc_checksums
    with open(path, "rb") as f:
        fw = bytearray(f.read())
    patch(fw)
    if os.environ.get("TIMER"):  # an experiment
        fw = bytearray(timer(fw, int(os.environ["TIMER"])))
    sealed = tjc_checksums.reseal(fw)
    with open(path, "wb") as f:
        f.write(fw if sealed is None else sealed)


if __name__ == "__main__":
    main(sys.argv[1])
