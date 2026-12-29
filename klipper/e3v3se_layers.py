# Renders the layers of a G-code file as small isometric frames.
# Started by e3v3se_ui.py as a separate low-priority process.
#
# This file may be distributed under the terms of the GNU GPLv3 license.
import array, json, math, os, re, struct, sys, zlib

WIDTH, HEIGHT = 240, 226
BASE_X, BASE_Y = 120, 144
TOP_MARGIN = 52  # some screens show a title over these rows
BED_HALF_WIDTH = 101.
MAX_SEGMENTS = 4000000
MAX_FRAMES = 600
OUTER, TOP, SOLID, INNER, FILL, SUPPORT, SKIP = range(7)
LEVEL = {TOP: 7, SOLID: 6, INNER: 5, FILL: 3, SUPPORT: 2}
PRINTED, CURRENT = 7, 14
BED, BED_EDGE, OUTSIDE = 29, 31, 32
# Close views: width of a grid cell in pixels and cells across the bed. The grid
# itself is a stored picture of one of these widths.
LEVELS = ((64, 14), (64, 12), (64, 10), (64, 8), (32, 14), (32, 12), (32, 10))


def classify(name):
    name = name.lower()
    for words, kind in ((("skirt", "brim", "custom", "prime", "wipe"), SKIP),
                        (("support",), SUPPORT),
                        (("outer", "external", "overhang"), OUTER),
                        (("top", "skin"), TOP),
                        (("solid", "bottom", "bridge"), SOLID),
                        (("wall", "perimeter"), INNER)):
        if any(w in name for w in words):
            return kind
    return FILL


def arc_points(x, y, x1, y1, i, j, clockwise):
    cx, cy = x + i, y + j
    radius = math.hypot(i, j)
    start = math.atan2(y - cy, x - cx)
    sweep = math.atan2(y1 - cy, x1 - cx) - start
    if clockwise and sweep >= -1e-9:
        sweep -= 2 * math.pi
    elif not clockwise and sweep <= 1e-9:
        sweep += 2 * math.pi
    count = min(64, max(1, int(abs(sweep) * max(1., math.sqrt(radius)) * 2)))
    for n in range(1, count):
        a = start + sweep * n / count
        yield cx + radius * math.cos(a), cy + radius * math.sin(a)
    yield x1, y1


def number(names, raw):
    name = raw.decode("utf-8", "ignore").strip()
    if name not in names:
        if len(names) >= 255:
            return 0
        names.append(name)
    return names.index(name) + 1


def parse(path, report=lambda part: None):
    """Return segments, kinds, object numbers, object names, layers and clock.

    A layer is [z, first segment, file position]. The clock is a list of
    [file position, part of the printing time].
    """
    seg, kinds, layers = array.array("f"), array.array("B"), []
    owners, names, owner, klipper_names = array.array("B"), [], 0, False
    x = y = z = e = 0.
    absolute = absolute_e = True
    kind, typed, layer_z, pos = FILL, False, None, 0
    feed, spent, last, times, slicer = 1500., 0., None, [], []
    with open(path, "rb") as f:
        whole, mark = max(1, os.path.getsize(path)), 0
        for line in f:
            start = pos
            pos += len(line)
            if pos > mark:
                report(.45 * pos / whole)
                mark = pos + whole // 40
            head = line[:3]
            if head in (b"G1 ", b"G0 ", b"G2 ", b"G3 "):
                nx, ny, nz, ne, i, j = x, y, z, None, 0., 0.
                try:
                    for word in line.split(b";", 1)[0].split()[1:]:
                        c = word[0]
                        if c == 88:
                            nx = float(word[1:]) + (0. if absolute else x)
                        elif c == 89:
                            ny = float(word[1:]) + (0. if absolute else y)
                        elif c == 69:
                            ne = float(word[1:])
                        elif c == 90:
                            nz = float(word[1:]) + (0. if absolute else z)
                        elif c == 70:
                            feed = float(word[1:]) or feed
                        elif c == 73:
                            i = float(word[1:])
                        elif c == 74:
                            j = float(word[1:])
                except ValueError:
                    continue
                pushed = 0.
                if ne is not None:
                    pushed = ne - e if absolute_e else ne
                    if absolute_e:
                        e = ne
                if pushed > 0. and kind != SKIP and (nx != x or ny != y):
                    if layer_z is None or abs(nz - layer_z) > 0.005:
                        layers.append([nz, len(kinds), start])
                        layer_z = nz
                    if head[1] in b"23" and (i or j):
                        px, py = x, y
                        for qx, qy in arc_points(x, y, nx, ny, i, j, head[1] == 50):
                            seg.extend((px, py, qx, qy))
                            kinds.append(kind)
                            owners.append(owner)
                            px, py = qx, qy
                    else:
                        seg.extend((x, y, nx, ny))
                        kinds.append(kind)
                        owners.append(owner)
                    last = pos
                    if len(kinds) > MAX_SEGMENTS:
                        raise ValueError("file is too complex")
                if layers:
                    way = math.hypot(nx - x, ny - y) or abs(pushed)
                    spent += way / feed
                    if last == pos and (not times or pos - times[-1][0]
                                        > whole // 400):
                        times.append((pos, spent))
                x, y, z = nx, ny, nz
            elif line[:1] == b";":
                if line[:6] == b";TYPE:":
                    kind = classify(line[6:].decode("utf-8", "ignore"))
                    if not typed:
                        typed = True
                        del seg[:], kinds[:], owners[:], layers[:]
                        layer_z, spent, times = None, 0., []
                elif not klipper_names:
                    if line.startswith(b"; printing object "):
                        owner = number(names, line[18:])
                    elif line.startswith(b"; stop printing object "):
                        owner = 0
            elif head == b"EXC":
                match = re.match(br"EXCLUDE_OBJECT_(START|END)\s+NAME=(\S+)", line)
                if match:
                    if not klipper_names:
                        klipper_names = True
                        del names[:]
                        owners = array.array("B", bytes(len(owners)))
                    owner = 0
                    if match.group(1) == b"START":
                        owner = number(names, match.group(2).strip(b"'\"").upper())
            elif head == b"M73":
                match = re.search(br"\sP(\d+)", line)
                if match:
                    slicer.append((start, int(match.group(1)) / 100.))
            elif head == b"G92":
                match = re.search(br"E(-?[\d.]+)", line)
                if match:
                    e = float(match.group(1))
            elif head == b"G90":
                absolute = absolute_e = True
            elif head == b"G91":
                absolute = absolute_e = False
            elif head == b"M82":
                absolute_e = True
            elif head == b"M83":
                absolute_e = False
    if len(slicer) < 5 or slicer[-1][1] < .9:
        slicer = [(layers[0][2], 0.)] if layers else []
        slicer += [(at, part / (spent or 1.)) for at, part in times]
        if last:
            slicer.append((last, 1.))
    return seg, kinds, owners, names, layers, slicer


def merge(layers):
    """Join slivers such as Z-hopped or variable moves into real layers."""
    result = []
    for layer in layers:
        if result and abs(layer[0] - result[-1][0]) < 0.03:
            continue
        result.append(layer)
    return result


def draw_bed(kx, ky, ox, oy, bed_x, bed_y):
    """Bed, its edge and what lies outside in a close view, without the grid."""
    result = bytearray([OUTSIDE]) * (WIDTH * HEIGHT)
    half = 0.5 / kx
    for row in range(HEIGHT):
        v = (row + .5 - oy) / ky
        for column in range(WIDTH):
            u = (column + .5 - ox) / kx
            x, y = (u + v) / 2, (u - v) / 2
            if not (-half <= x <= bed_x + half and -half <= y <= bed_y + half):
                continue
            value = BED
            if min(x, y, bed_x - x, bed_y - y) < half:
                value = BED_EDGE
            result[row * WIDTH + column] = value
    return bytes(result)


def render(path, out, zoom=0., bed_x=220., bed_y=220., width=0, height=0):
    global WIDTH, HEIGHT, BASE_X, BASE_Y, TOP_MARGIN
    if width:
        # The sideways layout has no title over the model
        WIDTH, HEIGHT = int(width), int(height)
        BASE_X, BASE_Y, TOP_MARGIN = WIDTH // 2, HEIGHT - 58, 4
    said = [-1]

    def report(part):
        """Leave the progress in the file that will hold the result."""
        percent = int(100 * part)
        if percent > said[0]:
            said[0] = percent
            with open(out, "w") as f:
                f.write("%d" % percent)
    seg, kinds, owners, names, layers, clock = parse(path, report)
    layers = merge(layers)
    if not layers:
        raise ValueError("no layers found")
    xs = seg[0::4]
    ys = seg[1::4]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    us = array.array("f", (x + y for x, y in zip(xs, ys)))
    half_u = max(max(us) - cx - cy, cx + cy - min(us), .5)
    us = array.array("f", (x - y for x, y in zip(xs, ys)))
    low, high = max(us) - cx + cy, cx - cy - min(us)
    del xs, ys, us
    top = max(l[0] for l in layers)
    bed = 2 * BED_HALF_WIDTH / (bed_x + bed_y)
    tall = lambda k: ((low + high) * .5 + top * 1.225) * k
    wide, high_limit = (WIDTH * 2 // 3, min(136, HEIGHT - 26)) if not zoom else (
        WIDTH - 22, min(150, HEIGHT - 12))
    views = [(cell * cells / (2. * bed_x), cell) for cell, cells in LEVELS]
    views = [v for v in views if zoom != 1 and 2 * half_u * v[0] <= wide
             and tall(v[0]) <= high_limit]
    if zoom:
        views.sort(key=lambda v: abs(v[0] - bed * zoom))
    kx, cell = views[0] if views else (bed, 0)
    if not cell:
        kx = min(kx, (BASE_X - 3) / half_u,
                 (HEIGHT - BASE_Y - 3) / max(.5, low * .515),
                 (BASE_Y - TOP_MARGIN) / max(.5, high * .515 + top * 1.225))
    ky, kz = kx * (.5 if cell else .515), kx * 1.225
    pen = max(1, int(.45 * 1.41 * kx + .5))
    pen_y = max(1, (pen + 1) // 2)
    solid_pen = max(pen, int(.5 * 1.42 * kx) + 1)  # leaves no gaps
    size = WIDTH * HEIGHT
    depth = [0] * size
    pixels = bytearray(size)
    owner_map = bytearray(size)
    frames, touched = [], []
    group = max(.6, top * kz / MAX_FRAMES)
    pending, last_z = 0., 0.
    dx, dy = cx - bed_x / 2, cy - bed_y / 2
    px, py = BASE_X + (dx + dy) * bed, BASE_Y + (dx - dy) * bed * .515
    px = min(WIDTH - 3 - half_u * kx, max(half_u * kx + 3, px))
    py = min(HEIGHT - 3 - low * ky, max(high * ky + top * kz + TOP_MARGIN, py))
    if cell:
        px, py = WIDTH / 2, HEIGHT / 2 + ((high - low) * ky + top * kz) / 2
    ox, oy = px - (cx + cy) * kx, py - (cx - cy) * ky
    ground = grid = None
    if cell:
        # The stored pictures of the grid exist for every eighth pixel
        ox, oy = 8 * int(round(ox / 8.)), 8 * int(round(oy / 8.))
        grid = (cell, ox, oy)
        ground = draw_bed(kx, ky, ox, oy, bed_x, bed_y)
    first_layer = 0
    for n, (z, first, position) in enumerate(layers):
        end = layers[n + 1][1] if n + 1 < len(layers) else len(kinds)
        report(.45 + .5 * first / max(1, len(kinds)))
        thick = max(.05, z - last_z) if z > last_z else .2
        pending += thick * kz
        last_z = z
        drop = pen_y + int(math.ceil(min(thick, 1.) * kz)) - 1
        lift = z * kz
        base = int(z * 100) * 8
        for s in range(first, end):
            kind = kinds[s]
            x0, y0, x1, y1 = seg[s * 4:s * 4 + 4]
            if kind == OUTER:
                dx, dy = x1 - x0, y1 - y0
                level = 5 - int(2. * dy * dy / (dx * dx + dy * dy + 1e-9) + .5)
            else:
                level = LEVEL[kind]
            rank_level = level
            level += CURRENT
            wide = solid_pen if kind in (TOP, SOLID) else pen
            owner = owners[s]
            # Nearer walls win, then lighter ones, so that edges stay straight
            rank = (base + 6 - kind) * 8192 + rank_level
            ax, ay = ox + (x0 + y0) * kx, oy + (x0 - y0) * ky - lift
            bx, by = ox + (x1 + y1) * kx, oy + (x1 - y1) * ky - lift
            steps = int(max(abs(bx - ax), abs(by - ay)) * 1.5) + 1
            sx, sy = (bx - ax) / steps, (by - ay) / steps
            seen = -1
            for _ in range(steps):
                ax += sx
                ay += sy
                cell = int(ay) * WIDTH + int(ax)
                if cell == seen:
                    continue
                seen = cell
                key = rank + int(ay + lift) * 8 if ay + lift > 0 else rank
                for row in range(cell, cell + drop * WIDTH, WIDTH):
                    for c in range(row, row + wide):
                        if 0 <= c < size and depth[c] <= key:
                            depth[c] = key
                            pixels[c] = level
                            owner_map[c] = owner
                            touched.append(c)
        if pending >= group or n == len(layers) - 1:
            frames.append((first_layer, zlib.compress(bytes(pixels), 1)))
            for c in touched:
                if pixels[c] > CURRENT:
                    pixels[c] -= CURRENT - PRINTED
            touched, pending, first_layer = [], 0., n + 1
    frames.append((len(layers) + 1, zlib.compress(bytes(pixels), 1)))
    ghost = bytes(pixels).translate(bytes(
        [0] + [max(0, v - PRINTED) if v > PRINTED else v for v in range(1, 256)]))
    ghost_int = int.from_bytes(ghost, "big")
    hole = bytes([255] + [0] * 255)
    ground_int = int.from_bytes(ground, "big") if ground else 0
    index, blob = [], b""
    frames.insert(0, (-1, zlib.compress(bytes(size), 1)))
    for first, data in frames:
        raw = zlib.decompress(data)
        mask = int.from_bytes(raw.translate(hole), "big")
        full = (mask & ghost_int) | int.from_bytes(raw, "big")
        if ground:
            mask = int.from_bytes(full.to_bytes(size, "big").translate(hole), "big")
            full |= mask & ground_int
        data = zlib.compress(full.to_bytes(size, "big"), 6)
        index.append((first, len(blob), len(data)))
        blob += data
    owner_data = zlib.compress(bytes(owner_map), 6)
    head = json.dumps({"zoom": round(kx / bed, 2), "grid": grid,
                       "width": WIDTH, "height": HEIGHT, "frames": index,
                       "names": names, "owners": (len(blob), len(owner_data)),
                       "clock": [(at, round(part, 4)) for at, part in clock],
                       "layers": [l[2] for l in layers]}).encode()
    with open(out + ".part", "wb") as f:
        f.write(struct.pack(">I", len(head)) + head + blob + owner_data)
    os.rename(out + ".part", out)


if __name__ == "__main__":
    try:
        os.nice(19)
        with open("/proc/self/oom_score_adj", "w") as f:
            f.write("1000")
    except (OSError, AttributeError):
        pass
    render(sys.argv[1], sys.argv[2], *[float(v) for v in sys.argv[3:]])
