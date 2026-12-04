#!/usr/bin/env python3
"""Generate Knick Knacks' mod menu icon: a table set by hand. A birch table on
four legs, seen from the front and above, close enough that the three things
the mod is for fill its top: a loaf of bread and a book lying flat, each with
its own little twist, and a red potion standing upright behind them, the way
bottles stand when they are set down.

Everything on the table is placed the way the mod places it: half a block
across (a sprite pixel to half a texel), lying face up with its top away from
whoever set it down, turned a few degrees, a sprite pixel thick and lifted
just clear of the wood; a bottle stands on its foot facing the viewer.

The view is an oblique projection: six icon pixels to a texel across, four
down the table's front and four into its depth, sheared a pixel a texel so
the top reads as a top and the table's side shows. Each pixel casts a ray
into the boxes and items and takes the one texel it meets first, sampled
nearest the way the game draws a turned item; nothing is smoothed. A dark rim
keeps the silhouette against the sky at 32px.

Pure stdlib PNG reader and writer (zlib + struct) so it runs without Pillow,
the same script generated art approach as the rest of the suite.
Deterministic: re-running produces identical bytes. Source pixels are read
straight out of the vanilla Minecraft jar.

Usage: python3 generate_icon.py [path/to/minecraft.jar]
"""

import glob
import math
import os
import struct
import sys
import zipfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "src/main/resources/assets/knick-knacks-justfatlard/icon.png")

_JAR = None
def minecraft_version():
    """The version this mod targets, so the icon is cut from the same jar the
    mod is built against rather than whatever happens to be cached."""
    path = os.path.join(HERE, "gradle.properties")
    if not os.path.exists(path):
        return None
    for line in open(path):
        key, sep, value = line.partition("=")
        if sep and key.strip() == "minecraft_version":
            return value.strip()
    return None


def find_jar():
    """Loom caches the remapped Minecraft jars after a build; that is where the
    vanilla art comes from. Override with an argument or $MINECRAFT_JAR."""
    global _JAR
    if _JAR:
        return _JAR
    if len(sys.argv) > 1:
        _JAR = sys.argv[1]
        return _JAR
    if os.environ.get("MINECRAFT_JAR"):
        _JAR = os.environ["MINECRAFT_JAR"]
        return _JAR
    cache = os.path.expanduser("~/.gradle/caches/fabric-loom")
    names = ("minecraft-merged.jar", "minecraft-client.jar")
    found = []
    version = minecraft_version()
    if version:
        for name in names:
            found += glob.glob(os.path.join(cache, version, name))
    if not found:
        for name in names:
            found += glob.glob(os.path.join(cache, "*", name))
    if not found:
        sys.exit("no cached Minecraft jar found: build the mod once, "
                 "or pass a jar path as the first argument")
    _JAR = max(found, key=os.path.getmtime)
    return _JAR


def vanilla(name):
    """Read assets/minecraft/textures/<name> out of the vanilla jar."""
    with zipfile.ZipFile(find_jar()) as jar:
        return decode_png(jar.read("assets/minecraft/textures/" + name))


def decode_png(data):
    """Minimal PNG reader: no interlacing, every colour type and bit depth
    vanilla actually ships. Returns rows of RGBA tuples."""
    pos = 8
    idat = b""
    width = height = depth = ctype = None
    palette = trns = None
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        tag = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if tag == b"IHDR":
            width, height, depth, ctype, _, _, interlace = struct.unpack(">IIBBBBB", body)
            assert interlace == 0, "interlaced PNG not supported"
        elif tag == b"PLTE":
            palette = body
        elif tag == b"tRNS":
            trns = body
        elif tag == b"IDAT":
            idat += body
        elif tag == b"IEND":
            break

    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    stride = (width * channels * depth + 7) // 8
    step = max(1, (channels * depth) // 8)
    raw = zlib.decompress(idat)
    out = bytearray(stride * height)
    prev = bytearray(stride)
    p = 0
    for y in range(height):
        filt = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        if filt == 1:
            for i in range(step, stride):
                line[i] = (line[i] + line[i - step]) & 0xFF
        elif filt == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif filt == 3:
            for i in range(stride):
                a = line[i - step] if i >= step else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 0xFF
        elif filt == 4:
            for i in range(stride):
                a = line[i - step] if i >= step else 0
                b = prev[i]
                c = prev[i - step] if i >= step else 0
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 0xFF
        out[y * stride:(y + 1) * stride] = line
        prev = line

    pixels = []
    if depth < 8:
        per = 8 // depth
        mask = (1 << depth) - 1
        for y in range(height):
            base = y * stride
            row = []
            for x in range(width):
                i = x * channels
                value = (out[base + i // per] >> (8 - depth * (i % per + 1))) & mask
                if ctype == 3:
                    r, g, b = palette[value * 3:value * 3 + 3]
                    a = trns[value] if trns and value < len(trns) else 255
                    row.append((r, g, b, a))
                else:
                    v = value * 255 // mask
                    row.append((v, v, v, 255))
            pixels.append(row)
        return pixels

    for y in range(height):
        base = y * stride
        row = []
        for x in range(width):
            i = base + x * channels
            if ctype == 6:
                row.append(tuple(out[i:i + 4]))
            elif ctype == 2:
                row.append((out[i], out[i + 1], out[i + 2], 255))
            elif ctype == 4:
                row.append((out[i], out[i], out[i], out[i + 1]))
            elif ctype == 0:
                row.append((out[i], out[i], out[i], 255))
            else:
                r, g, b = palette[out[i] * 3:out[i] * 3 + 3]
                a = trns[out[i]] if trns and out[i] < len(trns) else 255
                row.append((r, g, b, a))
        pixels.append(row)
    return pixels


def write_png(path, pixels):
    """pixels: rows of RGBA tuples."""
    height = len(pixels)
    width = len(pixels[0])
    raw = b"".join(b"\x00" + b"".join(bytes(px) for px in row) for row in pixels)

    def chunk(tag, body):
        c = tag + body
        return struct.pack(">I", len(body)) + c + struct.pack(">I", zlib.crc32(c))

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    print("wrote %s (%dx%d)" % (path, width, height))


def shade(px, f):
    return (min(255, int(px[0] * f)), min(255, int(px[1] * f)),
            min(255, int(px[2] * f)), px[3])


def tint(px, c):
    return (px[0] * c[0] // 255, px[1] * c[1] // 255, px[2] * c[2] // 255, px[3])


SIZE = 128
FACES = (("west", "east"), ("down", "up"), ("north", "south"))


def fl(v):
    return int(math.floor(v + 1e-7))


class View:
    """A parallel projection: screen = M . world + origin, in icon pixels,
    world in texels with y up and z toward the viewer. Rays go into the scene
    along -v, v being the direction toward the eye."""

    def __init__(self, m, origin, light):
        self.m, self.origin, self.light = m, origin, light
        (a, b, c), (d, e, f) = m
        v = (b * f - c * e, c * d - a * f, a * e - b * d)
        if v[2] < 0:
            v = tuple(-x for x in v)
        self.d = tuple(-x for x in v)
        self.det = a * e - b * d

    def ray(self, sx, sy):
        (a, b, c), (d, e, f) = self.m
        X, Y = sx + 0.5 - self.origin[0], sy + 0.5 - self.origin[1]
        return ((X * e - b * Y) / self.det, (a * Y - d * X) / self.det, 0.0), self.d


class Box:
    """An axis-aligned box lo..hi; paint(face, q) gives the texel a face
    shows at the point q on it."""

    def __init__(self, lo, hi, paint):
        self.lo, self.hi, self.paint = lo, hi, paint

    def hit(self, p, d, light):
        t0, t1, face = -1e18, 1e18, None
        for i in range(3):
            if abs(d[i]) < 1e-12:
                if not self.lo[i] <= p[i] <= self.hi[i]:
                    return None
                continue
            ta = (self.lo[i] - p[i]) / d[i]
            tb = (self.hi[i] - p[i]) / d[i]
            fa, fb = FACES[i]
            if ta > tb:
                ta, tb, fa, fb = tb, ta, fb, fa
            if ta > t0:
                t0, face = ta, fa
            t1 = min(t1, tb)
        if t0 >= t1:
            return None
        q = tuple(p[i] + d[i] * (t0 + 1e-6) for i in range(3))
        return t0, shade(self.paint(face, q), light[face])


class Lying:
    """An item set down flat on a surface, the way the mod lays it: half a
    block across (each sprite pixel half a texel), face up with its top away
    from whoever set it down, turned by a twist, and a sprite pixel's
    thickness (the game's extruded item) standing just clear of the surface.
    Sampled nearest, as the game draws it."""

    LAYERS = 4

    def __init__(self, sprite, centre, y, twist, size=8.0, thick=0.5):
        self.sprite, self.size, self.thick = sprite, size, thick
        self.cx, self.cz = centre
        self.y = y
        a = math.radians(twist)
        self.ca, self.sa = math.cos(a), math.sin(a)

    def texel(self, x, z):
        dx, dz = x - self.cx, z - self.cz
        lx = self.ca * dx + self.sa * dz
        lz = -self.sa * dx + self.ca * dz
        n = len(self.sprite)
        u = fl((lx / self.size + 0.5) * n)
        v = fl((lz / self.size + 0.5) * n)
        if 0 <= u < n and 0 <= v < n:
            c = self.sprite[v][u]
            if c[3] > 128:
                return c
        return None

    def hit(self, p, d, light):
        for i in range(self.LAYERS, -1, -1):
            yy = self.y + self.thick * i / self.LAYERS
            t = (yy - p[1]) / d[1]
            c = self.texel(p[0] + d[0] * t, p[2] + d[2] * t)
            if c:
                return t, shade(c, light["up"] if i == self.LAYERS else light["up"] * 0.62)
        return None


class Standing:
    """An item stood upright, as the mod stands bottles: half a block tall,
    its foot on the surface, facing the viewer, a sprite pixel thick."""

    LAYERS = 4

    def __init__(self, sprite, foot, size=8.0, thick=0.5):
        self.sprite, self.size, self.thick = sprite, size, thick
        self.cx, self.y, self.cz = foot

    def hit(self, p, d, light):
        n = len(self.sprite)
        for i in range(self.LAYERS + 1):
            zz = self.cz - self.thick * i / self.LAYERS
            t = (zz - p[2]) / d[2]
            x, y = p[0] + d[0] * t, p[1] + d[1] * t
            u = fl(((x - self.cx) / self.size + 0.5) * n)
            v = fl((1 - (y - self.y) / self.size) * n)
            if 0 <= u < n and 0 <= v < n and self.sprite[v][u][3] > 128:
                # lit full on, as the game lights an item display, not as a block's side
                return t, shade(self.sprite[v][u], light["up"] if i == 0 else light["up"] * 0.62)
        return None


def render(view, things, background):
    px = [[background] * SIZE for _ in range(SIZE)]
    mask = [[False] * SIZE for _ in range(SIZE)]
    for sy in range(SIZE):
        for sx in range(SIZE):
            p, d = view.ray(sx, sy)
            best = None
            for thing in things:
                h = thing.hit(p, d, view.light)
                if h and (best is None or h[0] < best[0]):
                    best = h
            if best:
                px[sy][sx] = best[1]
                mask[sy][sx] = True
    return px, mask


def rimmed(px, mask, rim):
    out = [row[:] for row in px]
    for y in range(SIZE):
        for x in range(SIZE):
            if mask[y][x]:
                continue
            if any(0 <= y + dy < SIZE and 0 <= x + dx < SIZE and mask[y + dy][x + dx]
                   for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1))):
                out[y][x] = rim
    return out


def tiled(tex):
    """A block texture laid in world space, 16 texels a block."""
    def paint(face, q):
        x, y, z = q
        if face in ("north", "south"):
            u, v = x, -y
        elif face in ("east", "west"):
            u, v = -z, -y
        else:
            u, v = x, z
        return tex[fl(v) % 16][fl(u) % 16]
    return paint


def potion(colour):
    """The potion item: its bottle with the liquid overlay tinted, as the game
    tints it for a potion's colour."""
    bottle, liquid = vanilla("item/potion.png"), vanilla("item/potion_overlay.png")
    return [[tint(l, colour) if l[3] > 128 else b for b, l in zip(brow, lrow)]
            for brow, lrow in zip(bottle, liquid)]


def table(wood, w, d, h, top=3, leg=3, x0=0, z0=0):
    """A table on four legs: a slab of planks `top` thick, legs `leg` square."""
    p = tiled(vanilla("block/%s_planks.png" % wood))
    out = [Box((x0, h - top, z0), (x0 + w, h, z0 + d), p)]
    for x in (x0, x0 + w - leg):
        for z in (z0, z0 + d - leg):
            out.append(Box((x, 0, z), (x + leg, h - top, z + leg), p))
    return out


SKY = (0x8E, 0xB4, 0xEC, 0xFF)
RIM = (0x1C, 0x16, 0x12, 0xFF)
RED = (0xF8, 0x24, 0x23)
LIGHT = {"up": 1.0, "down": 0.5, "south": 0.58, "north": 0.58, "east": 0.45, "west": 0.45}
H = 11                                  # the table's height, in texels; a block across


def build_icon():
    things = table("birch", 16, 16, H, top=2, leg=2)
    things += [
        Lying(vanilla("item/bread.png"), (4, 12), H, -12),
        Lying(vanilla("item/book.png"), (12, 12), H, 8),
        Standing(potion(RED), (8, H, 6)),
    ]
    view = View(((6, 0, -1), (0, -4, 4)), (24, 57), LIGHT)
    px, mask = render(view, things, SKY)
    return rimmed(px, mask, RIM)


if __name__ == "__main__":
    write_png(OUT, build_icon())
