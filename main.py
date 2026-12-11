#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M.

Pure-stdlib procedural drawing: inside a dark fridge at 3 a.m. the
leftovers run a poker club -- a milk-carton bouncer in sunglasses
checks ID at the top shelf, a guilty cake pretends its missing slice
never happened, and cheese, pickle, egg and ketchup play cards around
a green table under the fridge light. Writes /output/entry.png
(1024x1024, well under the 1 MiB gate). No network, deterministic.
"""

import math
import os
import struct
import zlib

W = H = 1024
INK = (24, 28, 44)
buf = bytearray(W * H * 3)


def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i:i + 3] = bytes(c)


def fill(x0, y0, x1, y1, test, c):
    for y in range(max(0, y0), min(H, y1 + 1)):
        for x in range(max(0, x0), min(W, x1 + 1)):
            if test(x, y):
                put(x, y, c)


def rect(x0, y0, x1, y1, c):
    fill(x0, y0, x1, y1, lambda x, y: True, c)


def rrect(x0, y0, x1, y1, r, c):
    def t(x, y):
        cx = min(max(x, x0 + r), x1 - r)
        cy = min(max(y, y0 + r), y1 - r)
        return (x - cx) ** 2 + (y - cy) ** 2 <= r * r
    fill(x0, y0, x1, y1, t, c)


def ellipse(cx, cy, rx, ry, c):
    fill(cx - rx, cy - ry, cx + rx, cy + ry,
         lambda x, y: ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1, c)


def poly(pts, c):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]

    def t(x, y):
        inside = False
        j = len(pts) - 1
        for i in range(len(pts)):
            xi, yi = pts[i]
            xj, yj = pts[j]
            if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                inside = not inside
            j = i
        return inside
    fill(min(xs), min(ys), max(xs), max(ys), t, c)


def line(x0, y0, x1, y1, w, c):
    r = w // 2 + 1
    dx, dy = x1 - x0, y1 - y0
    L2 = dx * dx + dy * dy or 1

    def t(x, y):
        s = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / L2))
        return (x - x0 - s * dx) ** 2 + (y - y0 - s * dy) ** 2 <= r * r
    fill(min(x0, x1) - r, min(y0, y1) - r, max(x0, x1) + r, max(y0, y1) + r, t, c)


def arc(cx, cy, r, a0, a1, w, c):
    steps = 40
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (int(cx + r * math.cos(a)), int(cy + r * math.sin(a)))
        if prev:
            line(prev[0], prev[1], p[0], p[1], w, c)
        prev = p


FONT = {
    '3': ["01110", "10001", "00001", "00110", "00001", "10001", "01110"],
    'A': ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    'M': ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    'V': ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    'I': ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    'P': ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    'D': ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    '?': ["01110", "10001", "00001", "00010", "00100", "00000", "00100"],
    ' ': ["00000"] * 7,
}


def text(s, x, y, scale, c):
    for ch in s:
        g = FONT[ch]
        for ry, row in enumerate(g):
            for rx, bit in enumerate(row):
                if bit == '1':
                    rect(x + rx * scale, y + ry * scale,
                         x + (rx + 1) * scale - 1, y + (ry + 1) * scale - 1, c)
        x += 6 * scale


def eyes(cx, cy, dx, r, look=0):
    for s in (-1, 1):
        ellipse(cx + s * dx, cy, r, int(r * 1.25), (255, 255, 255))
        ellipse(cx + s * dx + look, cy + 2, max(3, r // 2), max(4, r // 2), INK)


def shades(cx, cy, dx, w, h):
    for s in (-1, 1):
        rrect(cx + s * dx - w // 2, cy - h // 2, cx + s * dx + w // 2, cy + h // 2, 10, INK)
        line(cx + s * dx - w // 4, cy + h // 4, cx + s * dx + w // 4, cy - h // 4, 6, (120, 200, 230))
    line(cx - dx, cy - 4, cx + dx, cy - 4, 8, INK)


def draw():
    # fridge interior: dark blue gradient, side walls, cold glow
    for y in range(H):
        t = y / H
        rect(0, y, W - 1, y, (int(14 + 26 * t), int(34 + 44 * t), int(64 + 52 * t)))
    poly([(0, 0), (110, 70), (110, 954), (0, 1024)], (24, 52, 84))
    poly([(1024, 0), (914, 70), (914, 954), (1024, 1024)], (24, 52, 84))
    poly([(110, 70), (914, 70), (1024, 0), (0, 0)], (18, 42, 72))
    ellipse(512, 86, 300, 66, (255, 236, 160))          # fridge lamp glow
    ellipse(512, 78, 150, 34, (255, 250, 205))
    rrect(452, 34, 572, 66, 14, (255, 255, 240))
    # shelves
    for sy in (352, 958):
        rect(96, sy, 928, sy + 16, (150, 205, 225))
        rect(96, sy + 16, 928, sy + 24, (70, 120, 155))

    # clock showing 3:00, top centre
    ellipse(512, 196, 88, 88, INK)
    ellipse(512, 196, 76, 76, (250, 248, 235))
    for a in range(0, 360, 30):
        r = math.radians(a)
        ellipse(int(512 + 62 * math.sin(r)), int(196 - 62 * math.cos(r)), 5, 5, INK)
    line(512, 196, 512, 142, 10, INK)                   # minute hand up
    line(512, 196, 566, 196, 13, (220, 60, 60))         # hour hand at 3
    ellipse(512, 196, 10, 10, INK)
    text("3 AM", 462, 300, 4, (255, 236, 160))

    # --- milk carton bouncer, top-left shelf ---
    poly([(150, 352), (150, 190), (196, 132), (268, 132), (314, 190), (314, 352)], INK)
    poly([(162, 344), (162, 196), (202, 144), (262, 144), (302, 196), (302, 344)], (245, 248, 252))
    poly([(162, 196), (302, 196), (262, 144), (202, 144)], (70, 150, 220))
    rect(162, 262, 302, 344, (70, 150, 220))
    shades(232, 228, 40, 58, 34)
    arc(232, 258, 20, math.radians(200), math.radians(340), 7, INK)  # stern mouth
    line(168, 316, 296, 282, 20, INK)                   # crossed arms
    line(296, 316, 168, 282, 20, INK)
    rrect(330, 150, 452, 216, 18, (255, 255, 255))      # speech bubble
    poly([(340, 200), (306, 238), (366, 214)], (255, 255, 255))
    text("ID?", 356, 166, 6, INK)
    line(120, 352, 360, 352, 10, (200, 40, 60))         # velvet rope
    ellipse(120, 352, 14, 14, (240, 200, 80))
    ellipse(360, 352, 14, 14, (240, 200, 80))

    # --- guilty cake, top-right shelf, one slice gone ---
    ellipse(790, 330, 150, 34, INK)
    ellipse(790, 324, 150, 34, (230, 235, 245))
    rrect(664, 216, 916, 326, 26, INK)
    rrect(676, 226, 904, 318, 22, (250, 190, 205))
    rrect(676, 226, 904, 268, 22, (255, 240, 246))      # icing
    poly([(790, 226), (904, 318), (790, 318)], (120, 70, 90))  # missing slice wedge
    for cx, cy in ((716, 292), (760, 306), (700, 272)):
        ellipse(cx, cy, 12, 12, (220, 50, 80))          # cherries
    eyes(724, 250, 26, 13, look=6)                      # shifty eyes
    arc(724, 286, 16, math.radians(20), math.radians(160), 6, INK)
    ellipse(852, 196, 26, 26, (220, 50, 80))            # cherry on top
    line(852, 176, 876, 146, 7, (60, 140, 70))

    # --- poker players behind the table ---
    # cheese wedge with dealer visor
    poly([(150, 700), (150, 500), (360, 700)], INK)
    poly([(164, 688), (164, 522), (340, 688)], (250, 200, 60))
    for cx, cy, r in ((210, 640, 22), (262, 662, 15), (196, 576, 13)):
        ellipse(cx, cy, r, r, (226, 168, 40))
    poly([(158, 548), (286, 548), (316, 576), (158, 576)], (40, 160, 90))  # dealer visor
    eyes(222, 592, 30, 14)
    arc(222, 618, 24, math.radians(15), math.radians(165), 7, INK)

    # worried pickle
    rrect(392, 452, 492, 712, 48, INK)
    rrect(404, 464, 480, 700, 42, (86, 176, 92))
    for cx, cy in ((428, 540), (458, 600), (432, 656)):
        ellipse(cx, cy, 9, 13, (60, 140, 70))
    eyes(442, 520, 24, 13)
    arc(442, 574, 18, math.radians(200), math.radians(340), 7, INK)  # frown
    ellipse(392, 500, 10, 16, (140, 220, 255))          # sweat drops
    ellipse(500, 478, 10, 16, (140, 220, 255))

    # fried egg, yolk face
    ellipse(612, 596, 104, 116, INK)
    ellipse(612, 596, 94, 106, (252, 250, 244))
    ellipse(612, 580, 58, 58, INK)
    ellipse(612, 580, 50, 50, (250, 176, 40))
    eyes(612, 566, 22, 11)
    ellipse(612, 602, 13, 16, INK)                      # shocked O mouth

    # ketchup bottle, too cool
    rrect(724, 492, 844, 712, 34, INK)
    rrect(736, 504, 832, 700, 28, (214, 44, 44))
    poly([(756, 504), (812, 504), (796, 446), (772, 446)], (214, 44, 44))
    rrect(764, 408, 804, 452, 8, (250, 240, 220))
    shades(784, 556, 34, 50, 30)
    arc(784, 588, 18, math.radians(20), math.radians(140), 7, (255, 255, 255))
    rrect(748, 612, 820, 656, 10, (255, 248, 230))
    text("VIP", 758, 620, 4, (214, 44, 44))

    # --- poker table ---
    ellipse(512, 792, 392, 168, (96, 58, 34))
    ellipse(512, 782, 392, 168, INK)
    ellipse(512, 776, 368, 148, (34, 128, 76))
    ellipse(512, 776, 300, 112, (42, 146, 86))
    # cards fanned on the felt
    for cx, cy, ang, pip in ((392, 790, -18, (220, 50, 60)), (512, 806, 0, INK),
                             (632, 790, 18, (220, 50, 60))):
        a = math.radians(ang)
        pts = []
        for dx, dy in ((-42, -58), (42, -58), (42, 58), (-42, 58)):
            pts.append((int(cx + dx * math.cos(a) - dy * math.sin(a)),
                        int(cy + dx * math.sin(a) + dy * math.cos(a))))
        poly(pts, (255, 255, 255))
        ellipse(cx, cy, 15, 15, pip)
    # chip stacks
    for cx, cy, c in ((268, 842, (220, 50, 60)), (300, 856, (60, 110, 230)),
                      (724, 856, (240, 200, 60)), (758, 840, (220, 50, 60))):
        for i in range(4):
            ellipse(cx, cy - i * 11, 30, 11, INK)
            ellipse(cx, cy - i * 11 - 3, 30, 11, c)
    # arms reaching to the pot
    line(316, 706, 392, 748, 18, INK)
    line(760, 706, 676, 748, 18, INK)

    # leftover tub peeking from bottom-left, lid ajar
    rrect(70, 856, 300, 972, 20, INK)
    rrect(82, 868, 288, 960, 16, (190, 225, 235))
    poly([(70, 868), (330, 806), (352, 838), (92, 900)], (120, 190, 215))
    eyes(185, 912, 34, 15, look=5)


def png_bytes():
    raw = b''.join(b'\x00' + bytes(buf[y * W * 3:(y + 1) * W * 3]) for y in range(H))

    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)
    ihdr = struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr)
            + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))


def main():
    draw()
    data = png_bytes()
    assert len(data) <= 1048576, len(data)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "entry.png"), "wb") as f:
        f.write(data)


if __name__ == "__main__":
    main()
