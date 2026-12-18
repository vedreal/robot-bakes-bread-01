#!/usr/bin/env python3
"""A tiny, earnest kitchen robot, dusted in flour, proudly holding up a
hilariously lopsided sourdough loaf like a trophy.

Pure standard library: a small scanline rasteriser (polygons, ellipses,
thick strokes) renders the scene at 2x supersampling, box-downsamples to
1024x1024 for clean anti-aliased edges, and writes a PNG with zlib+struct.
No third-party packages, no external assets, fully deterministic.
"""
import math
import os
import struct
import zlib

SS = 2                 # supersampling factor
W = H = 1024 * SS      # internal canvas; output is 1024x1024


def C(hexstr):
    h = hexstr.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def span(self, y, x0, x1, col, alpha=1.0):
        if y < 0 or y >= H:
            return
        x0 = max(0, int(x0)); x1 = min(W - 1, int(x1))
        if x1 < x0:
            return
        base = (y * W + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 0.999:
            self.px[base:base + n * 3] = bytes(col) * n
        else:
            ia = 1.0 - alpha
            r, g, b = col
            px = self.px
            for i in range(base, base + n * 3, 3):
                px[i] = int(px[i] * ia + r * alpha)
                px[i + 1] = int(px[i + 1] * ia + g * alpha)
                px[i + 2] = int(px[i + 2] * ia + b * alpha)

    def poly(self, pts, col, alpha=1.0):
        """Scanline polygon fill; pts in 1024-space."""
        p = [(x * SS, y * SS) for x, y in pts]
        ys = [q[1] for q in p]
        y0, y1 = max(0, int(min(ys))), min(H - 1, int(max(ys)))
        n = len(p)
        for y in range(y0, y1 + 1):
            yc = y + 0.5
            xs = []
            for i in range(n):
                x1, yy1 = p[i]; x2, yy2 = p[(i + 1) % n]
                if (yy1 <= yc < yy2) or (yy2 <= yc < yy1):
                    xs.append(x1 + (yc - yy1) * (x2 - x1) / (yy2 - yy1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(y, xs[i], xs[i + 1], col, alpha)

    def ellipse(self, cx, cy, rx, ry, col, alpha=1.0, rot=0.0):
        pts = []
        cr, sr = math.cos(rot), math.sin(rot)
        for i in range(64):
            a = 2 * math.pi * i / 64
            ex, ey = rx * math.cos(a), ry * math.sin(a)
            pts.append((cx + ex * cr - ey * sr, cy + ex * sr + ey * cr))
        self.poly(pts, col, alpha)

    def circle(self, cx, cy, r, col, alpha=1.0):
        self.ellipse(cx, cy, r, r, col, alpha)

    def stroke(self, pts, width, col, alpha=1.0):
        """Thick polyline with round joints/caps."""
        r = width / 2.0
        for i in range(len(pts) - 1):
            (x1, y1), (x2, y2) = pts[i], pts[i + 1]
            dx, dy = x2 - x1, y2 - y1
            ln = math.hypot(dx, dy) or 1.0
            nx, ny = -dy / ln * r, dx / ln * r
            self.poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                       (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], col, alpha)
            self.circle(x1, y1, r, col, alpha)
        self.circle(pts[-1][0], pts[-1][1], r, col, alpha)

    def rrect(self, x, y, w, h, r, col, alpha=1.0):
        pts = []
        for cx, cy, a0 in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0),
                           (x + r, y + h - r, 90), (x + r, y + r, 180)):
            for i in range(13):
                a = math.radians(a0 + 90 * i / 12)
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        self.poly(pts, col, alpha)


def bez(p0, p1, p2, p3, n=28):
    out = []
    for i in range(n + 1):
        t = i / n; u = 1 - t
        out.append((u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
    return out


def blob(cx, cy, rx, ry, wobble, phase=0.0, n=56):
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        k = 1.0 + wobble * math.sin(3 * a + phase) + 0.5 * wobble * math.sin(5 * a + phase * 2)
        pts.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)))
    return pts


def scaled(pts, cx, cy, k):
    return [(cx + (x - cx) * k, cy + (y - cy) * k) for x, y in pts]


def star(cx, cy, r, col, alpha=1.0):
    pts = []
    for i in range(8):
        a = math.pi / 2 + i * math.pi / 4
        rr = r if i % 2 == 0 else r * 0.32
        pts.append((cx + rr * math.cos(a), cy - rr * math.sin(a)))
    return pts


# palette -----------------------------------------------------------------
INK    = C("21343a")   # deep teal-brown outline
TEAL_D = C("14424c")
TEAL   = C("1d5c63")
TEAL_L = C("2e7d7b")
CREAM  = C("fdf1dc")
WARM   = C("f6dfae")
WARM_L = C("fbeecb")
WOOD   = C("8a5a38")
WOOD_L = C("b07a4a")
WOOD_D = C("6f4429")
BODY   = C("fdf3e0")
BODY_S = C("ecd9b8")
MINT   = C("7fc8b5")
MINT_D = C("4f9d8a")
CORAL  = C("ef6f5c")
CORAL_D = C("d14f3e")
PINK   = C("ffb3a0")
CRUST  = C("dd913f")
CRUST_L = C("f2b25c")
CRUST_D = C("b96a28")
CRUST_X = C("96521f")
FLOUR  = C("fffaf0")
GOLD   = C("ffd166")
SCREEN = C("17333b")


def draw(cv):
    # --- background: teal wall, warm arched window, spotlight -------------
    for y in range(1024):
        t = y / 1024
        col = tuple(int(TEAL_D[i] + (TEAL[i] - TEAL_D[i]) * t) for i in range(3))
        cv.span(y * SS, 0, W - 1, col)
        cv.span(y * SS + 1, 0, W - 1, col)
    arch = [(212, 830), (212, 330)] + \
        [(512 + 300 * math.cos(math.radians(180 - 180 * i / 40)),
          330 - 300 * math.sin(math.radians(180 - 180 * i / 40))) for i in range(41)] + \
        [(812, 830)]
    cv.poly(scaled(arch, 512, 500, 1.035), INK)
    cv.poly(arch, WARM)
    inner = scaled(arch, 512, 520, 0.92)
    cv.poly(inner, WARM_L)
    cv.circle(668, 205, 62, C("ffd98a"))                    # low sun
    cv.circle(668, 205, 62, C("fff3c4"), 0.35)
    cv.stroke([(512, 78), (512, 830)], 13, TEAL)            # window mullions
    cv.stroke([(238, 470), (786, 470)], 13, TEAL)
    cv.ellipse(512, 470, 470, 470, C("fff2cf"), 0.10)       # spotlight glow
    cv.ellipse(512, 470, 320, 320, C("fff2cf"), 0.09)

    # --- countertop the tiny robot stands on ------------------------------
    cv.poly([(0, 818), (1024, 818), (1024, 1024), (0, 1024)], WOOD)
    cv.poly([(0, 818), (1024, 818), (1024, 856), (0, 856)], WOOD_L)
    cv.stroke([(0, 818), (1024, 818)], 7, WOOD_D)
    for x in (150, 400, 660, 900):
        cv.stroke([(x, 862), (x - 26, 1024)], 5, WOOD_D, 0.55)
    cv.stroke([(0, 940), (1024, 940)], 5, WOOD_D, 0.4)
    cv.ellipse(512, 858, 235, 30, C("4a2c17"), 0.35)        # robot shadow

    # flour pile + scattered dust on the counter
    cv.poly(blob(150, 838, 86, 24, 0.10, 1.0), FLOUR)
    cv.poly(blob(150, 826, 52, 20, 0.12, 2.0), FLOUR)
    for (x, y, r) in [(268, 856, 7), (318, 838, 5), (712, 850, 6), (770, 836, 5),
                      (96, 876, 6), (880, 862, 6), (640, 868, 5)]:
        cv.circle(x, y, r, FLOUR, 0.9)
    # rolling pin, right
    cv.stroke([(742, 842), (918, 818)], 34, C("d9a066"))
    cv.stroke([(742, 842), (918, 818)], 34, INK, 0.0)
    cv.stroke([(716, 846), (748, 842)], 15, WOOD_D)
    cv.stroke([(912, 819), (946, 814)], 15, WOOD_D)
    cv.stroke([(762, 832), (900, 810)], 8, C("efc188"))
    # little flour sack, left
    sack = [(52, 830), (58, 742), (84, 716), (128, 716), (152, 742), (158, 830)]
    cv.poly(scaled(sack, 105, 780, 1.05), INK)
    cv.poly(sack, C("e8dcc0"))
    cv.poly([(58, 742), (152, 742), (156, 782), (54, 782)], CORAL)
    for dx, dy, rot in [(-11, 4, -0.6), (0, -4, 0.0), (11, 4, 0.6)]:
        cv.ellipse(105 + dx, 762 + dy, 6, 13, CREAM, rot=rot)  # wheat grains
    cv.poly(blob(105, 722, 34, 13, 0.15, 0.5), FLOUR)

    # --- arms behind loaf/body (raised in a proud V) ----------------------
    for sgn in (-1, 1):
        sh = (512 + sgn * 118, 648)
        el = (512 + sgn * 238, 520)
        hd = (252, 360) if sgn < 0 else (772, 414)
        cv.stroke([sh, el, hd], 46, INK)
        cv.stroke([sh, el, hd], 34, BODY_S)
        cv.circle(el[0], el[1], 21, MINT_D)
        cv.circle(el[0], el[1], 10, BODY)
        cv.circle(el[0], el[1], 25, INK, 0.0)

    # --- legs: knees bent, one heel lifted, leaning under the weight ------
    cv.stroke([(468, 782), (440, 822)], 40, INK)
    cv.stroke([(468, 782), (440, 822)], 28, BODY_S)
    cv.stroke([(556, 782), (592, 812)], 40, INK)
    cv.stroke([(556, 782), (592, 812)], 28, BODY_S)
    cv.ellipse(430, 836, 56, 24, INK)
    cv.ellipse(430, 832, 54, 23, CORAL)                     # flat shoe
    cv.ellipse(604, 824, 54, 23, INK, rot=-0.45)
    cv.ellipse(604, 820, 52, 22, CORAL, rot=-0.45)           # tiptoe shoe

    # --- body: plump egg, chest out, mint apron ---------------------------
    body = blob(512, 700, 138, 122, 0.02, 0.4)
    cv.poly(scaled(body, 512, 700, 1.045), INK)
    cv.poly(body, BODY)
    cv.ellipse(512, 724, 96, 84, MINT)                      # apron
    cv.ellipse(512, 724, 96, 84, INK, 0.0)
    cv.stroke([(452, 622), (470, 668)], 16, MINT)
    cv.stroke([(572, 622), (554, 668)], 16, MINT)
    cv.rrect(478, 748, 68, 46, 12, MINT_D)                  # pocket
    heart = [(512, 742), (488, 716), (492, 696), (512, 706), (532, 696), (536, 716)]
    cv.poly(heart, CORAL)
    # flour handprint + dusting on the body
    cv.poly(blob(448, 706, 30, 24, 0.25, 1.3), FLOUR, 0.85)
    cv.poly(blob(584, 764, 36, 22, 0.25, 2.6), FLOUR, 0.8)
    for dx, dy in [(-14, -26), (0, -32), (14, -26)]:
        cv.circle(448 + dx, 706 + dy, 7, FLOUR, 0.85)

    # --- head: big dome, dark face screen, eyes up at the loaf ------------
    cv.ellipse(512, 512, 158, 138, INK)
    cv.ellipse(512, 508, 152, 132, BODY)
    cv.circle(356, 520, 30, INK); cv.circle(356, 520, 26, CORAL)   # ear knobs
    cv.circle(668, 520, 30, INK); cv.circle(668, 520, 26, CORAL)
    cv.circle(356, 520, 11, GOLD); cv.circle(668, 520, 11, GOLD)
    cv.ellipse(512, 516, 124, 104, SCREEN)                  # face screen
    cv.ellipse(470, 470, 62, 34, C("ffffff"), 0.10, rot=-0.5)  # screen sheen
    for sgn in (-1, 1):                                     # big sparkly eyes, looking up
        ex = 512 + sgn * 52
        cv.ellipse(ex, 500, 27, 34, C("ffffff"))
        cv.circle(ex + sgn * 3, 488, 15, INK)
        cv.circle(ex + sgn * 3 - 5, 481, 6, C("ffffff"))
        cv.circle(ex + sgn * 3 + 6, 495, 3.5, C("ffffff"))
        cv.stroke(bez((ex - 26, 452), (ex - 8, 440), (ex + 12, 440), (ex + 27, 450)),
                  8, C("bfe8dd"))                           # raised brows
        cv.ellipse(512 + sgn * 88, 548, 24, 14, PINK, 0.9)  # rosy cheeks
    # proud open smile
    cv.poly(bez((478, 548), (494, 584), (530, 584), (546, 548)) +
            bez((546, 548), (528, 560), (496, 560), (478, 548)), C("ffffff"))
    cv.stroke(bez((478, 548), (494, 584), (530, 584), (546, 548)), 7, C("bfe8dd"))
    # flour smudge on the dome + cheek
    cv.poly(blob(430, 424, 44, 20, 0.3, 0.8), FLOUR, 0.9)
    cv.poly(blob(596, 448, 30, 15, 0.3, 2.2), FLOUR, 0.85)
    cv.circle(404, 452, 9, FLOUR, 0.9)
    # effort sweat drop
    cv.poly(bez((326, 446), (310, 480), (314, 502), (328, 506)) +
            bez((328, 506), (342, 502), (344, 478), (326, 446)), C("8fd3e8"))

    # coral neckerchief (the chef hat slipped off long ago)
    cv.poly([(466, 616), (558, 616), (512, 660)], CORAL)
    cv.circle(512, 622, 12, CORAL_D)
    cv.circle(512, 624, 14, INK, 0.0)

    # --- THE LOAF: huge, lopsided, one side ballooned, one side drooping -
    loaf = (bez((232, 318), (198, 214), (262, 104), (398, 80)) +          # left dome balloons up
            bez((398, 80), (502, 60), (556, 104), (612, 140)) +           # lopsided peak
            bez((612, 140), (714, 190), (800, 244), (806, 322)) +         # right side sags down
            bez((806, 322), (810, 392), (756, 434), (702, 414)) +         # drooping lobe, much lower
            bez((702, 414), (668, 448), (610, 434), (576, 398)) +         # wobbly underside
            bez((576, 398), (462, 404), (322, 372), (266, 344)) +         # tilted: left rides high
            bez((266, 344), (242, 336), (234, 330), (232, 318)))
    cv.poly(scaled(loaf, 512, 250, 1.03), INK)
    cv.poly(loaf, CRUST)
    # golden top light + toasted underside
    cv.poly(blob(430, 168, 190, 74, 0.06, 0.7), CRUST_L, 0.85)
    cv.poly(blob(690, 268, 96, 56, 0.08, 2.0), CRUST_L, 0.55)
    cv.poly(bez((262, 336), (430, 392), (620, 424), (748, 398)) +
            bez((748, 398), (620, 398), (430, 368), (262, 336)), CRUST_D, 0.75)
    # sourdough scoring slashes, opening pale
    for (x, y, ln, ang) in [(330, 196, 92, -0.62), (428, 150, 100, -0.55), (522, 138, 88, -0.42)]:
        dx, dy = math.cos(ang) * ln / 2, math.sin(ang) * ln / 2
        cv.stroke(bez((x - dx, y - dy), (x - dx * 0.3, y - dy - 13),
                      (x + dx * 0.3, y + dy - 13), (x + dx, y + dy)), 15, C("f7e3bb"))
        cv.stroke(bez((x - dx, y - dy + 8), (x, y - 4), (x + dx, y + dy + 8), (x + dx, y + dy + 8)),
                  6, CRUST_X, 0.7)
    # crisp ear ridge along the ballooned dome
    cv.stroke(bez((268, 168), (330, 96), (452, 70), (548, 100), n=64), 7, CRUST_X, 0.4)
    # flour dusting + cracks on the crust (light, speckled)
    cv.poly(blob(330, 262, 46, 20, 0.3, 1.4), FLOUR, 0.55)
    cv.poly(blob(650, 232, 40, 18, 0.3, 2.8), FLOUR, 0.5)
    cv.poly(blob(500, 312, 52, 18, 0.3, 0.2), FLOUR, 0.42)
    for (x, y) in [(392, 238), (586, 262), (716, 330), (300, 300), (470, 196)]:
        cv.circle(x, y, 6, FLOUR, 0.6)
    for pts in [[(300, 292), (330, 310), (322, 332)], [(716, 352), (740, 368), (732, 390)]]:
        cv.stroke(pts, 6, CRUST_X, 0.65)

    # oven mitts gripping the loaf from below
    for sgn in (-1, 1):
        mx, my = (252, 352) if sgn < 0 else (772, 406)
        cv.ellipse(mx, my, 52, 58, INK, rot=sgn * 0.35)
        cv.ellipse(mx, my, 47, 53, CORAL, rot=sgn * 0.35)
        cv.ellipse(mx - sgn * 34, my - 26, 20, 30, CORAL, rot=sgn * 0.7)  # thumb
        cv.stroke([(mx - 34, my + 34), (mx + 34, my + 34)], 13, CREAM)     # cuff
        cv.poly(blob(mx, my - 8, 26, 18, 0.3, 1.1), FLOUR, 0.8)           # floury mitt

    for (x, y, sgn) in [(168, 330, -1), (856, 384, 1)]:
        for r in (26, 42):
            pts = [(x + sgn * r * math.cos(math.radians(a)),
                    y + r * math.sin(math.radians(a))) for a in range(-50, 55, 10)]
            cv.stroke(pts, 7, GOLD, 0.85)
    # --- steam curls, sparkles, flour puffs -------------------------------
    for (x, y, s) in [(300, 128, 0.9), (706, 196, 0.75)]:
        pts = [(x + s * 22 * math.sin(i / 18 * 2.6), y - i * 3.4) for i in range(19)]
        cv.stroke(pts, 12 * s, C("ffffff"), 0.7)
    for (x, y, r) in [(168, 150, 26), (862, 168, 30), (896, 330, 20), (140, 330, 18)]:
        cv.poly(star(x, y, r, GOLD), GOLD, 0.95)
    for (x, y, r) in [(356, 838, 30), (668, 838, 34), (404, 856, 22), (622, 856, 24)]:
        cv.poly(blob(x, y, r, r * 0.55, 0.25, x), FLOUR, 0.85)
    for (x, y, r) in [(238, 470, 6), (282, 420, 5), (762, 452, 6), (724, 404, 5),
                      (196, 560, 5), (830, 560, 5), (512, 60, 5)]:
        cv.circle(x, y, r, FLOUR, 0.8)

    # gentle vignette
    for i in range(26):
        a = 0.012
        cv.poly([(0, i * 4), (1024, i * 4), (1024, i * 4 + 4), (0, i * 4 + 4)], INK, a)
        cv.poly([(0, 1024 - i * 4 - 4), (1024, 1024 - i * 4 - 4),
                 (1024, 1024 - i * 4), (0, 1024 - i * 4)], INK, a)


def downsample(cv):
    """2x2 box filter: 2048x2048 -> 1024x1024 RGB bytes."""
    src, out = cv.px, bytearray(1024 * 1024 * 3)
    row = W * 3
    for y in range(1024):
        s0 = (2 * y) * row
        s1 = s0 + row
        o = y * 1024 * 3
        for x in range(1024):
            i = s0 + x * 6
            j = s1 + x * 6
            out[o] = (src[i] + src[i + 3] + src[j] + src[j + 3]) >> 2
            out[o + 1] = (src[i + 1] + src[i + 4] + src[j + 1] + src[j + 4]) >> 2
            out[o + 2] = (src[i + 2] + src[i + 5] + src[j + 2] + src[j + 5]) >> 2
            o += 3
    return bytes(out)


def write_png(path, rgb):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    raw = b"".join(b"\x00" + rgb[y * 3072:(y + 1) * 3072] for y in range(1024))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out = os.environ.get("ENTRY_OUT", "/output/entry.png")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    cv = Canvas()
    draw(cv)
    size = write_png(out, downsample(cv))
    print(f"wrote {out}: 1024x1024 PNG, {size} bytes")


if __name__ == "__main__":
    main()
