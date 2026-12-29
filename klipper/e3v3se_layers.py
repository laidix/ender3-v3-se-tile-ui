# Renders the layers of a G-code file as small isometric frames.
# Started by e3v3se_ui.py as a separate low-priority process.
#
# This file may be distributed under the terms of the GNU GPLv3 license.
import array, json, math, os, re, struct, sys, zlib

WIDTH, HEIGHT = 240, 230
MAX_SEGMENTS = 4000000
OUTER, TOP, SOLID, INNER, FILL, SUPPORT, SKIP = range(7)
# Values of the picture: around the plate, its top and two sides, then the
# model in three tones: right, left and upper surfaces
OUTSIDE, PLATE, PLATE_LEFT, PLATE_RIGHT, MODEL = range(5)
TONES = {TOP: 2, SOLID: 2, INNER: 1, FILL: 1, SUPPORT: 0}
TILT, RISE = .5, 1.225
MAX_SCALE = 5.
PLATE_HEIGHT = 5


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


def draw_plate(corner):
    """A plain plate as wide and deep as the four corners say."""
    left, back, right, front = corner
    picture = bytearray(WIDTH * HEIGHT)

    def height(x, a, b):
        """Where the edge from a to b is in this column."""
        return a[1] + (b[1] - a[1]) * (x - a[0]) / max(.01, b[0] - a[0])
    for x in range(max(0, int(left[0])), min(WIDTH, int(right[0]) + 1)):
        at = min(right[0], max(left[0], x + .5))
        top = height(at, left, back) if at < back[0] else height(at, back, right)
        near = at < front[0]
        bottom = height(at, left, front) if near else height(at, front, right)
        for y in range(max(0, int(top)), min(HEIGHT, int(bottom) + PLATE_HEIGHT)):
            picture[y * WIDTH + x] = PLATE if y < bottom else (
                PLATE_LEFT if near else PLATE_RIGHT)
    return picture


def calm(tones, seen):
    """Give each point the most common tone around it, 5 x 5 points."""
    result = bytearray(tones)
    counts = []
    for tone in range(3):
        total, row = [], [0] * (WIDTH + 1)
        total.append(row)
        for y in range(HEIGHT):
            run, line = 0, [0]
            for x in range(y * WIDTH, y * WIDTH + WIDTH):
                run += seen[x] and tones[x] == tone
                line.append(run + row[x - y * WIDTH + 1])
            row = line
            total.append(row)
        counts.append(total)
    for y in range(HEIGHT):
        y0, y1 = max(0, y - 2), min(HEIGHT, y + 3)
        for x in range(WIDTH):
            cell = y * WIDTH + x
            if not seen[cell]:
                continue
            x0, x1 = max(0, x - 2), min(WIDTH, x + 3)
            votes = [t[y1][x1] - t[y0][x1] - t[y1][x0] + t[y0][x0] for t in counts]
            best = max(votes)
            if votes[tones[cell]] < best:
                result[cell] = votes.index(best)
    return result


def render(path, out, zoom=0., bed_x=220., bed_y=220., width=0, height=0):
    """The finished surface of the model and the layer that made each point."""
    global WIDTH, HEIGHT
    if width:
        WIDTH, HEIGHT = int(width), int(height)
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
    xs, ys = seg[0::2], seg[1::2]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    del xs, ys
    # The plate is not to scale: a bit wider than the model
    edge = max(3., .1 * max(x1 - x0, y1 - y0))
    x0, x1, y0, y1 = x0 - edge, x1 + edge, y0 - edge, y1 + edge
    wide = x1 - x0 + y1 - y0
    # From the front corner of the plate to its back corner or the highest point
    high = (x0 - y1) * TILT
    for n, (z, first, position) in enumerate(layers):
        end = layers[n + 1][1] if n + 1 < len(layers) else len(kinds)
        if end > first:
            points = seg[first * 4:end * 4]
            high = min(high, TILT * min(map(
                float.__sub__, points[0::2], points[1::2])) - z * RISE)
    tall = (x1 - y0) * TILT - high
    kx = min((WIDTH - 20) / wide, (HEIGHT - 14 - PLATE_HEIGHT) / tall, MAX_SCALE)
    if zoom:
        kx = min(kx, zoom * 404. / (2 * (bed_x + bed_y)))
    ky, kz = kx * TILT, kx * RISE
    ox = WIDTH / 2. - (x0 + x1 + y0 + y1) / 2 * kx
    low = (HEIGHT + tall * kx - PLATE_HEIGHT) / 2.
    oy = low - (x1 - y0) * ky

    def place(x, y):
        return ox + (x + y) * kx, oy + (x - y) * ky
    plate = draw_plate((place(x0, y0), place(x0, y1), place(x1, y1), place(x1, y0)))
    pen = max(1, int(.45 * 1.41 * kx + .5))
    pen_y = max(1, (pen + 1) // 2)
    solid_pen = max(pen, int(.5 * 1.42 * kx) + 1)  # leaves no gaps
    size = WIDTH * HEIGHT
    depth = [0] * size
    tones, seen, owner_map = bytearray(size), bytearray(size), bytearray(size)
    births = array.array("H", bytes(2 * size))
    last_z = 0.
    for n, (z, first, position) in enumerate(layers):
        end = layers[n + 1][1] if n + 1 < len(layers) else len(kinds)
        report(.45 + .5 * first / max(1, len(kinds)))
        thick = max(.05, z - last_z) if z > last_z else .2
        last_z = z
        drop = pen_y + int(math.ceil(min(thick, 1.) * kz)) - 1
        lift = z * kz
        base = int(z * 100) * 8
        for s in range(first, end):
            kind = kinds[s]
            ax, ay, bx, by = seg[s * 4:s * 4 + 4]
            if kind == OUTER:
                # Walls along y face left, walls along x face right
                tone = 1 if abs(bx - ax) < abs(by - ay) else 0
            else:
                tone = TONES[kind]
            wide = solid_pen if kind in (TOP, SOLID) else pen
            owner = owners[s]
            # Nearer walls win, then lighter ones, so that edges stay straight
            rank = (base + 6 - kind) * 8192 + tone
            ax, ay = ox + (ax + ay) * kx, oy + (ax - ay) * ky - lift
            bx, by = ox + (bx + by) * kx, oy + (bx - by) * ky - lift
            steps = int(max(abs(bx - ax), abs(by - ay)) * 1.5) + 1
            sx, sy = (bx - ax) / steps, (by - ay) / steps
            before = -1
            for _ in range(steps):
                ax += sx
                ay += sy
                cell = int(ay) * WIDTH + int(ax)
                if cell == before:
                    continue
                before = cell
                key = rank + int(ay + lift) * 8 if ay + lift > 0 else rank
                for row in range(cell, cell + drop * WIDTH, WIDTH):
                    for c in range(row, row + wide):
                        if 0 <= c < size and depth[c] <= key:
                            depth[c] = key
                            tones[c], seen[c] = tone, 1
                            births[c] = n
                            owner_map[c] = owner
    tones = calm(tones, seen)
    picture = bytes(MODEL + tones[c] if seen[c] else plate[c] for c in range(size))
    if sys.byteorder == "big":
        births.byteswap()
    parts = [zlib.compress(bytes(data), 6) for data in (
        picture, births.tobytes(), owner_map)]
    head = json.dumps({"width": WIDTH, "height": HEIGHT, "names": names,
                       "scale": round(kx, 3), "parts": [len(p) for p in parts],
                       "clock": [(at, round(part, 4)) for at, part in clock],
                       "layers": [l[2] for l in layers]}).encode()
    with open(out + ".part", "wb") as f:
        f.write(struct.pack(">I", len(head)) + head + b"".join(parts))
    os.rename(out + ".part", out)


if __name__ == "__main__":
    try:
        os.nice(19)
        with open("/proc/self/oom_score_adj", "w") as f:
            f.write("1000")
    except (OSError, AttributeError):
        pass
    render(sys.argv[1], sys.argv[2], *[float(v) for v in sys.argv[3:]])
