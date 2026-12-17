#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard.

Procedural one-frame picture (stdlib only): a huge orange tabby sits squarely
on a keyboard, both front paws still planted on the keys, staring at the
viewer with wide innocent eyes while the monitor behind it glows with the
gibberish it just typed. Writes a deterministic 1024x1024 PNG to
/output/entry.png (or a path given as argv[1], for local testing).
"""
import math
import os
import struct
import sys
import zlib

W = H = 1024
SS = 2  # supersample factor, box-downsampled for smooth edges
CW, CH = W * SS, H * SS
px = bytearray(CW * CH * 3)

# palette
NAVY = (18, 28, 52)
NAVY2 = (30, 52, 86)
FRAME = (24, 26, 34)
SCREEN = (178, 242, 205)
SCREEN2 = (140, 225, 185)
INK = (18, 74, 52)
RED = (232, 64, 64)
ORANGE = (244, 141, 44)
ORANGE_D = (214, 105, 28)
ORANGE_L = (255, 178, 92)
CREAM = (255, 238, 205)
PINK = (255, 140, 160)
WHITE = (255, 255, 255)
BLACK = (22, 20, 26)
DESK = (112, 72, 44)
DESK_D = (86, 53, 32)
KEY = (226, 232, 240)
KEY_D = (52, 58, 72)
KEY_SH = (150, 160, 178)
TEAL = (32, 178, 170)
YELLOW = (255, 205, 66)


def S(v):
    return int(round(v * SS))


def set_px(x, y, c):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        px[i], px[i + 1], px[i + 2] = c


def blend_px(x, y, c, a):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        px[i] = int(px[i] * (1 - a) + c[0] * a)
        px[i + 1] = int(px[i + 1] * (1 - a) + c[1] * a)
        px[i + 2] = int(px[i + 2] * (1 - a) + c[2] * a)


def rect(x0, y0, x1, y1, c):
    x0, y0, x1, y1 = S(x0), S(y0), S(x1), S(y1)
    row = bytes(c) * max(0, x1 - x0)
    for y in range(max(0, y0), min(CH, y1)):
        i = (y * CW + max(0, x0)) * 3
        px[i:i + len(row)] = row


def rrect(x0, y0, x1, y1, r, c):
    rect(x0 + r, y0, x1 - r, y1, c)
    rect(x0, y0 + r, x1, y1 - r, c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
        ellipse(cx, cy, r, r, c)


def ellipse(cx, cy, rx, ry, c):
    x0, x1 = S(cx - rx), S(cx + rx)
    y0, y1 = S(cy - ry), S(cy + ry)
    for y in range(max(0, y0), min(CH, y1)):
        dy = ((y / SS) - cy) / ry
        if abs(dy) >= 1:
            continue
        half = rx * math.sqrt(1 - dy * dy)
        xa, xb = S(cx - half), S(cx + half)
        row = bytes(c) * max(0, xb - xa)
        i = (y * CW + max(0, xa)) * 3
        px[i:i + len(row)] = row


def ring(cx, cy, rx, ry, thick, c, a0=0.0, a1=360.0):
    steps = max(24, int(abs(a1 - a0) * 2))
    for i in range(steps + 1):
        t = math.radians(a0 + (a1 - a0) * i / steps)
        ellipse(cx + rx * math.cos(t), cy + ry * math.sin(t), thick, thick, c)


def poly(points, c):
    pts = [(S(x), S(y)) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(max(0, min(ys)), min(CH, max(ys))):
        nodes = []
        for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(int(x1 + (y - y1) * (x2 - x1) / (y2 - y1)))
        nodes.sort()
        for a, b in zip(nodes[::2], nodes[1::2]):
            row = bytes(c) * max(0, b - a)
            i = (y * CW + max(0, a)) * 3
            px[i:i + len(row)] = row


def line(x0, y0, x1, y1, thick, c):
    dist = math.hypot(x1 - x0, y1 - y0)
    steps = max(2, int(dist * SS))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, thick / 2, thick / 2, c)


def glow(cx, cy, r, c, alpha):
    x0, x1, y0, y1 = S(cx - r), S(cx + r), S(cy - r), S(cy + r)
    for y in range(max(0, y0), min(CH, y1), 2):
        for x in range(max(0, x0), min(CW, x1), 2):
            d = math.hypot(x / SS - cx, y / SS - cy) / r
            if d < 1:
                a = alpha * (1 - d) ** 2
                for yy in (y, y + 1):
                    for xx in (x, x + 1):
                        blend_px(xx, yy, c, a)


# ---- tiny 5x7 bitmap font (only glyphs this picture needs) ----
FONT = {
    'A': "01110 10001 10001 11111 10001 10001 10001",
    'D': "11110 10001 10001 10001 10001 10001 11110",
    'E': "11111 10000 10000 11110 10000 10000 11111",
    'F': "11111 10000 10000 11110 10000 10000 10000",
    'G': "01110 10001 10000 10111 10001 10001 01111",
    'H': "10001 10001 10001 11111 10001 10001 10001",
    'I': "01110 00100 00100 00100 00100 00100 01110",
    'J': "00111 00010 00010 00010 00010 10010 01100",
    'K': "10001 10010 10100 11000 10100 10010 10001",
    'L': "10000 10000 10000 10000 10000 10000 11111",
    'M': "10001 11011 10101 10101 10001 10001 10001",
    'O': "01110 10001 10001 10001 10001 10001 01110",
    'Q': "01110 10001 10001 10001 10101 10010 01101",
    'R': "11110 10001 10001 11110 10100 10010 10001",
    'S': "01111 10000 10000 01110 00001 00001 11110",
    'T': "11111 00100 00100 00100 00100 00100 00100",
    'U': "10001 10001 10001 10001 10001 10001 01110",
    'W': "10001 10001 10001 10101 10101 10101 01010",
    'Y': "10001 10001 01010 00100 00100 00100 00100",
    'P': "11110 10001 10001 11110 10000 10000 10000",
    ';': "00000 00110 00110 00000 00110 00110 01000",
    '?': "01110 10001 00001 00110 00100 00000 00100",
    ',': "00000 00000 00000 00000 00110 00110 01000",
    '!': "00100 00100 00100 00100 00100 00000 00100",
    ' ': "00000 00000 00000 00000 00000 00000 00000",
    '[': "00111 00100 00100 00100 00100 00100 00111",
    ']': "11100 00100 00100 00100 00100 00100 11100",
    '.': "00000 00000 00000 00000 00000 00110 00110",
}


def text(x, y, s, scale, c):
    cx = x
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[' ']).split()
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == '1':
                    rect(cx + gx * scale, y + gy * scale,
                         cx + (gx + 1) * scale, y + (gy + 1) * scale, c)
        cx += 6 * scale
    return cx


def text_w(s, scale):
    return len(s) * 6 * scale - scale


def pawprint(cx, cy, s, c):
    ellipse(cx, cy + 10 * s, 16 * s, 13 * s, c)
    for dx, dy in ((-20, -8), (-7, -15), (7, -15), (20, -8)):
        ellipse(cx + dx * s, cy + dy * s, 6.5 * s, 8.5 * s, c)


def draw():
    # room: banded navy gradient + screen glow
    for i in range(32):
        t = i / 31
        c = tuple(int(NAVY[k] + (NAVY2[k] - NAVY[k]) * t) for k in range(3))
        rect(0, i * 32, W, (i + 1) * 32, c)
    glow(512, 250, 560, (120, 230, 190), 0.20)
    # wall dots / stars of a late-night room
    for x, y, r in ((60, 90, 5), (950, 70, 6), (70, 330, 4), (960, 350, 5),
                    (140, 560, 4), (890, 570, 4), (45, 640, 5), (975, 660, 5)):
        ellipse(x, y, r, r, (255, 230, 160))

    # ---- monitor with the gibberish it just typed ----
    rrect(78, 46, 946, 452, 26, FRAME)
    rrect(102, 70, 922, 428, 16, SCREEN)
    rect(102, 70, 922, 112, SCREEN2)
    for i, c in enumerate((RED, YELLOW, TEAL)):
        ellipse(132 + i * 34, 91, 10, 10, c)
    text(648, 80, "UNTITLED??", 3.2, INK)
    lines = [
        ("ASDFGHJKL;;;;", INK, 7),
        ("QWERTYUIOP[]QWERTY", INK, 5.2),
        ("LKJHGFD SALKJHGFD", RED, 5.2),
        ("MMMMMMMMMMMMMMMM", INK, 5.2),
    ]
    y = 128
    for s, c, sc in lines:
        text(140, y, s, sc, c)
        y += int(9.5 * sc)
    # blinking cursor block after the last line + a paw print on the glass
    rect(140, y + 2, 140 + 26, y + 42, INK)
    pawprint(848, 368, 1.15, (90, 190, 150))
    pawprint(150, 392, 0.8, (90, 190, 150))
    # monitor stand (mostly hidden behind the cat)
    rect(462, 452, 562, 500, FRAME)
    rrect(392, 492, 632, 516, 10, FRAME)

    # ---- desk ----
    rect(0, 742, W, H, DESK)
    rect(0, 742, W, 758, DESK_D)
    for x in range(0, W, 170):
        rect(x, 760, x + 4, H, DESK_D)

    # ---- keyboard in slight perspective ----
    poly([(86, 768), (938, 768), (986, 992), (38, 992)], KEY_D)
    poly([(102, 782), (922, 782), (964, 978), (60, 978)], (66, 74, 92))
    pressed = {(1, 3), (1, 4), (2, 9), (2, 10), (0, 7), (3, 1), (3, 10), (2, 0), (1, 11)}
    for row in range(4):
        ky = 796 + row * 44
        kw = 62 + row * 3
        x = 512 - (12 * (kw + 8)) / 2 + (row % 2) * 16
        for col in range(12):
            c = RED if (row, col) in pressed else KEY
            rrect(x, ky, x + kw, ky + 34, 7, KEY_SH)
            rrect(x, ky - 4, x + kw, ky + 30, 7, c)
            x += kw + 8
    # spacebar, half sat on
    rrect(322, 938, 702, 972, 9, KEY_SH)
    rrect(322, 934, 702, 968, 9, YELLOW)

    # ---- the cat: tail first, curling round the keyboard ----
    ring(858, 846, 108, 74, 30, ORANGE, -80, 190)
    ring(858, 846, 108, 74, 30, ORANGE_D, 20, 60)
    ellipse(766, 792, 34, 30, CREAM)  # tail tip

    # body: a loaf planted on the keys
    ellipse(512, 692, 282, 244, ORANGE)
    ellipse(512, 738, 182, 172, CREAM)          # belly
    for dx in (-212, 212):                       # haunches
        ellipse(512 + dx, 762, 88, 114, ORANGE)
        for i in range(3):                       # haunch stripes
            ring(512 + dx, 740 + i * 34, 62 - i * 8, 26, 7, ORANGE_D, 200, 340)
    for i, dx in enumerate((-150, -70, 70, 150)):  # back stripes peeking out
        line(512 + dx, 500, 512 + dx * 1.25, 580, 15, ORANGE_D)

    # front legs straight down onto the keyboard
    for cx in (356, 668):
        rrect(cx - 52, 700, cx + 52, 884, 46, ORANGE)
        for i in range(3):
            line(cx - 40, 742 + i * 40, cx + 40, 742 + i * 40, 10, ORANGE_D)

    # ---- head: the denial ----
    # ears
    poly([(300, 470), (272, 262), (452, 372)], ORANGE)
    poly([(724, 470), (752, 262), (572, 372)], ORANGE)
    poly([(322, 438), (306, 316), (414, 382)], PINK)
    poly([(702, 438), (718, 316), (610, 382)], PINK)
    ellipse(512, 540, 268, 228, ORANGE)          # head
    ellipse(512, 640, 168, 118, CREAM)           # muzzle / cheeks
    for dx in (-86, -30, 30, 86):                # forehead stripes
        line(512 + dx, 336, 512 + dx * 0.8, 402, 14, ORANGE_D)
    for side in (-1, 1):                         # cheek stripes
        for i in range(2):
            line(512 + side * 252, 560 + i * 44, 512 + side * 188, 576 + i * 44, 11, ORANGE_D)

    # raised innocent eyebrows
    ring(408, 452, 62, 40, 9, ORANGE_D, 190, 335)
    ring(616, 452, 62, 40, 9, ORANGE_D, 205, 350)
    # huge wide eyes, pupils rolled up-and-away: "wasn't me"
    for cx in (408, 616):
        ellipse(cx, 528, 66, 76, WHITE)
        ellipse(cx - 14, 496, 34, 42, BLACK)     # pupil up-left
        ellipse(cx - 26, 478, 12, 15, WHITE)     # sparkle
        ellipse(cx + 2, 514, 6, 8, WHITE)
    # nose + tiny 'o' mouth of pure innocence
    poly([(484, 618), (540, 618), (512, 648)], PINK)
    ring(512, 682, 20, 24, 8, (146, 64, 54))
    ellipse(512, 682, 13, 17, (120, 44, 44))
    # blush
    for cx in (330, 694):
        ellipse(cx, 632, 42, 24, (255, 168, 140))
    # whiskers, slightly trembling angles
    for side in (-1, 1):
        for i, dy in enumerate((-26, 2, 30)):
            line(512 + side * 96, 636 + dy // 2,
                 512 + side * 300, 612 + dy * 2, 6, WHITE)

    # paws ON the keys (drawn last, over keyboard): the smoking gun
    for cx in (356, 668):
        ellipse(cx + 8, 906, 92, 52, (38, 42, 56))   # paw shadow on the keys
        ellipse(cx, 892, 84, 56, CREAM)
        ellipse(cx, 878, 84, 48, ORANGE_L)
        for dx in (-42, 0, 42):                  # toe beans / separations
            line(cx + dx, 852, cx + dx, 896, 7, ORANGE_D)
            ellipse(cx + dx, 908, 15, 11, PINK)
        ellipse(cx, 926, 24, 14, PINK)           # main pad squashing a key
    # keycap flying off, motion ticks
    rrect(150, 700, 206, 748, 8, KEY)
    text(160, 708, "Q", 4.6, INK)
    for x, y, a in ((128, 724, 180), (140, 682, 215), (178, 664, 250)):
        line(x, y, x + 34 * math.cos(math.radians(a)), y + 34 * math.sin(math.radians(a)), 7, YELLOW)
    # sweat drops of a cat who has been caught
    for cx, cy in ((212, 430), (812, 430)):
        poly([(cx, cy - 42), (cx - 22, cy + 22), (cx + 22, cy + 22)], (120, 210, 255))
        ellipse(cx, cy + 20, 22, 20, (120, 210, 255))

    # ---- speech bubble: the denial itself ----
    poly([(700, 198), (640, 302), (790, 216)], FRAME)
    poly([(706, 192), (654, 286), (786, 208)], WHITE)
    rrect(606, 54, 992, 218, 46, FRAME)
    rrect(614, 62, 984, 210, 40, WHITE)
    s = "WHO, ME?"
    text(799 - text_w(s, 7) // 2, 112, s, 7, BLACK)


def downsample():
    out = bytearray(W * H * 3)
    n = SS * SS
    for y in range(H):
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * CW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += px[i]; g += px[i + 1]; b += px[i + 2]
            o = (y * W + x) * 3
            out[o], out[o + 1], out[o + 2] = r // n, g // n, b // n
    return bytes(out)


def write_png(path, rgb):
    raw = b"".join(b"\x00" + rgb[y * W * 3:(y + 1) * W * 3] for y in range(H))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    draw()
    size = write_png(out, downsample())
    assert size <= 1048576, size
    print(f"wrote {out}: {W}x{H} PNG, {size} bytes")


if __name__ == "__main__":
    main()
