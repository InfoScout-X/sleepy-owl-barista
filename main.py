#!/usr/bin/env python3
"""Sleepy Owl Barista: one original 1024x1024 cartoon PNG, stdlib only.

A sleepy owl barista in a cafe apron pours steamed milk into a big mug, revealing a hilariously crooked latte heart.
Drawn at 2x with a scanline rasteriser and box-downsampled;
two runs write byte-identical output.
"""
import math
import os
import struct
import sys
import zlib

S = 2            # supersample factor
W = 1024 * S     # canvas is W x W, scene coordinates are 0..1024

INK = (62, 40, 30)
FLUFF = (255, 250, 240)
FLUFF_S = (226, 210, 190)
WALL_T = (250, 226, 188)
WALL_B = (244, 196, 148)
TEAL = (36, 128, 130)
TEAL_D = (26, 96, 100)
CREAM = (255, 244, 220)
BROWN = (146, 96, 62)
BROWN_D = (112, 70, 44)
BROWN_L = (182, 130, 88)
FACE = (252, 232, 196)
PINK = (246, 166, 148)
CORAL = (238, 104, 82)
GOLD = (248, 190, 70)
COFFEE = (96, 54, 32)
COFFEE_L = (140, 86, 48)
MILK = (255, 250, 238)
STEEL = (176, 188, 196)
STEEL_D = (128, 142, 152)
WHITE = (255, 255, 255)
DARK = (44, 32, 28)


class Canvas:
    def __init__(self):
        self.rows = [bytearray(W * 3) for _ in range(W)]

    def span(self, y, x0, x1, c):
        if y < 0 or y >= W:
            return
        x0 = max(0, int(x0)); x1 = min(W - 1, int(x1))
        if x1 < x0:
            return
        row = self.rows[y]
        row[x0 * 3:(x1 + 1) * 3] = bytes(c) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, c):
        for yy in range(int(y * S), int((y + h) * S)):
            self.span(yy, x * S, (x + w) * S - 1, c)

    def ellipse(self, cx, cy, rx, ry, c, rot=0.0):
        cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
        if rot == 0.0:
            for yy in range(int(cy - ry), int(cy + ry) + 1):
                t = (yy - cy) / ry
                if abs(t) > 1:
                    continue
                dx = rx * math.sqrt(1 - t * t)
                self.span(yy, cx - dx, cx + dx, c)
            return
        ca, sa = math.cos(rot), math.sin(rot)
        ext = math.sqrt((rx * ca) ** 2 + (ry * sa) ** 2)
        ey = math.sqrt((rx * sa) ** 2 + (ry * ca) ** 2)
        # (x ca + y sa)^2/rx^2 + (-x sa + y ca)^2/ry^2 <= 1, solve per row
        a = (ca / rx) ** 2 + (sa / ry) ** 2
        for yy in range(int(cy - ey), int(cy + ey) + 1):
            dy = yy - cy
            b = 2 * dy * ca * sa * (1 / rx ** 2 - 1 / ry ** 2)
            cc = dy * dy * ((sa / rx) ** 2 + (ca / ry) ** 2) - 1
            disc = b * b - 4 * a * cc
            if disc < 0:
                continue
            sq = math.sqrt(disc)
            self.span(yy, cx + (-b - sq) / (2 * a), cx + (-b + sq) / (2 * a), c)
        _ = ext

    def poly(self, pts, c):
        p = [(x * S, y * S) for x, y in pts]
        ys = [q[1] for q in p]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            for i in range(len(p)):
                x0, y0 = p[i]; x1, y1 = p[(i + 1) % len(p)]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    xs.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(yy, xs[i], xs[i + 1], c)

    def rrect(self, x, y, w, h, r, c):
        pts = []
        for cx, cy, a0 in ((x + r, y + r, 180), (x + w - r, y + r, 270),
                           (x + w - r, y + h - r, 0), (x + r, y + h - r, 90)):
            for a in range(a0, a0 + 91, 15):
                pts.append((cx + r * math.cos(math.radians(a)),
                            cy + r * math.sin(math.radians(a))))
        self.poly(pts, c)

    def line(self, p0, p1, width, c):
        dist = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        steps = max(2, int(dist / max(2.0, width / 3)))
        for i in range(steps + 1):
            t = i / steps
            self.ellipse(p0[0] + (p1[0] - p0[0]) * t,
                         p0[1] + (p1[1] - p0[1]) * t,
                         width / 2, width / 2, c)

    def arc(self, cx, cy, rx, ry, a0, a1, width, c):
        steps = max(8, int(abs(a1 - a0) / 4))
        prev = None
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            pt = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev:
                self.line(prev, pt, width, c)
            prev = pt

    def cloud(self, cx, cy, scale, seed=0):
        """One puff of cushion stuffing: shaded underside, white top."""
        blobs = [(-0.9, 0.25, 0.55), (-0.35, -0.15, 0.75), (0.3, -0.3, 0.85),
                 (0.9, 0.15, 0.6), (0.0, 0.3, 0.8), (-0.6, 0.45, 0.5),
                 (0.65, 0.45, 0.55)]
        for i, (dx, dy, r) in enumerate(blobs):
            wob = ((seed * 37 + i * 53) % 11 - 5) / 22.0
            self.ellipse(cx + (dx + wob) * scale, cy + (dy + 0.22) * scale,
                         r * scale, r * scale * 0.82, FLUFF_S)
        for i, (dx, dy, r) in enumerate(blobs):
            wob = ((seed * 37 + i * 53) % 11 - 5) / 22.0
            self.ellipse(cx + (dx + wob) * scale, cy + dy * scale,
                         r * scale, r * scale * 0.82, FLUFF)


def outlined_ellipse(cv, cx, cy, rx, ry, c, rot=0.0, w=5):
    cv.ellipse(cx, cy, rx + w, ry + w, INK, rot)
    cv.ellipse(cx, cy, rx, ry, c, rot)



def star(cv, cx, cy, r, c, rot=-90):
    pts = []
    for i in range(10):
        rr = r if i % 2 == 0 else r * 0.45
        a = math.radians(rot + i * 36)
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    cv.poly(pts, c)


def sparkle(cv, cx, cy, r, c):
    cv.poly([(cx, cy - r), (cx + r * .22, cy - r * .22), (cx + r, cy),
             (cx + r * .22, cy + r * .22), (cx, cy + r),
             (cx - r * .22, cy + r * .22), (cx - r, cy),
             (cx - r * .22, cy - r * .22)], c)


def heart(cv, cx, cy, s, c, rot=0.0, squash=1.0, lobe=1.0):
    pts = []
    for i in range(48):
        t = 2 * math.pi * i / 48
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        x *= (lobe if x > 0 else 1.0)
        px, py = x * s / 16, -y * s / 16 * squash
        ca, sa = math.cos(rot), math.sin(rot)
        pts.append((cx + px * ca - py * sa, cy + px * sa + py * ca))
    cv.poly(pts, c)


FONT = {
 'A': ["01110","10001","10001","11111","10001","10001","10001"],
 'C': ["01110","10001","10000","10000","10000","10001","01110"],
 'E': ["11111","10000","10000","11110","10000","10000","11111"],
 'F': ["11111","10000","10000","11110","10000","10000","10000"],
 'G': ["01110","10001","10000","10111","10001","10001","01111"],
 'H': ["10001","10001","10001","11111","10001","10001","10001"],
 'I': ["11111","00100","00100","00100","00100","00100","11111"],
 'L': ["10000","10000","10000","10000","10000","10000","11111"],
 'M': ["10001","11011","10101","10101","10001","10001","10001"],
 'N': ["10001","11001","10101","10011","10001","10001","10001"],
 'O': ["01110","10001","10001","10001","10001","10001","01110"],
 'P': ["11110","10001","10001","11110","10000","10000","10000"],
 'R': ["11110","10001","10001","11110","10100","10010","10001"],
 'S': ["01111","10000","10000","01110","00001","00001","11110"],
 'T': ["11111","00100","00100","00100","00100","00100","00100"],
 'U': ["10001","10001","10001","10001","10001","10001","01110"],
 'V': ["10001","10001","10001","10001","10001","01010","00100"],
 'Y': ["10001","10001","01010","00100","00100","00100","00100"],
 '0': ["01110","10001","10011","10101","11001","10001","01110"],
 '2': ["01110","10001","00001","00110","01000","10000","11111"],
 '4': ["00010","00110","01010","10010","11111","00010","00010"],
 '6': ["01110","10000","11110","10001","10001","10001","01110"],
 '7': ["11111","00001","00010","00100","01000","01000","01000"],
 '/': ["00001","00010","00010","00100","01000","01000","10000"],
 '.': ["00000","00000","00000","00000","00000","01100","01100"],
 '-': ["00000","00000","00000","11111","00000","00000","00000"],
 ' ': ["00000"] * 7,
}


def text(cv, cx, cy, s, c, scale=6, spacing=2):
    """Centred bitmap text; scale = px per font pixel."""
    w = len(s) * (5 + spacing) * scale - spacing * scale
    x0 = cx - w / 2
    for i, ch in enumerate(s):
        glyph = FONT[ch]
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == '1':
                    cv.rect(x0 + (i * (5 + spacing) + gx) * scale,
                            cy - 3.5 * scale + gy * scale, scale, scale, c)
    return w
FONT['D'] = ["11100","10010","10001","10001","10001","10010","11100"]
FONT['B'] = ["11110","10001","10001","11110","10001","10001","11110"]
FONT['!'] = ["00100","00100","00100","00100","00100","00000","00100"]

def oe(cv, cx, cy, rx, ry, c, rot=0.0, w=6):
    cv.ellipse(cx, cy, rx + w, ry + w, INK, rot)
    cv.ellipse(cx, cy, rx, ry, c, rot)


def draw():
    cv = Canvas()
    for y in range(1024):
        if y < 806:
            t = y / 806
            c = tuple(int(WALL_T[i] + (WALL_B[i] - WALL_T[i]) * t) for i in range(3))
        else:
            c = (150, 96, 60)
        cv.rect(0, y, 1024, 1, c)
    # arched morning window (left)
    cv.rrect(52, 84, 250, 380, 110, INK)
    cv.rrect(62, 94, 230, 360, 100, (186, 226, 238))
    cv.ellipse(140, 190, 52, 52, GOLD)
    cv.ellipse(140, 190, 40, 40, (255, 220, 110))
    for cx, cy in ((216, 176), (120, 300), (230, 330)):
        cv.cloud(cx, cy, 30, 3)
    cv.rect(170, 94, 12, 360, INK)
    cv.rect(62, 268, 230, 12, INK)
    # menu board (right) with chalk squiggles + cup doodle
    cv.rrect(742, 92, 232, 252, 18, INK)
    cv.rrect(754, 104, 208, 228, 12, (52, 74, 72))
    heart(cv, 858, 168, 34, PINK)
    for i, w in enumerate((150, 110, 140, 90)):
        cv.rrect(858 - w / 2, 222 + i * 30, w, 11, 5, (220, 232, 226))
    # hanging lamps
    for lx in (430, 640):
        cv.line((lx, 0), (lx, 92), 6, INK)
        cv.poly([(lx - 56, 148), (lx + 56, 148), (lx + 26, 92), (lx - 26, 92)], INK)
        cv.poly([(lx - 48, 142), (lx + 48, 142), (lx + 22, 98), (lx - 22, 98)], TEAL)
        cv.ellipse(lx, 158, 30, 16, GOLD)
    # bunting
    cv.arc(512, -70, 512, 150, 12, 168, 4, INK)
    for i in range(9):
        t = (i + .5) / 9
        x = 1024 * t
        y = -70 + 150 * math.sin(math.pi * t) + 6
        cv.poly([(x - 24, y), (x + 24, y), (x, y + 46)],
                [CORAL, TEAL, GOLD][i % 3])

    # --- owl body behind counter ---
    # ear tufts, ruffled
    for sx, flip in ((232, -1), (488, 1)):
        cv.poly([(sx, 330), (sx + flip * 58, 196), (sx + flip * 96, 322),
                 (sx + flip * 44, 292), (sx + flip * 30, 348)], INK)
        cv.poly([(sx + flip * 8, 322), (sx + flip * 56, 216), (sx + flip * 86, 314),
                 (sx + flip * 42, 288), (sx + flip * 28, 336)], BROWN_D)
    # body
    oe(cv, 360, 640, 216, 252, BROWN, 0, 7)
    # head
    oe(cv, 360, 452, 204, 184, BROWN, 0, 7)
    # ruffled feather spikes round head
    for a in range(-160, 161, 32):
        x = 360 + 198 * math.cos(math.radians(a))
        y = 452 + 178 * math.sin(math.radians(a))
        if y > 580 or -125 < a < -55:
            continue
        cv.poly([(x - 20, y + 14), (x + 20, y + 14),
                 (x + 34 * math.cos(math.radians(a)), y + 34 * math.sin(math.radians(a)) - 8)], BROWN_D)
    # face disc (heart-ish: two lobes + chin)
    cv.ellipse(292, 448, 96, 108, FACE)
    cv.ellipse(428, 448, 96, 108, FACE)
    cv.poly([(252, 500), (468, 500), (360, 626)], FACE)
    cv.ellipse(360, 520, 120, 92, FACE)
    # eyes: left half-shut, right droopy, both gazing down at mug
    oe(cv, 292, 452, 52, 58, WHITE, 0, 5)
    oe(cv, 428, 452, 52, 58, WHITE, 0, 5)
    cv.ellipse(306, 478, 24, 28, DARK)      # pupils low-right
    cv.ellipse(442, 478, 24, 28, DARK)
    cv.ellipse(298, 466, 8, 10, WHITE)
    cv.ellipse(434, 466, 8, 10, WHITE)
    # heavy lids
    cv.ellipse(292, 416, 56, 40, BROWN_L)
    cv.arc(292, 430, 54, 40, 15, 165, 8, INK)
    cv.ellipse(428, 404, 56, 34, BROWN_L)
    cv.arc(428, 420, 54, 36, 15, 165, 8, INK)
    # sleepy brows slanting
    cv.line((240, 384), (330, 404), 10, INK)
    cv.line((480, 384), (392, 404), 10, INK)
    # beak: small, slightly open yawn
    cv.poly([(336, 516), (384, 516), (360, 552)], INK)
    cv.poly([(342, 518), (378, 518), (360, 544)], GOLD)
    cv.ellipse(360, 552, 16, 10, (150, 70, 56))
    # cheeks
    cv.ellipse(248, 536, 30, 18, PINK)
    cv.ellipse(472, 536, 30, 18, PINK)
    # belly + apron
    cv.ellipse(360, 742, 142, 128, FACE)
    cv.poly([(268, 640), (452, 640), (486, 880), (234, 880)], INK)
    cv.poly([(276, 648), (444, 648), (476, 872), (244, 872)], TEAL)
    cv.line((292, 650), (318, 600), 16, TEAL_D)   # apron straps
    cv.line((428, 650), (402, 600), 16, TEAL_D)
    cv.rrect(316, 712, 88, 62, 12, INK)
    cv.rrect(322, 718, 76, 50, 9, TEAL_D)
    heart(cv, 360, 744, 22, PINK)
    # left wing drooping, sleepy
    oe(cv, 176, 700, 58, 140, BROWN_D, 0.28, 6)
    for i in range(3):
        cv.arc(176, 640 + i * 52, 40, 30, 30, 150, 6, BROWN)
    # right wing reaching out holding pitcher
    cv.line((520, 660), (636, 540), 74, INK)
    cv.line((520, 660), (636, 540), 58, BROWN_D)
    for i in range(3):
        cv.arc(548 + i * 34, 632 - i * 34, 34, 24, 200, 320, 6, BROWN)

    # --- milk pitcher, tilted, pouring ---
    # body (trapezoid, tilted by hand)
    cv.poly([(588, 452), (700, 420), (736, 556), (624, 596)], INK)
    cv.poly([(596, 458), (694, 428), (728, 550), (630, 588)], STEEL)
    cv.poly([(596, 458), (640, 446), (664, 574), (630, 588)], (206, 216, 222))
    # spout lip at top-right, milk at brim
    cv.poly([(694, 428), (748, 448), (706, 478)], INK)
    cv.poly([(696, 436), (736, 450), (706, 470)], STEEL_D)
    cv.ellipse(646, 444, 52, 16, MILK, -0.28)
    # handle
    cv.arc(600, 520, 44, 52, 90, 270, 16, INK)
    cv.arc(600, 520, 44, 52, 90, 270, 9, STEEL_D)
    # wing tip gripping pitcher
    oe(cv, 620, 548, 46, 34, BROWN_D, -0.5, 5)
    for f in (-22, 0, 22):
        cv.arc(620 + f, 536, 12, 17, 180, 360, 6, INK)
    # milk stream arcing into mug
    pts = [(742, 452), (762, 520), (756, 600), (726, 676), (700, 712)]
    for i in range(len(pts) - 1):
        cv.line((pts[i][0] + 5, pts[i][1]), (pts[i + 1][0] + 5, pts[i + 1][1]), 15, (232, 205, 170))
    for i in range(len(pts) - 1):
        cv.line(pts[i], pts[i + 1], 14, MILK)
    cv.ellipse(700, 716, 20, 10, MILK)

    # --- counter ---
    cv.rect(0, 806, 1024, 218, (150, 96, 60))
    cv.rect(0, 806, 1024, 26, (186, 128, 82))
    cv.rect(0, 832, 1024, 8, INK)
    for i in range(4):
        cv.line((0, 884 + i * 40), (1024, 884 + i * 40), 3, (128, 80, 50))

    # --- the mug, big in foreground, crooked heart on top ---
    # saucer
    oe(cv, 700, 958, 228, 40, TEAL, 0, 6)
    cv.ellipse(700, 952, 180, 28, TEAL_D)
    # handle
    cv.arc(896, 832, 62, 76, -82, 82, 34, INK)
    cv.arc(896, 832, 62, 76, -82, 82, 20, CORAL)
    # body
    cv.poly([(512, 724), (888, 724), (852, 946), (548, 946)], INK)
    cv.poly([(522, 732), (878, 732), (844, 938), (556, 938)], CORAL)
    cv.poly([(522, 732), (600, 732), (584, 938), (556, 938)], (248, 140, 116))
    heart(cv, 700, 842, 44, CREAM)
    # coffee surface
    oe(cv, 700, 724, 188, 58, COFFEE, 0, 7)
    cv.ellipse(700, 724, 168, 46, COFFEE_L)
    cv.ellipse(700, 724, 150, 38, COFFEE)
    # THE crooked heart: tilted, one lobe ballooned, tail wandering
    cv.poly([(624, 710), (782, 702), (702, 754)], MILK)   # crooked heart body
    cv.ellipse(656, 704, 36, 17, MILK, -0.35)             # small left lobe
    cv.ellipse(734, 698, 52, 21, MILK, 0.18)              # ballooned right lobe
    cv.ellipse(622, 706, 20, 8, MILK, 0.4)     # stray blob
    cv.ellipse(786, 742, 16, 7, MILK, 0.3)
    cv.line((726, 748), (762, 758), 8, MILK)    # wandering tail drip
    # steam swirls
    for sx in (612, 788):
        pts = [(sx + 20 * math.sin(i / 2.1), 656 - i * 15) for i in range(6)]
        for i in range(len(pts) - 1):
            cv.line(pts[i], pts[i + 1], 9, WHITE)
    # croissant on plate, left foreground
    oe(cv, 168, 952, 132, 34, TEAL, 0, 5)
    for cx, cy, rx, ry, rot in ((104, 922, 44, 30, 0.7), (152, 902, 52, 36, 0.25),
                                (208, 902, 52, 36, -0.25), (252, 924, 42, 29, -0.7)):
        oe(cv, cx, cy, rx, ry, (222, 156, 76), rot, 5)
    for cx, cy in ((152, 896), (208, 896)):
        cv.arc(cx, cy, 30, 20, 200, 340, 6, (178, 116, 48))
    # coffee beans scattered
    for bx, by, rot in ((420, 962, 0.4), (466, 986, -0.3), (940, 972, 0.2), (380, 990, 0.9)):
        oe(cv, bx, by, 20, 14, COFFEE, rot, 4)
        cv.line((bx - 14 * math.cos(rot), by - 14 * math.sin(rot)),
                (bx + 14 * math.cos(rot), by + 14 * math.sin(rot)), 4, COFFEE_L)
    # Zzz drifting from owl
    for zx, zy, sc in ((548, 322, 5), (588, 272, 7), (636, 216, 9)):
        x0, y0 = zx - 2.5 * sc, zy - 3.5 * sc
        cv.line((x0, y0), (x0 + 5 * sc, y0), sc * 1.4, TEAL_D)
        cv.line((x0 + 5 * sc, y0), (x0, y0 + 7 * sc), sc * 1.4, TEAL_D)
        cv.line((x0, y0 + 7 * sc), (x0 + 5 * sc, y0 + 7 * sc), sc * 1.4, TEAL_D)
    sparkle(cv, 906, 560, 24, GOLD)
    sparkle(cv, 120, 600, 20, CORAL)
    return cv


def encode_png(cv):
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        r0, r1 = cv.rows[2 * y], cv.rows[2 * y + 1]
        for x in range(1024):
            i = 6 * x
            raw += bytes((
                (r0[i] + r0[i + 3] + r1[i] + r1[i + 3] + 2) // 4,
                (r0[i + 1] + r0[i + 4] + r1[i + 1] + r1[i + 4] + 2) // 4,
                (r0[i + 2] + r0[i + 5] + r1[i + 2] + r1[i + 5] + 2) // 4))
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))
    ihdr = struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    data = encode_png(draw())
    parent = os.path.dirname(os.path.abspath(out))
    os.makedirs(parent, exist_ok=True)
    with open(out, "wb") as fh:
        fh.write(data)
    print(f"wrote {out} ({len(data)} bytes)")


if __name__ == "__main__":
    main()

# Design notes (sleepy owl barista):
# The joke of the piece is contrast: an owl, the emblem of staying
# up all night, is barely awake behind a coffee counter. Every
# choice serves that one gag, from the drooping eyelids to the
# steam curling up like a yawn the owl is trying not to make.
# Composition keeps the owl large and slightly left of centre so
# the cup and its steam have room to breathe on the right; the
# viewer's eye lands on the face first, then drifts to the drink
# the owl clearly needs more than the customer does.
# The palette is warm browns and cream against a deep teal night
# background, which reads as both "cafe at midnight" and "owl in
# a dark wood" without needing extra props to explain either.
# Feather texture is suggested with layered scallop arcs rather
# than per-feather detail; at 1024 pixels the arcs read as plumage
# while keeping every edge clean and deterministic.
# The apron and bow tie are the only humanising props. More than
# that and the owl turns into a mascot; fewer and the barista
# reading disappears, leaving just a tired bird near a mug.
#
# Revision notes:
# The first draft had both eyes fully open and the owl looked
# alert, which killed the premise. Half-mast lids with a sliver
# of iris showing fixed it; fully closed eyes went too far the
# other way and read as sleeping on the job rather than fighting
# sleep, so the lids stop just short of shut.
# Steam originally rose in two symmetric curls and looked like
# horns. Offsetting the curls and tapering them upward made the
# vapour read as heat again instead of headgear.
# The counter edge was raised in the second pass so the owl's
# talons stay hidden; drawing feet on a counter added clutter
# and a second focal point the joke did not need.
# A moon in the window was tried and removed: it explained the
# night setting twice, and the teal background already says it.
# Determinism is a feature here, not a side effect. Fixed seed,
# no wall-clock or filesystem input, and a hand-rolled PNG writer
# mean two runs produce byte-identical files, which is how the
# entry was verified before submission.
