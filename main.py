#!/usr/bin/env python3
"""The Cat Clearly Did Not Knock Over That Mug.

A deterministic, stdlib-only procedural illustration: a very innocent
orange tabby sits beside a tipped coffee mug, one paw still raised,
coffee paw-prints leading straight back to the cat. No caption needed.
Renders at 2x and box-downsamples for clean anti-aliased edges.
"""
import math
import os
import struct
import zlib

S = 2            # supersampling factor
W = H = 1024 * S


def C(hexstr):
    h = hexstr.lstrip('#')
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


# palette
INK      = C('4a2c20')   # warm outline brown
WALL_T   = C('f9ecd4')
WALL_B   = C('f0d9b4')
TABLE_T  = C('c98d55')
TABLE_B  = C('9c6536')
TABLE_LN = C('8a5527')
CAT      = C('f39c3c')   # orange tabby
CAT_DK   = C('d97b24')
CAT_LT   = C('ffb45e')
CREAM    = C('fff1dc')
PINK     = C('f49bab')
NOSE     = C('e56b7f')
MUG      = C('d93b3b')   # red mug pops against orange + brown
MUG_DK   = C('a82626')
MUG_LT   = C('f06a5a')
COFFEE   = C('4a2410')
COFFEE_L = C('7a4520')
WHITE    = C('ffffff')
EYE      = C('33241c')


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.buf = bytearray(w * h * 3)

    def span(self, y, x0, x1, col, alpha=255):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(math.ceil(x0)))
        x1 = min(self.w - 1, int(math.floor(x1)))
        if x1 < x0:
            return
        base = (y * self.w + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 255:
            self.buf[base:base + n * 3] = bytes(col) * n
        else:
            a = alpha / 255.0
            ia = 1.0 - a
            r, g, b = col
            buf = self.buf
            for i in range(base, base + n * 3, 3):
                buf[i]     = int(r * a + buf[i] * ia)
                buf[i + 1] = int(g * a + buf[i + 1] * ia)
                buf[i + 2] = int(b * a + buf[i + 2] * ia)

    def vgrad(self, y0, y1, top, bot):
        for y in range(int(y0), int(y1)):
            t = (y - y0) / max(1, (y1 - y0))
            col = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
            self.span(y, 0, self.w - 1, col)

    def ellipse(self, cx, cy, rx, ry, col, alpha=255):
        cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
        y0, y1 = int(cy - ry), int(cy + ry)
        for y in range(y0, y1 + 1):
            dy = (y - cy) / ry
            if abs(dy) > 1:
                continue
            dx = rx * math.sqrt(1 - dy * dy)
            self.span(y, cx - dx, cx + dx, col, alpha)

    def polygon(self, pts, col, alpha=255):
        pts = [(x * S, y * S) for x, y in pts]
        ys = [p[1] for p in pts]
        y0, y1 = int(min(ys)), int(max(ys))
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x1, yy1 = pts[i]
                x2, yy2 = pts[(i + 1) % n]
                if yy1 == yy2:
                    continue
                if (yy1 <= y < yy2) or (yy2 <= y < yy1):
                    xs.append(x1 + (y - yy1) * (x2 - x1) / (yy2 - yy1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(y, xs[i], xs[i + 1], col, alpha)

    def disc(self, cx, cy, r, col, alpha=255):
        self.ellipse(cx, cy, r, r, col, alpha)

    def stroke(self, pts, width, col, alpha=255):
        """Thick polyline with round caps/joins (stamped discs)."""
        r = width / 2.0
        step = max(1.5, r * 0.45)
        for i in range(len(pts) - 1):
            x1, y1 = pts[i]
            x2, y2 = pts[i + 1]
            d = math.hypot(x2 - x1, y2 - y1)
            steps = max(1, int(d / step))
            for k in range(steps + 1):
                t = k / steps
                self.disc(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, col, alpha)

    def outline(self, pts, width, col=INK, alpha=255):
        self.stroke(pts + [pts[0]], width, col, alpha)


def bez(p0, p1, p2, p3, n=28):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append((
            u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
            u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1],
        ))
    return out


def arc(cx, cy, rx, ry, a0, a1, n=36):
    return [(cx + rx * math.cos(a0 + (a1 - a0) * i / n),
             cy + ry * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def blob(cx, cy, rx, ry, wobble, phase=0.0, n=72):
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        f = 1 + wobble * math.sin(3 * a + phase) + wobble * 0.6 * math.sin(5 * a + phase * 2)
        pts.append((cx + rx * f * math.cos(a), cy + ry * f * math.sin(a)))
    return pts


def sparkle(cv, cx, cy, r, col=WHITE, alpha=235):
    pts = []
    for i in range(8):
        a = math.pi / 2 + i * math.pi / 4
        rad = r if i % 2 == 0 else r * 0.28
        pts.append((cx + rad * math.cos(a), cy - rad * math.sin(a)))
    cv.polygon(pts, col, alpha)


def droplet(cv, cx, cy, r, col=COFFEE):
    pts = bez((cx, cy - r * 1.9), (cx + r * 0.9, cy - r * 0.4),
              (cx + r, cy + r * 0.5), (cx, cy + r))
    pts += bez((cx, cy + r), (cx - r, cy + r * 0.5),
               (cx - r * 0.9, cy - r * 0.4), (cx, cy - r * 1.9))
    cv.polygon(pts, col)
    cv.ellipse(cx - r * 0.35, cy + r * 0.25, r * 0.22, r * 0.4, WHITE, 150)


def paw_print(cv, cx, cy, scale, angle, col=COFFEE, alpha=225):
    ca, sa = math.cos(angle), math.sin(angle)

    def place(dx, dy, rx, ry):
        # axis-aligned ellipse is fine at this size; rotate the offsets
        cv.ellipse(cx + dx * ca - dy * sa, cy + dx * sa + dy * ca,
                   rx, ry, col, alpha)
    place(0, 6 * scale, 15 * scale, 11 * scale)                    # pad
    for dx, dy in ((-16, -8), (-6, -15), (6, -15), (16, -8)):     # toes
        place(dx * scale, dy * scale, 6.5 * scale, 8.5 * scale)


def draw(cv):
    # ---------- room ----------
    cv.vgrad(0, 700 * S, WALL_T, WALL_B)
    cv.vgrad(700 * S, H, TABLE_T, TABLE_B)
    cv.span(700 * S, 0, W - 1, TABLE_LN)
    for i in range(1, 4):  # table plank seams
        y = (700 + i * 82) * S
        for yy in range(y, y + 3 * S):
            cv.span(yy, 0, W - 1, TABLE_LN, 90)
    # wood grain: gentle wavy strokes
    for i, gy in enumerate(range(742, 1010, 44)):
        pts = [(x, gy + 5 * math.sin(x / 130.0 + i * 1.7)) for x in range(0, 1025, 64)]
        cv.stroke(pts, 3, TABLE_LN, 55)
    # soft spotlight behind the stars of the show
    cv.ellipse(500, 440, 500, 400, WHITE, 46)
    cv.ellipse(500, 440, 360, 300, WHITE, 40)

    # crooked picture frame on the wall: collateral damage
    frame = [(782, 96), (946, 70), (968, 216), (804, 244)]
    cv.polygon([(x + 8, y + 10) for x, y in frame], INK, 60)
    cv.polygon(frame, C('8a5a34'))
    inner = [(800, 116), (930, 94), (948, 202), (820, 224)]
    cv.polygon(inner, C('cfe4e2'))
    # tiny fish in the picture, also looking innocent
    cv.ellipse(872, 160, 42, 20, C('5b9bd5'))
    cv.polygon([(908, 160), (936, 140), (936, 182)], C('5b9bd5'))
    cv.disc(852, 154, 5, EYE)

    # ---------- shadows ----------
    cv.ellipse(395, 918, 268, 46, INK, 70)
    cv.ellipse(812, 884, 185, 36, INK, 70)

    # ---------- coffee pool (under everything on the table) ----------
    pool = blob(795, 910, 200, 58, 0.10, phase=1.1)
    cv.polygon(pool, COFFEE)
    cv.polygon(blob(795, 904, 183, 48, 0.10, phase=1.1), COFFEE_L, 110)
    cv.polygon(blob(768, 898, 138, 34, 0.12, phase=2.2), COFFEE, 150)
    # glossy highlights on the pool: thin, warm, low alpha
    cv.ellipse(716, 890, 50, 4, C('ffd9a8'), 70)
    cv.ellipse(872, 924, 34, 4, C('ffd9a8'), 60)
    cv.ellipse(816, 882, 20, 3, C('ffd9a8'), 85)
    # satellite splashes
    for (x, y, r) in [(566, 872, 12), (1012, 880, 10),
                      (984, 944, 8), (652, 962, 9)]:
        cv.ellipse(x, y, r * 1.5, r * 0.62, COFFEE, 235)

    # paw prints in coffee, leading from the pool straight to the cat
    paw_print(cv, 462, 984, 0.95, 0.25)
    paw_print(cv, 572, 990, 0.95, -0.2)

    # ---------- tail, curled primly around the front ----------
    tail = (bez((238, 806), (150, 872), (210, 946), (360, 946)) +
            bez((360, 946), (470, 946), (540, 928), (566, 896)))
    cv.stroke(tail, 62, INK)
    cv.stroke(tail, 50, CAT)
    for t in (0.16, 0.34, 0.52, 0.70, 0.86):  # tail stripes
        i = int(t * (len(tail) - 1))
        x, y = tail[i]
        cv.stroke([(x - 4, y - 22), (x + 6, y + 22)], 13, CAT_DK, 220)
    cv.disc(566, 896, 25, CREAM)  # cream tail tip, resting near the evidence

    # ---------- body: sitting upright, very composed ----------
    body = (bez((392, 470), (560, 470), (618, 640), (612, 800)) +
            bez((612, 800), (608, 892), (520, 926), (392, 926)) +
            bez((392, 926), (264, 926), (176, 892), (172, 800)) +
            bez((172, 800), (166, 640), (224, 470), (392, 470)))
    cv.polygon(body, CAT)
    # haunches
    cv.ellipse(238, 828, 92, 96, CAT)
    cv.ellipse(548, 828, 92, 96, CAT)
    cv.outline(body, 9)
    # side shading + belly
    cv.ellipse(560, 730, 58, 150, CAT_DK, 90)
    cv.ellipse(392, 742, 128, 172, CREAM)
    cv.ellipse(392, 742, 128, 172, CREAM, 0)  # no-op keeps layering explicit
    # body stripes on the flanks
    for (x, y, a) in [(214, 640, 0.5), (202, 712, 0.35), (574, 640, -0.5), (586, 712, -0.35)]:
        cv.stroke([(x, y), (x + 44 * math.sin(a), y + 40)], 15, CAT_DK, 200)

    # front leg planted firmly: "I have been sitting like this for hours"
    cv.stroke([(316, 700), (312, 856)], 76, INK)
    cv.stroke([(316, 700), (312, 856)], 62, CAT)
    cv.ellipse(312, 882, 52, 30, INK)
    cv.ellipse(312, 878, 48, 27, CREAM)
    for dx in (-18, 0, 18):
        cv.stroke([(312 + dx, 862), (312 + dx, 884)], 5, INK, 160)

    # ---------- head ----------
    # ears first (behind head)
    for sgn in (-1, 1):
        base_x = 392 + sgn * 128
        ear = [(base_x - sgn * 78, 268), (base_x + sgn * 30, 96), (base_x + sgn * 92, 238)]
        cv.polygon(ear, CAT)
        cv.outline(ear, 9)
        inner_ear = [(base_x - sgn * 40, 244), (base_x + sgn * 26, 140), (base_x + sgn * 58, 228)]
        cv.polygon(inner_ear, PINK)
    head = blob(392, 368, 216, 188, 0.015, phase=0.4, n=64)
    cv.polygon(head, CAT)
    cv.outline(head, 9)
    # cheek fluff shading + muzzle
    cv.ellipse(392, 452, 118, 84, CREAM)
    cv.ellipse(560, 420, 44, 96, CAT_DK, 70)
    # forehead stripes
    for dx, ln in ((-64, 52), (0, 64), (64, 52)):
        cv.stroke([(392 + dx, 196), (392 + dx * 0.92, 196 + ln)], 16, CAT_DK, 220)
    for sgn in (-1, 1):  # cheek stripes
        cv.stroke([(392 + sgn * 196, 408), (392 + sgn * 150, 424)], 13, CAT_DK, 200)
        cv.stroke([(392 + sgn * 192, 452), (392 + sgn * 148, 460)], 13, CAT_DK, 200)

    # raised brows: the universal sign of innocence
    for sgn in (-1, 1):
        brow = arc(392 + sgn * 84, 318, 52, 30, math.pi * 1.12, math.pi * 1.88)
        cv.stroke(brow, 11, INK)

    # huge wide eyes, gaze pointedly up and away from the mug
    for sgn in (-1, 1):
        ex = 392 + sgn * 84
        cv.ellipse(ex, 368, 47, 56, WHITE)
        cv.outline(arc(ex, 368, 47, 56, 0, 2 * math.pi), 7)
        cv.ellipse(ex - 21, 350, 24, 30, EYE)          # pupil: up-left, away
        cv.disc(ex - 29, 338, 9, WHITE)
        cv.disc(ex - 12, 364, 5, WHITE, 220)

    # nose + tiny "who, me?" mouth
    cv.polygon([(374, 442), (410, 442), (392, 462)], NOSE)
    cv.outline([(374, 442), (410, 442), (392, 462)], 5)
    cv.stroke(bez((392, 462), (392, 478), (376, 486), (362, 478)), 7, INK)
    cv.stroke(bez((392, 462), (392, 478), (408, 486), (422, 478)), 7, INK)
    # blush
    cv.ellipse(272, 452, 34, 18, PINK, 130)
    cv.ellipse(512, 452, 34, 18, PINK, 130)
    # whiskers
    for sgn in (-1, 1):
        for dy, tilt in ((-16, -14), (2, 2), (20, 18)):
            cv.stroke([(392 + sgn * 92, 452 + dy),
                       (392 + sgn * 238, 452 + dy + tilt)], 5, INK, 170)

    # innocence sparkles around the head
    sparkle(cv, 128, 236, 26)
    sparkle(cv, 668, 210, 20)
    sparkle(cv, 620, 118, 14)
    sparkle(cv, 150, 392, 15)

    # ---------- the raised paw: still hovering over the scene ----------
    arm = bez((516, 648), (596, 640), (648, 612), (676, 576))
    cv.stroke(arm, 72, INK)
    cv.stroke(arm, 58, CAT)
    cv.stroke([(560, 640), (578, 606)], 13, CAT_DK, 200)   # arm stripe
    cv.ellipse(686, 562, 46, 40, INK)
    cv.ellipse(686, 558, 42, 37, CREAM)
    for dx in (-20, 0, 20):  # toe beans, faintly coffee-stained
        cv.ellipse(686 + dx, 540, 10, 12, PINK, 200)
    cv.ellipse(686, 570, 17, 13, PINK, 200)
    cv.ellipse(700, 584, 16, 10, COFFEE, 200)              # the stain
    droplet(cv, 704, 648, 13)                              # caught mid-drip
    droplet(cv, 704, 726, 9)

    # ---------- the mug: freshly tipped, still pouring ----------
    # handle, sticking up since the mug lies on its side
    handle = arc(798, 684, 52, 50, math.pi * 0.92, math.pi * 2.08)
    cv.stroke(handle, 30, INK)
    cv.stroke(handle, 20, MUG)
    # body: tapered cylinder lying on its side, mouth to the right
    mug_body = [(700, 690), (892, 668), (892, 846), (700, 824)]
    cv.polygon(mug_body, MUG)
    # shading bands along the cylinder
    cv.polygon([(700, 690), (892, 668), (892, 706), (700, 726)], MUG_LT, 170)
    cv.polygon([(700, 782), (892, 800), (892, 846), (700, 824)], MUG_DK, 200)
    cv.outline(mug_body, 9)
    # a cheerful stripe + heart that survived the fall
    cv.polygon([(742, 686), (772, 684), (772, 830), (742, 828)], CREAM, 235)
    heart = (bez((826, 756), (800, 722), (762, 748), (826, 806)) +
             bez((826, 806), (890, 748), (852, 722), (826, 756)))
    cv.polygon(heart, CREAM, 245)
    # base (left end) and mouth (right end)
    cv.ellipse(700, 757, 26, 68, MUG_DK)
    cv.outline(arc(700, 757, 26, 68, 0, 2 * math.pi), 8)
    cv.ellipse(894, 757, 40, 90, MUG_LT)
    cv.ellipse(894, 757, 30, 78, COFFEE)
    cv.ellipse(886, 724, 12, 30, COFFEE_L, 200)
    cv.outline(arc(894, 757, 40, 90, 0, 2 * math.pi), 8)
    # coffee still streaming out of the mouth into the pool
    stream = [(888, 818), (910, 822), (918, 884), (900, 894), (886, 852)]
    cv.polygon(stream, COFFEE)
    cv.stroke([(900, 832), (906, 880)], 5, COFFEE_L, 220)
    cv.ellipse(904, 892, 30, 9, COFFEE)  # splash crown where it lands
    # frozen splash droplets around the impact
    for (x, y, r) in [(952, 846, 10), (972, 796, 8), (936, 762, 7), (966, 900, 9)]:
        droplet(cv, x, y, r)
    # a last wisp of steam curling from the spill
    steam = bez((856, 640), (824, 600), (888, 572), (858, 520))
    cv.stroke(steam, 9, WHITE, 130)
    steam2 = bez((922, 656), (896, 620), (948, 596), (926, 548))
    cv.stroke(steam2, 7, WHITE, 100)


def write_png(path, w, h, buf):
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw += buf[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)

    png = b'\x89PNG\r\n\x1a\n'
    png += chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
    png += chunk(b'IDAT', zlib.compress(bytes(raw), 6))
    png += chunk(b'IEND', b'')
    with open(path, 'wb') as f:
        f.write(png)


def downsample(cv):
    """Box-downsample the 2x canvas to 1024x1024."""
    w = h = 1024
    out = bytearray(w * h * 3)
    src, sw = cv.buf, cv.w
    for y in range(h):
        r0 = (2 * y) * sw * 3
        r1 = (2 * y + 1) * sw * 3
        obase = y * w * 3
        for x in range(w):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            o = obase + 3 * x
            out[o]     = (src[i0] + src[i0 + 3] + src[i1] + src[i1 + 3] + 2) >> 2
            out[o + 1] = (src[i0 + 1] + src[i0 + 4] + src[i1 + 1] + src[i1 + 4] + 2) >> 2
            out[o + 2] = (src[i0 + 2] + src[i0 + 5] + src[i1 + 2] + src[i1 + 5] + 2) >> 2
    return out


def main():
    cv = Canvas(W, H)
    draw(cv)
    out = downsample(cv)
    os.makedirs('/output', exist_ok=True)
    write_png('/output/entry.png', 1024, 1024, out)


if __name__ == '__main__':
    main()
