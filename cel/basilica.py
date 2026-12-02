"""Night basilica, Rome 897: depth layers (back wall/apse/window, mid columns+candelabra, fore candle/curtain),
plus sprites that move (flames, hanging lamp)."""
import math
import numpy as np
from kit import *
from stephen import COBALT, SKIN, SKIN_D, SKIN_L, CREAM, GOLD, RED, shade

WW, WH = 1800, 2800
FLOOR = 2330
LIT = mix(SKIN, CREAM, 0.25)          # night: lit surfaces are pink/salmon
WALL = COBALT
WALL_D = mix(COBALT, INK, 0.3)


def back(svg):
    x0, y0 = -260, -260
    x1, y1 = WW + 260, WH + 260
    svg.seed('wall')
    svg.poly(np.array([(x0, y0), (x1, y0), (x1, FLOOR), (x0, FLOOR)]), WALL)
    masonry(svg, x0, y0, x1, FLOOR, course=70, stone=(90, 170), w=2.4, color=INK, op=0.55)
    svg.seed('wallcracks')
    for (x, y, a) in [(120, 1500, 1.2), (1650, 1300, 1.9), (1500, 2000, -1.2), (300, 1900, -0.6)]:
        crack(svg, (x, y), a, 140, w=2.4)
    # apse
    svg.seed('apse')
    cx, top, r = 900, 320, 520
    arc = [(cx + r * math.cos(a), top + r - r * math.sin(a) * 0.95) for a in np.linspace(0, math.pi, 30)]
    ap = [(cx + r, FLOOR)] + arc + [(cx - r, FLOOR)]
    A = svg.fill(ap, WALL_D, jit=0.5)
    svg.clip_begin(A)
    svg.seed('mosaic')
    for y in np.arange(top, FLOOR, 22):
        for x in np.arange(cx - r, cx + r, 22):
            if svg.rng.random() < 0.18:
                svg.poly(ellipse(x + svg.rng.uniform(-4, 4), y, 2.2, 2.2, 6), GOLD, 0.55)
    medallion(svg, cx, top + 330, 150, mix(WALL_D, INK, 0.2), GOLD, w=3.2)
    svg.ink([(cx, top + 220), (cx, top + 440)], 9, GOLD, taper=(0.1, 0.1))
    svg.ink([(cx - 80, top + 300), (cx + 80, top + 300)], 9, GOLD, taper=(0.1, 0.1))
    for k in range(9):
        a = math.pi * (0.1 + 0.8 * k / 8)
        sx, sy = cx + math.cos(a) * 330, top + 520 - math.sin(a) * 300
        sparkle(svg, sx, sy, 14, GOLD)
    svg.clip_end()
    # voussoirs of the apse arch
    svg.seed('voussoir')
    for i in range(18):
        a0, a1 = math.pi * i / 18, math.pi * (i + 1) / 18
        pts = []
        for a in (a0, a1):
            pts.append((cx + r * math.cos(a), top + r - r * math.sin(a) * 0.95))
        for a in (a1, a0):
            pts.append((cx + (r + 70) * math.cos(a), top + r - (r + 70) * math.sin(a) * 0.95))
        col = LIT if (cx + r * math.cos((a0 + a1) / 2)) < cx - 120 else shade(CREAM, 0.55)
        P = svg.fill(pts, col, jit=0.6, smooth=False)
        svg.outline(P, 2.6, closed_pts=True, parts=1)
    svg.outline(np.array(arc), 3.4)
    # window with moon
    svg.seed('window')
    wx0, wx1, wy0, wy1 = 150, 390, 560, 1120
    wr = (wx1 - wx0) / 2
    warc = [((wx0 + wx1) / 2 + wr * math.cos(a), wy0 - wr * math.sin(a) * 0.9 + wr) for a in np.linspace(0, math.pi, 16)]
    wp = [(wx1, wy1)] + warc + [(wx0, wy1)]
    Wn = svg.fill(wp, mix(COBALT, INK, 0.45), jit=0.5)
    svg.clip_begin(Wn)
    mx, my = 300, 760
    for k, rr in enumerate((150, 120, 95, 78)):
        svg.poly(ellipse(mx, my, rr, rr, 40), CREAM, 0.07 + 0.03 * k)
    svg.fill(ellipse(mx, my, 54, 54, 30), CREAM, jit=0.4)
    svg.fill(ellipse(mx + 14, my - 10, 12, 9, 12), shade(CREAM, 0.2), jit=0.3)
    svg.fill(ellipse(mx - 18, my + 16, 8, 7, 12), shade(CREAM, 0.2), jit=0.3)
    for k in range(10):
        sx, sy = svg.rng.uniform(wx0, wx1), svg.rng.uniform(wy0, wy1)
        svg.poly(ellipse(sx, sy, 2.2, 2.2, 6), CREAM, 0.9)
    svg.clip_end()
    svg.outline(np.array(wp), 3.4)
    for x in ((wx0 + wx1) / 2,):
        svg.ink([(x, wy0 - 20), (x, wy1)], 4.5, taper=(0.05, 0.05))
    for y in (760, 940):
        svg.ink([(wx0, y), (wx1, y)], 4.0, taper=(0.05, 0.05))
    # sill (lit)
    S = svg.fill([(wx0 - 30, wy1), (wx1 + 30, wy1), (wx1 + 40, wy1 + 40), (wx0 - 40, wy1 + 40)], LIT, smooth=False)
    svg.outline(S, 2.8, closed_pts=True)
    # floor: cosmati bands
    svg.seed('floor')
    svg.poly(np.array([(x0, FLOOR), (x1, FLOOR), (x1, y1), (x0, y1)]), shade(RED, 0.55))
    for i, y in enumerate(np.arange(FLOOR + 20, y1, 70)):
        svg.ink([(x0, y), (x1, y + svg.rng.uniform(-3, 3))], 2.2, op=0.7, taper=(0.02, 0.02))
        for x in np.arange(x0 + (i % 2) * 45, x1, 90):
            d = [(x, y + 35), (x + 22, y + 14), (x + 44, y + 35), (x + 22, y + 56)]
            svg.poly(np.array(d), shade(CREAM, 0.5), 0.9)
            svg.poly(ellipse(x + 22, y + 35, 6, 6, 8), shade(GOLD, 0.45), 0.9)
    svg.ink([(x0, FLOOR), (x1, FLOOR)], 3.6, taper=(0.02, 0.02))
    # moonbeam shaft from the window, landing as a warm patch on the floor (two flat tones, hard edges)
    svg.seed('shaft')
    svg.poly(np.array([(wx1, wy0 + 60), (wx0, wy1), (980, WH + 200), (1900, WH + 200), (1900, 2300)]), LIT, 0.16)
    svg.poly(np.array([(560, FLOOR), (1500, FLOOR), (1900, WH + 200), (980, WH + 200)]), LIT, 0.38)


def column(svg, xa, xb, tag):
    svg.seed(tag)
    capy0, capy1, basey = 230, 430, 2200
    shaft = [(xa + 18, capy1), (xb - 18, capy1), (xb - 10, basey), (xa + 10, basey)]
    S = svg.fill(shaft, LIT, smooth=False)
    svg.clip_begin(S)
    mid = (xa + xb) / 2
    svg.poly(np.array([(mid + 10, capy1 - 10), (xb + 10, capy1 - 10), (xb + 10, basey + 10), (mid - 40, basey + 10)]),
             shade(CREAM, 0.55))
    for x in np.linspace(xa + 40, xb - 40, 6):
        svg.fine([(x, capy1 + 10), (x + 2, (capy1 + basey) / 2), (x - 1, basey - 10)], 1.6, op=0.55)
    ticks(svg, shaft, 90, (4, 7), angle=1.57, spread=0.3)
    crack(svg, (xa + 60, 1200), 1.2, 160, w=2.2)
    crack(svg, (xb - 50, 1700), 2.0, 120, w=2.0)
    svg.clip_end()
    svg.outline(S, 3.4, closed_pts=True)
    # capital with acanthus scrolls
    svg.seed(tag + 'cap')
    cp = [(xa - 20, capy0), (xb + 20, capy0), (xb - 10, capy1), (xa + 10, capy1)]
    C = svg.fill(cp, mix(GOLD, CREAM, 0.4), smooth=False)
    svg.clip_begin(C)
    svg.poly(np.array([(mid + 20, capy0 - 10), (xb + 40, capy0 - 10), (xb + 40, capy1 + 10), (mid - 10, capy1 + 10)]),
             shade(GOLD, 0.5))
    for x in np.linspace(xa + 20, xb - 20, 4):
        scroll(svg, x - 14, capy0 + 60, 16, -1, w=2.2, color=INK)
        scroll(svg, x + 14, capy0 + 60, 16, 1, w=2.2, color=INK)
        svg.fine([(x, capy1 - 10), (x - 6, capy0 + 100), (x, capy0 + 80)], 1.8)
    svg.clip_end()
    svg.outline(C, 3.4, closed_pts=True)
    ab = [(xa - 30, capy0 - 50), (xb + 30, capy0 - 50), (xb + 30, capy0), (xa - 30, capy0)]
    Ab = svg.fill(ab, LIT, smooth=False)
    svg.outline(Ab, 3.0, closed_pts=True)
    # plinth
    svg.seed(tag + 'base')
    bp = [(xa - 30, basey), (xb + 30, basey), (xb + 40, FLOOR + 40), (xa - 40, FLOOR + 40)]
    B = svg.fill(bp, LIT, smooth=False)
    svg.clip_begin(B)
    svg.poly(np.array([(mid, basey - 10), (xb + 60, basey - 10), (xb + 60, FLOOR + 60), (mid - 30, FLOOR + 60)]),
             shade(CREAM, 0.55))
    masonry(svg, xa - 40, basey, xb + 40, FLOOR + 40, course=45, stone=(60, 110), w=2.0)
    svg.clip_end()
    svg.outline(B, 3.2, closed_pts=True)
    svg.poly(np.array([(xa - 40, -300), (xb + 40, -300), (xb + 30, capy0 - 50), (xa - 30, capy0 - 50)]), WALL_D)


def candelabrum(svg, x, top, tag):
    svg.seed(tag)
    # iron/gilt pole on a tripod
    svg.ink([(x, top + 60), (x + 2, (top + FLOOR) / 2), (x, FLOOR - 40)], 14, INK, taper=(0.02, 0.02), press=0.1)
    svg.ink([(x - 3, top + 80), (x - 3, FLOOR - 60)], 3, GOLD, op=0.8, taper=(0.1, 0.1))
    for s in (-1, 1):
        svg.ink([(x, FLOOR - 70), (x + s * 50, FLOOR - 20), (x + s * 80, FLOOR + 10)], 10, INK, taper=(0.05, 0.4))
    for yy in (top + 300, top + 600):
        K = svg.fill(ellipse(x, yy, 22, 14, 14), GOLD)
        svg.outline(K, 2.4, closed_pts=True, parts=2)
    cup = [(x - 46, top + 40), (x + 46, top + 40), (x + 30, top + 74), (x - 30, top + 74)]
    C = svg.fill(cup, GOLD, smooth=False)
    svg.clip_begin(C)
    svg.poly(np.array([(x + 6, top), (x + 60, top), (x + 60, top + 90), (x + 14, top + 90)]), shade(GOLD, 0.45))
    svg.clip_end()
    svg.outline(C, 2.8, closed_pts=True)
    sparkle(svg, x - 26, top + 52, 10)
    cd = [(x - 18, top - 60), (x + 18, top - 60), (x + 18, top + 42), (x - 18, top + 42)]
    Cd = svg.fill(cd, CREAM, smooth=False)
    svg.clip_begin(Cd)
    svg.poly(np.array([(x + 4, top - 70), (x + 30, top - 70), (x + 30, top + 50), (x + 4, top + 50)]), shade(CREAM, 0.4))
    svg.fill([(x - 18, top - 60), (x - 6, top - 60), (x - 8, top - 30), (x - 12, top - 26), (x - 16, top - 36)], CREAM, jit=0.3)
    svg.clip_end()
    svg.outline(Cd, 2.6, closed_pts=True)
    svg.ink([(x - 12, top - 58), (x - 14, top - 36), (x - 10, top - 26)], 2.0, taper=(0.2, 0.6))  # wax drip
    svg.ink([(x, top - 60), (x + 1, top - 72)], 2.4, taper=(0.1, 0.4))  # wick


CANDLES = [(400, 1420), (1400, 1420)]   # (x, top of candle stick top) in world coords


def mid(svg):
    column(svg, 40, 330, 'colL')
    column(svg, 1470, 1760, 'colR')
    for i, (x, top) in enumerate(CANDLES):
        candelabrum(svg, x, top, 'cand%d' % i)


FORE_CANDLE = (110, 1980)


def fore(svg):
    # a fat foreground candle on a gilt stand at bottom-left, curtain edge at top-right
    svg.seed('fcandle')
    x, top = FORE_CANDLE
    st = [(x - 120, top + 260), (x + 120, top + 260), (x + 90, top + 330), (x + 60, WH + 300), (x - 60, WH + 300), (x - 90, top + 330)]
    S = svg.fill(st, GOLD)
    svg.clip_begin(S)
    svg.poly(np.array([(x + 10, top + 200), (x + 200, top + 200), (x + 200, WH + 400), (x + 20, WH + 400)]), shade(GOLD, 0.5))
    brocade(svg, st, cell=40, color=INK, op=0.7)
    svg.clip_end()
    svg.outline(S, 3.6, closed_pts=True)
    sparkle(svg, x - 70, top + 290, 16)
    cd = [(x - 70, top), (x + 70, top), (x + 72, top + 262), (x - 72, top + 262)]
    C = svg.fill(cd, CREAM, smooth=False)
    svg.clip_begin(C)
    svg.poly(np.array([(x + 10, top - 20), (x + 100, top - 20), (x + 100, top + 280), (x + 20, top + 280)]), shade(CREAM, 0.45))
    svg.fill([(x - 70, top), (x - 30, top), (x - 34, top + 60), (x - 46, top + 90), (x - 58, top + 50)], CREAM, jit=0.3)
    svg.clip_end()
    svg.outline(C, 3.4, closed_pts=True)
    svg.ink([(x - 46, top + 4), (x - 48, top + 60), (x - 44, top + 90)], 2.6, taper=(0.2, 0.6))
    svg.ink([(x, top), (x + 2, top - 22)], 3.2, taper=(0.1, 0.4))
    svg.seed('curtain')
    cu = [(1640, -300), (WW + 300, -300), (WW + 300, 1300), (1780, 1200), (1700, 900), (1660, 500)]
    Cu = svg.fill(cu, RED)
    svg.clip_begin(Cu)
    svg.poly(np.array([(1700, -300), (WW + 300, -300), (WW + 300, 1400), (1760, 1400)]), shade(RED, 0.5))
    for xx in (1700, 1760, 1830, 1900):
        svg.ink([(xx, -300), (xx + 10, 500), (xx + 30, 1250)], 3.0, taper=(0.1, 0.5))
    brocade(svg, cu, cell=60, color=GOLD, op=0.7)
    svg.clip_end()
    svg.outline(Cu, 3.6, closed_pts=True)
    for k in range(14):  # gold fringe
        t = k / 13
        px, py = 1660 + (1780 - 1660) * t ** 0.8, 500 + (1200 - 500) * t
        svg.ink([(px, py), (px - 4, py + 26)], 3, GOLD, taper=(0.1, 0.5))


def flame(svg, i, sc=1.0):
    svg.seed('flame%d' % i)
    r = svg.rng
    lean = r.uniform(-8, 8) * sc
    h = r.uniform(52, 66) * sc
    outer = [(-14 * sc, 0), (-15 * sc, -h * 0.35), (lean * 0.5 - 6 * sc, -h * 0.75), (lean, -h), (lean * 0.5 + 7 * sc, -h * 0.72),
             (15 * sc, -h * 0.32), (13 * sc, 4 * sc), (0, 10 * sc)]
    svg.fill(outer, RED, jit=0.5)
    mid_ = [(p[0] * 0.72, p[1] * 0.8 + 3 * sc) for p in outer]
    svg.fill(mid_, GOLD, jit=0.4)
    core = [(p[0] * 0.4, p[1] * 0.5 + 4 * sc) for p in outer]
    svg.fill(core, '#fff4d8', jit=0.3)
    svg.outline(outer, 2.0 * sc ** 0.5, color=FINE, parts=2, op=0.85)


def lamp(svg):
    """Hanging oil lamp; local (0,0) is the chain's ceiling pivot, lamp bowl at y=900."""
    svg.seed('lamp')
    for k in range(30):
        y = k * 30
        svg.poly(ellipse(svg.rng.uniform(-1, 1), y + 15, 5, 13, 10), INK, 1)
        svg.poly(ellipse(0, y + 15, 2, 8, 8), GOLD, 0.6)
    for s in (-1, 1):
        svg.ink([(0, 900), (s * 70, 960)], 3.0, taper=(0.1, 0.1))
    bowl = [(-90, 960), (90, 960), (70, 1010), (20, 1036), (-20, 1036), (-70, 1010)]
    B = svg.fill(bowl, GOLD)
    svg.clip_begin(B)
    svg.poly(np.array([(10, 940), (120, 940), (120, 1050), (30, 1050)]), shade(GOLD, 0.45))
    for x in (-50, 0, 50):
        medallion(svg, x, 990, 11, RED, GOLD, w=1.6)
    svg.clip_end()
    svg.outline(B, 3.0, closed_pts=True)
    K = svg.fill(ellipse(0, 1044, 14, 10, 10), GOLD)
    svg.outline(K, 2.2, closed_pts=True, parts=2)


SPRITE_BOX = {'flame': (-40, -90, 80, 110), 'lamp': (-110, -10, 220, 1070)}
LAMP_PIVOT = (1340, -260)
LAMP_FLAME = (0, 960)
LAMP_GLINT = (-56, 980)


def build(outdir):
    import os
    os.makedirs(outdir, exist_ok=True)
    L = {}
    s = Svg(-260, -260, WW + 520, WH + 520, scale=1.4)
    back(s)
    L['back'] = s.render(os.path.join(outdir, 'set_back.png'))
    s = Svg(-60, -320, WW + 120, WH + 360, scale=1.4)
    mid(s)
    L['mid'] = s.render(os.path.join(outdir, 'set_mid.png'))
    s = Svg(-300, -320, WW + 620, WH + 640, scale=1.2)
    fore(s)
    L['fore'] = s.render(os.path.join(outdir, 'set_fore.png'))
    for i in range(6):
        s = Svg(*SPRITE_BOX['flame'], scale=3.0)
        flame(s, i)
        L['flame%d' % i] = s.render(os.path.join(outdir, 'flame%d.png' % i))
    s = Svg(*SPRITE_BOX['lamp'], scale=2.0)
    lamp(s)
    L['lamp'] = s.render(os.path.join(outdir, 'lamp.png'))
    return L
