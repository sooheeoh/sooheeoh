"""Pope Stephen VI (caricature, d. 897): huge pear-shaped jaw, conical camelaucum cap,
barbed black brows, gold fisherman's ring. Built as a jointed cut-out rig."""
import math
import numpy as np
from kit import *

# ---- locked palette (5 colours) + skin shade/light
COBALT = '#2c46b0'
SKIN = '#f07f66'      # salmon, whole cast
SKIN_D = '#c3574a'
SKIN_L = '#ffb49a'
CREAM = '#f3e3c3'
GOLD = '#e1a73a'
RED = '#ad2f28'


def shade(c, t=0.42):
    return mix(c, COBALT, t)


MY = -195.0   # mouth line (head coords)
JD = 95.0     # full jaw drop


def sm(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def warp(pts, jaw):
    P = np.array(pts, float)
    if jaw == 0:
        return P
    k = sm((P[:, 1] - MY) / 22.0)
    P[:, 1] += jaw * JD * k
    P[:, 0] *= 1 - 0.05 * jaw * k
    return P


FACE = [(-200, -470), (-232, -405), (-250, -310), (-262, -240), (-290, -130), (-286, -30), (-240, 30),
        (-150, 52), (0, 62), (150, 52), (240, 30), (286, -30), (290, -130), (262, -240), (250, -310),
        (232, -405), (200, -470), (0, -480)]

EXPR = {
    'neutral': dict(brow='neutral', lid=0.38, look=(0, 0), mouth='flat', jaw=0.0, eyes='open'),
    'blink': dict(brow='neutral', lid=0.38, look=(0, 0), mouth='flat', jaw=0.0, eyes='closed'),
    'smug': dict(brow='smug', lid=0.55, look=(0.7, 0), mouth='smirk', jaw=0.0, eyes='open'),
    'smug_blink': dict(brow='smug', lid=0.55, look=(0, 0), mouth='smirk', jaw=0.0, eyes='closed'),
    'smug_chuckle': dict(brow='smug', lid=0.62, look=(0.3, 0), mouth='chuckle', jaw=0.28, eyes='open'),
    'anger_shout': dict(brow='anger', lid=0.18, look=(0, 0.1), mouth='shout', jaw=1.0, eyes='open', pupil=0.24),
    'anger_teeth': dict(brow='anger', lid=0.22, look=(-0.2, 0.1), mouth='clench', jaw=0.12, eyes='open', pupil=0.24),
    'anger_blink': dict(brow='anger', lid=0.2, look=(0, 0), mouth='clench', jaw=0.12, eyes='closed'),
    'shock': dict(brow='shock', lid=0.0, look=(0, 0), mouth='o', jaw=0.8, eyes='shock'),
}

BROWS = {  # (inner dy, outer dy, inner dx)
    'neutral': ((0, 0), (0, 0)),
    'smug': ((-6, -22), (8, 6)),     # screen-left raised, screen-right lowered
    'anger': ((30, -14), (30, -14)),
    'shock': ((-34, -26), (-34, -26)),
}


def brow(svg, side, kind):
    s = side  # -1 screen-left, +1 screen-right
    (din, dout) = BROWS[kind][0 if s < 0 else 1]
    ix, ox = 22 * s, 128 * s
    if kind == 'anger':
        ix = 12 * s
    top = [(ix, -380 + din), (s * 70, -398 + (din + dout) / 2 - 4), (ox, -386 + dout)]
    bot = [(ix, -364 + din), (s * 72, -376 + (din + dout) / 2), (ox, -372 + dout)]
    if s > 0:
        top, bot = top, bot
    barbed(svg, top, bot, INK, spikes=10, spike_len=-7)
    # stray hairs
    r = svg.rng
    for k in range(5):
        t = r.uniform(0.1, 0.9)
        x = ix + (ox - ix) * t
        y = -392 + din + (dout - din) * t
        svg.ink([(x, y), (x + s * 8, y - 9)], 1.8, taper=(0.1, 0.8))


def mouth_shapes(m):
    """Returns (top edge pts L->R, bottom edge pts R->L) in un-warped head coords."""
    if m == 'shout':
        top = [(-88, -198), (-50, -222), (0, -228), (50, -222), (90, -200)]
        bot = [(88, -190), (48, -176), (0, -170), (-48, -176), (-86, -190)]
    elif m == 'clench':
        top = [(-96, -200), (-50, -214), (0, -218), (50, -214), (98, -204)]
        bot = [(96, -186), (50, -176), (0, -173), (-50, -176), (-94, -186)]
    elif m == 'chuckle':
        top = [(-78, -194), (-30, -203), (20, -208), (70, -222), (92, -230)]
        bot = [(86, -214), (50, -184), (0, -176), (-40, -180), (-74, -190)]
    elif m == 'o':
        top = [(-46, -200), (-25, -224), (0, -230), (25, -224), (46, -200)]
        bot = [(46, -190), (25, -172), (0, -168), (-25, -172), (-46, -190)]
    else:
        return None
    return top, bot


def head(svg, ex, tag):
    ex = EXPR[ex]
    jaw = ex['jaw']
    W = lambda p: warp(p, jaw)

    # ---------- ears (behind)
    for s in (-1, 1):
        svg.seed(tag + 'ear%d' % s)
        E = W(ellipse(s * 262, -300, 32, 58, 18))
        P = svg.fill(E, SKIN if s < 0 else SKIN_D)
        svg.outline(P, 3.0, closed_pts=True)
        svg.fine([(s * 258, -335), (s * 272, -310), (s * 262, -272)], 1.8)

    # ---------- face mass
    svg.seed(tag + 'face')
    F = svg.fill(W(FACE), SKIN)
    svg.clip_begin(F)
    svg.seed(tag + 'faceshade')
    svg.poly(W([(55, -520), (420, -520), (420, 140), (150, 140), (120, -150)]), SKIN_D)
    # under-jowl and double chin shade
    svg.fill(W([(-240, 0), (-120, 20), (0, 28), (120, 20), (240, 0), (240, 80), (-240, 80)]), SKIN_D, 0.9)
    svg.seed(tag + 'facelight')
    for (cx, cy, rx, ry) in [(-85, -440, 62, 18), (-160, -292, 36, 16), (-210, -90, 18, 34), (-40, 14, 50, 12)]:
        svg.fill(W(ellipse(cx, cy, rx, ry, 16)), SKIN_L, jit=0.5)
    # stubble bristles on the jaw (skip the mouth)
    svg.seed(tag + 'stubble')
    jawreg = W([(-250, -230), (-120, -235), (-90, -150), (0, -140), (90, -150), (120, -235), (250, -230),
                (280, -60), (220, 30), (0, 50), (-220, 30), (-280, -60)])
    ms = mouth_shapes(ex['mouth'])
    mpoly = W(ms[0] + ms[1]) if ms else None
    r = svg.rng
    for p in scatter(svg, jawreg, 260):
        if mpoly is not None and inside(mpoly * [1.15, 1] + [0, 0], np.array([p]))[0]:
            continue
        if abs(p[0]) < 95 and MY - 30 < p[1] < MY + 40 + jaw * JD:
            continue
        a = math.pi / 2 + r.uniform(-0.5, 0.5) + p[0] / 600
        l = r.uniform(2.5, 5)
        svg.ink([p, p + [math.cos(a) * l, math.sin(a) * l]], 1.5, FINE, 0.7, taper=(0.1, 0.7), wob=0)
    svg.clip_end()

    # ---------- temple hair tufts (solid black, barbed)
    for s in (-1, 1):
        svg.seed(tag + 'tuft%d' % s)
        barbed(svg, [(s * 200, -470), (s * 236, -440), (s * 252, -395)],
               [(s * 205, -462), (s * 222, -420), (s * 232, -372)], INK, spikes=5, spike_len=-9)

    # ---------- structure lines: forehead, bags, folds, chin
    svg.seed(tag + 'wrinkles')
    for i, y in enumerate((-432, -412)):
        for s in (-1, 1):
            svg.fine([(s * 20, y + 4), (s * 70, y - 5 + i * 2), (s * 130, y + 2)], 1.6)
    for s in (-1, 1):
        cx = s * 68
        svg.fine([(cx - 24, -316), (cx, -304), (cx + 26, -318)], 1.6)
        svg.fine([(cx - 28, -300), (cx + s * 2, -287), (cx + 30, -303)], 1.5, op=0.6)
        svg.ink([(cx - 20, -322), (cx, -314), (cx + 22, -324)], 2.0, taper=(0.5, 0.5))
        svg.fine([(s * 112, -350), (s * 128, -344)], 1.3)
        svg.fine([(s * 112, -338), (s * 130, -334)], 1.3)
        svg.fine([(s * 114, -326), (s * 128, -320)], 1.3)
    svg.seed(tag + 'folds')
    corner = 92 if ex['mouth'] in ('shout', 'clench') else 82
    for s in (-1, 1):
        svg.ink(W([(s * 54, -262), (s * 92, -230), (s * (corner + 26), -175), (s * 122, -128)]), 3.4,
                taper=(0.2, 0.5))
        svg.ink(W([(s * 132, -118), (s * 172, -66), (s * 196, -10)]), 2.8, taper=(0.5, 0.5))
        svg.fine(W([(s * 200, -200), (s * 222, -150), (s * 228, -100)]), 1.6)
    svg.ink(W([(-150, 22), (-70, 38), (0, 42), (70, 38), (150, 22)]), 2.6, taper=(0.4, 0.4))
    svg.fine(W([(-60, -10), (0, -2), (60, -10)]), 1.5)
    # pores on cheeks
    svg.seed(tag + 'pores')
    dots(svg, W([(-220, -280), (-130, -280), (-130, -200), (-220, -190)]), 14, (0.9, 1.5))
    dots(svg, W([(130, -280), (220, -280), (220, -190), (130, -200)]), 14, (0.9, 1.5))

    # ---------- eyes and brows
    for s in (-1, 1):
        svg.seed(tag + 'eye%d' % s)
        mode = ex['eyes']
        sk = SKIN if s < 0 else SKIN_D
        lid = ex['lid'] + (0.08 if (ex['brow'] == 'smug' and s > 0) else 0)
        eye(svg, s * 68, -340, 24, 14, sk, SKIN_D, look=ex['look'], lid=lid, pupil=ex.get('pupil', 0.42),
            mode=mode, tilt=(0.18 * s if ex['brow'] == 'anger' else 0))
        svg.seed(tag + 'brow%d' % s)
        brow(svg, s, ex['brow'])
    if ex['brow'] == 'anger':
        svg.seed(tag + 'knit')
        svg.ink([(-8, -372), (-4, -350)], 2.2, taper=(0.4, 0.4))
        svg.ink([(8, -374), (5, -352)], 2.2, taper=(0.4, 0.4))

    # ---------- nose: bulbous ball with wings
    svg.seed(tag + 'nose')
    flare = 1.18 if ex['brow'] == 'anger' else 1.0
    svg.fine([(-14, -368), (-18, -320), (-28, -292)], 1.6)
    svg.ink([(14, -368), (18, -322), (26, -296)], 2.2, taper=(0.5, 0.3))
    for s in (-1, 1):
        Wg = svg.fill(ellipse(s * 40 * flare, -252, 22 * flare, 17, 14), SKIN if s < 0 else SKIN_D)
        svg.outline(Wg, 2.8, closed_pts=True, parts=2)
    svg.fill(ellipse(0, -224, 40, 8, 14), SKIN_D, 0.9)
    B = svg.fill(ellipse(0, -266, 36, 32, 22), SKIN)
    svg.clip_begin(B)
    svg.poly(np.array([(8, -320), (60, -320), (60, -220), (-14, -220)]), SKIN_D)
    svg.clip_end()
    svg.fill(ellipse(-12, -280, 11, 7, 10), SKIN_L, jit=0.3)
    svg.outline(B, 3.0, closed_pts=True)
    for s in (-1, 1):
        svg.poly(ellipse(s * 17 * flare, -238, 8 * flare, 4.5, 10, s * 0.3), INK, 0.95)
    dots(svg, ellipse(0, -266, 28, 24, 12), 10, (0.8, 1.3))

    # ---------- mouth
    svg.seed(tag + 'mouth')
    m = ex['mouth']
    if ms is None:
        if m == 'smirk':
            line = [(-78, -186), (-30, -194), (20, -196), (66, -212), (90, -226)]
            svg.fill([(-72, -186), (0, -194), (70, -206), (60, -180), (0, -160), (-60, -168)], SKIN_D, 0.6)
            svg.fill(ellipse(-8, -176, 28, 7, 12), SKIN_L, 0.9, jit=0.3)
            svg.ink(line, 3.6, taper=(0.3, 0.2))
            svg.fine([(84, -242), (100, -226), (96, -206)], 1.8)
            svg.fine([(-50, -158), (0, -150), (50, -160)], 1.6)
        else:  # flat
            svg.fill([(-72, -190), (0, -192), (72, -190), (60, -170), (0, -160), (-60, -170)], SKIN_D, 0.55)
            svg.ink([(-78, -192), (-20, -197), (30, -197), (80, -190)], 3.4, taper=(0.3, 0.3))
            svg.fine([(-45, -158), (0, -152), (45, -158)], 1.6)
    else:
        top, bot = ms
        O = W(top + bot)
        # lip rim (fleshy band around the opening)
        rim = svg.cut(O * [1.0, 1.0], jit=0.3)
        c = O.mean(0)
        svg.fill((O - c) * [1.12, 1.22] + c, SKIN_D, jit=0.6)
        Oc = svg.fill(O, '#3b0d0a', jit=0.3)
        svg.clip_begin(Oc)
        ty = W([(0, -170)])[0][1]
        if m in ('shout', 'o'):
            svg.fill(ellipse(0, ty + 6, 52, 22, 16), mix(RED, SKIN, 0.35), jit=0.4)
            svg.fine([(0, ty - 6), (0, ty + 10)], 1.6)
        if m in ('shout', 'clench', 'chuckle'):
            topy = min(p[1] for p in top)
            gum = mix(SKIN_D, RED, 0.45)
            svg.fill([(-110, topy - 12), (110, topy - 12), (110, topy + 10), (-110, topy + 10)], gum, smooth=False)
            if m == 'chuckle':
                teeth_row(svg, -66, 80, -207, 15, 8, True, gold=5, curve=-10)
            elif m == 'clench':
                teeth_row(svg, -84, 86, topy + 8, 19, 10, True, gold=3, curve=5)
                botY = W([(0, -174)])[0][1]
                teeth_row(svg, -82, 84, botY, 16, 10, False, curve=4)
            else:
                teeth_row(svg, -64, 64, topy + 6, 20, 8, True, gold=2, curve=8)
                botY = max(p[1] for p in W(bot))
                teeth_row(svg, -50, 52, botY - 4, 15, 7, False, curve=6)
        svg.clip_end()
        svg.outline(Oc, 3.4, closed_pts=True)
        lowlip = W(bot)
        svg.fine(lowlip + [0, 12], 1.8)

    # ---------- face outline last
    svg.seed(tag + 'faceline')
    svg.outline(F, 3.6, closed_pts=True)

    # ---------- cap (camelaucum)
    svg.seed(tag + 'cap')
    capP = [(-226, -452), (-230, -505), (-196, -600), (-126, -700), (-36, -764), (16, -776), (62, -748),
            (124, -660), (188, -566), (224, -490), (224, -452), (0, -438)]
    C = svg.fill(capP, CREAM)
    svg.clip_begin(C)
    svg.poly(np.array([(10, -800), (300, -800), (300, -420), (120, -420)]), shade(CREAM))
    for x in (-120, -40, 40, 120):
        svg.fine([(x * 1.1, -470), (x * 0.6, -600), (x * 0.15 + 10, -740)], 1.6, op=0.6)
    ticks(svg, C, 40, (3, 6), angle=-1.3, spread=0.3)
    svg.clip_end()
    svg.outline(C, 3.4, closed_pts=True)
    band = [(-228, -450), (-228, -496), (0, -486), (226, -494), (226, -450), (0, -436)]
    Bd = svg.fill(band, GOLD)
    svg.clip_begin(Bd)
    svg.poly(np.array([(60, -520), (300, -520), (300, -420), (95, -420)]), shade(GOLD, 0.35))
    svg.clip_end()
    svg.outline(Bd, 3.0, closed_pts=True)
    for i, x in enumerate((-165, -82, 0, 82, 165)):
        y = -466 + abs(x) * 0.02
        if i % 2 == 0:
            medallion(svg, x, y, 15, RED, GOLD, w=2.0)
        else:
            svg.fill(ellipse(x, y, 7, 10, 10), CREAM)
            svg.fine(ellipse(x, y, 7, 10, 10), 1.3)
    sparkle(svg, -6, -472, 13)
    K = svg.fill(ellipse(18, -782, 15, 14, 12), GOLD)
    svg.outline(K, 2.6, closed_pts=True, parts=2)


# -------------------------------------------------------------------- torso
def torso(svg):
    svg.seed('torso')
    chas = [(-120, -20), (-250, 18), (-348, 80), (-404, 190), (-432, 400), (-446, 720), (446, 720), (432, 400),
            (404, 190), (348, 80), (250, 18), (120, -20), (0, -6)]
    T = svg.fill(chas, RED)
    svg.clip_begin(T)
    svg.seed('torso-brocade')
    brocade(svg, chas, cell=58, color=mix(GOLD, RED, 0.25), fillc=None, op=0.9)
    svg.seed('torso-med')
    for (x, y) in [(-300, 300), (300, 300), (-330, 560), (330, 560)]:
        medallion(svg, x, y, 30, RED, GOLD)
    svg.poly(np.array([(70, -60), (500, -60), (500, 760), (250, 760)]), shade(RED, 0.5), 0.85)
    svg.clip_end()
    svg.outline(T, 3.4, closed_pts=True)
    # fold ticks in the robe
    svg.seed('torso-folds')
    for (x0, y0, x1, y1) in [(-380, 300, -400, 520), (-250, 360, -270, 640), (260, 380, 290, 650), (380, 300, 405, 540)]:
        svg.ink([(x0, y0), ((x0 + x1) / 2 + 6, (y0 + y1) / 2), (x1, y1)], 2.4, taper=(0.5, 0.4))
    # pallium: Y of white wool with black crosses
    svg.seed('pallium')
    yl = [(-300, 70), (-240, 70), (-20, 230), (30, 230), (35, 290), (-30, 290)]
    yr = [(300, 70), (240, 70), (20, 230), (-30, 230), (-35, 290), (30, 290)]
    st = [(-36, 250), (36, 250), (40, 720), (-40, 720)]
    for nm, shp in (('l', yl), ('r', yr), ('s', st)):
        svg.seed('pallium' + nm)
        Pp = svg.fill(shp, CREAM, smooth=False)
        svg.clip_begin(Pp)
        dash_rows(svg, shp, spacing=9, dash=6, gap=4, angle=0.6 if nm == 'l' else (-0.6 if nm == 'r' else 0), w=1.4)
        if nm == 'r':
            svg.poly(np.array([(0, 0), (400, 0), (400, 400), (0, 400)]), shade(CREAM), 0.9)
        if nm == 's':
            svg.poly(np.array([(8, 240), (60, 240), (60, 740), (20, 740)]), shade(CREAM), 0.9)
        svg.clip_end()
        svg.outline(Pp, 3.0, closed_pts=True)
    svg.seed('crosses')
    for (cx, cy) in [(-170, 150), (170, 150), (0, 420), (0, 600)]:
        svg.ink([(cx - 14, cy), (cx + 14, cy)], 5, taper=(0.15, 0.15))
        svg.ink([(cx, cy - 15), (cx, cy + 15)], 5, taper=(0.15, 0.15))
    for (cx, cy) in [(-170, 150), (0, 420)]:
        Pn = svg.fill(ellipse(cx + 18, cy - 16, 7, 7, 10), GOLD)
        svg.outline(Pn, 1.8, closed_pts=True, parts=2)
    sparkle(svg, -150, 135, 9)
    # amice collar
    svg.seed('amice')
    A = svg.fill([(-170, -32), (-80, -14), (0, -8), (80, -14), (170, -32), (178, 16), (0, 48), (-178, 16)], CREAM)
    svg.clip_begin(A)
    svg.poly(np.array([(40, -60), (220, -60), (220, 80), (70, 80)]), shade(CREAM))
    svg.clip_end()
    svg.outline(A, 3.0, closed_pts=True)


# -------------------------------------------------------------------- lectern (ambo)
def lectern(svg):
    svg.seed('ambo')
    front = [(-372, 636), (372, 636), (380, 1200), (-380, 1200)]
    Fr = svg.fill(front, COBALT, smooth=False)
    svg.clip_begin(Fr)
    svg.seed('ambo-cloth')
    for i, x in enumerate(np.arange(-300, 320, 120)):
        medallion(svg, x, 790 + (i % 2) * 120, 26, RED, GOLD)
        medallion(svg, x + 60, 1010 + (i % 2) * 40, 18, CREAM, GOLD)
    for x in np.arange(-340, 360, 60):
        svg.fine([(x, 660), (x + 6, 900), (x - 4, 1180)], 1.6, op=0.55)
    svg.poly(np.array([(150, 600), (420, 600), (420, 1220), (250, 1220)]), mix(COBALT, INK, 0.35), 0.8)
    svg.clip_end()
    svg.outline(Fr, 3.2, closed_pts=True)
    # gold fringe band
    svg.seed('ambo-fringe')
    fb = [(-376, 640), (376, 640), (378, 672), (-378, 672)]
    Fb = svg.fill(fb, GOLD, smooth=False)
    svg.clip_begin(Fb)
    for x in np.arange(-370, 380, 11):
        svg.fine([(x, 644), (x + 1, 670)], 1.4, op=0.8)
    svg.clip_end()
    svg.outline(Fb, 2.6, closed_pts=True)
    # stone ledge top
    svg.seed('ambo-ledge')
    led = [(-396, 598), (396, 598), (400, 640), (-400, 640)]
    L = svg.fill(led, CREAM, smooth=False)
    svg.clip_begin(L)
    svg.poly(np.array([(140, 580), (420, 580), (420, 660), (190, 660)]), shade(CREAM))
    crack(svg, (-250, 600), 1.1, 40, w=1.6)
    crack(svg, (120, 640), -1.3, 34, w=1.5)
    ticks(svg, led, 30, (3, 6), angle=0.0, spread=0.3)
    svg.clip_end()
    svg.outline(L, 3.2, closed_pts=True)


# -------------------------------------------------------------------- hands
def hand_flat(svg, ox, oy, tag, tap=False, k=1.5):
    """His right hand, lit, resting on the ledge, back of hand to camera, fisherman's ring."""
    H = lambda x, y: (ox + x * k, oy + y * k)
    svg.seed(tag + 'back')
    back = [H(-58, -22), H(-10, -34), H(50, -26), H(66, 6), H(58, 38), H(-54, 40), H(-66, 10)]
    Bk = svg.fill(back, SKIN)
    svg.clip_begin(Bk)
    svg.poly(np.array([H(30, -60), H(90, -60), H(90, 60), H(50, 60)]), SKIN_D)
    svg.fill(ellipse(*H(-20, -8), 22 * k, 9 * k, 12), SKIN_L, jit=0.4)
    svg.clip_end()
    svg.outline(Bk, 3.0, closed_pts=True)
    svg.seed(tag + 'thumb')
    finger(svg, H(52, 2), H(86, 44), 25 * k, SKIN, SKIN_D, shade=True, joints=1)
    specs = [(-46, 18, -54, 70, 18), (-20, 26, -22, 84, 21), (8, 28, 10, 88, 22), (34, 24, 40, 80 if not tap else 46, 21)]
    for i, (bx, by, tx, ty, wd) in enumerate(specs):
        svg.seed(tag + 'f%d' % i)
        if tap and i == 3:
            svg.fill(ellipse(*H(40, 74), 16 * k, 6 * k, 10), SKIN_D, 0.5)
        finger(svg, H(bx, by), H(tx, ty), wd * k, SKIN, SKIN_D, shade=(i == 3), joints=2)
        if i == 1:
            svg.seed(tag + 'ring')
            rx, ry = H(bx - 0.5, by + 20)
            R = svg.fill([(rx - 13 * k, ry - 6 * k), (rx + 13 * k, ry - 4 * k), (rx + 13 * k, ry + 6 * k),
                          (rx - 13 * k, ry + 5 * k)], GOLD, jit=0.3)
            svg.outline(R, 2.2, closed_pts=True, parts=2)
            S = svg.fill(ellipse(rx, ry - 2 * k, 13 * k, 10 * k, 14), GOLD, jit=0.3)
            svg.fill(ellipse(rx, ry - 2 * k, 8 * k, 6 * k, 12), shade(GOLD, 0.3), jit=0.2)
            svg.fine([(rx - 4 * k, ry - 3 * k), (rx, ry - 6 * k), (rx + 4 * k, ry - 2 * k)], 1.3)
            svg.outline(S, 2.2, closed_pts=True, parts=2)
    svg.seed(tag + 'knuck')
    for bx in (-44, -18, 10, 36):
        svg.fine([H(bx - 8, 14), H(bx, 8), H(bx + 8, 14)], 1.7)
        svg.fine([H(bx - 3, 2), H(bx + 2, -2)], 1.2, op=0.6)
    svg.fine([H(-30, -20), H(-20, -4), H(-12, 4)], 1.3, op=0.5)
    svg.fine([H(4, -22), H(10, -4)], 1.3, op=0.5)
    svg.ink([H(-56, 40), H(0, 44), H(56, 38)], 2.0, taper=(0.4, 0.4))


def fist(svg, cx, cy, s, tag, lit_left=True):
    """Fist seen from the front: four curled finger rolls, knuckles, wrapped thumb."""
    svg.seed(tag + 'block')
    blk = [(cx - 54 * s, cy - 36 * s), (cx + 50 * s, cy - 42 * s), (cx + 62 * s, cy + 10 * s),
           (cx + 50 * s, cy + 52 * s), (cx - 50 * s, cy + 56 * s), (cx - 64 * s, cy + 8 * s)]
    Bk = svg.fill(blk, SKIN_D)
    svg.outline(Bk, 3.0, closed_pts=True)
    for i in range(4):
        svg.seed(tag + 'roll%d' % i)
        x = cx + (-39 + i * 26) * s
        roll = ellipse(x, cy + 6 * s, 14 * s, 30 * s, 16)
        P = svg.fill(roll, SKIN_D if i > 0 or not lit_left else SKIN)
        svg.clip_begin(P)
        svg.fill(ellipse(x - 5 * s, cy - 8 * s, 6 * s, 12 * s, 10), SKIN_L if lit_left and i < 2 else SKIN, 0.85)
        svg.clip_end()
        svg.outline(P, 2.6, closed_pts=True, parts=2)
        # knuckle bump on top and crease ticks
        svg.fine([(x - 9 * s, cy - 26 * s), (x, cy - 33 * s), (x + 9 * s, cy - 26 * s)], 1.8)
        svg.fine([(x - 6 * s, cy + 2 * s), (x + 5 * s, cy)], 1.4)
        svg.fine([(x - 5 * s, cy + 8 * s), (x + 4 * s, cy + 7 * s)], 1.2, op=0.6)
        # curled fingertip with short nail peeking at the bottom
        svg.poly(ellipse(x, cy + 30 * s, 6 * s, 3.5 * s, 10), '#3a1610', 0.8)
    svg.seed(tag + 'thumb')
    th = [(cx - 62 * s, cy + 28 * s), (cx - 20 * s, cy + 30 * s), (cx + 18 * s, cy + 36 * s), (cx + 22 * s, cy + 52 * s),
          (cx - 10 * s, cy + 58 * s), (cx - 58 * s, cy + 54 * s)]
    T = svg.fill(th, SKIN if lit_left else SKIN_D)
    svg.outline(T, 2.8, closed_pts=True)
    svg.poly(ellipse(cx + 12 * s, cy + 44 * s, 6 * s, 5 * s, 10), '#3a1610', 0.85)
    svg.fine([(cx - 20 * s, cy + 36 * s), (cx - 16 * s, cy + 48 * s)], 1.4)


# -------------------------------------------------------------------- arms (pivot = shoulder)
def arm_a_down(svg, tap=False):
    """Screen-left arm (his right): gold sleeve to the ledge, flat lit hand with ring."""
    svg.seed('armA-sleeve')
    sl = [(-30, -40), (-80, 10), (-118, 160), (-126, 310), (-104, 400), (-30, 462), (40, 474), (120, 470),
          (130, 430), (70, 410), (24, 330), (20, 200), (50, 30)]
    S = svg.fill(sl, GOLD)
    svg.clip_begin(S)
    brocade(svg, sl, cell=44, color=mix(RED, GOLD, 0.2), op=0.85)
    svg.poly(np.array([(-20, 0), (100, 0), (160, 500), (60, 500)]), shade(GOLD, 0.3), 0.7)
    svg.clip_end()
    svg.outline(S, 3.2, closed_pts=True)
    svg.seed('armA-folds')
    svg.ink([(-90, 200), (-70, 300), (-40, 380)], 2.4, taper=(0.5, 0.5))
    svg.ink([(-10, 360), (30, 420)], 2.0, taper=(0.5, 0.5))
    # cream cuff
    svg.seed('armA-cuff')
    cf = [(-10, 448), (50, 440), (130, 446), (138, 486), (60, 492), (-6, 486)]
    C = svg.fill(cf, CREAM)
    svg.outline(C, 2.8, closed_pts=True)
    svg.fine([(10, 462), (70, 458), (124, 464)], 1.4)
    hand_flat(svg, 84, 520, 'armA-hand' + ('T' if tap else ''), tap=tap)


def arm_b_down(svg):
    """Screen-right arm (his left), in shade: sleeve to the ledge, loose fist."""
    svg.seed('armB-sleeve')
    sl = [(30, -40), (80, 10), (118, 160), (126, 310), (104, 400), (40, 450), (-30, 470), (-110, 466),
          (-118, 426), (-60, 404), (-24, 330), (-20, 200), (-50, 30)]
    S = svg.fill(sl, shade(GOLD, 0.3))
    svg.clip_begin(S)
    brocade(svg, sl, cell=44, color=mix(RED, GOLD, 0.2), op=0.85)
    svg.clip_end()
    svg.outline(S, 3.2, closed_pts=True)
    svg.seed('armB-folds')
    svg.ink([(90, 200), (70, 300), (40, 380)], 2.4, taper=(0.5, 0.5))
    svg.seed('armB-cuff')
    cf = [(10, 444), (-50, 438), (-124, 444), (-130, 482), (-56, 490), (6, 484)]
    C = svg.fill(cf, shade(CREAM))
    svg.outline(C, 2.8, closed_pts=True)
    fist(svg, -70, 528, 1.3, 'armB-fist', lit_left=False)


def arm_b_up(svg):
    """Screen-right arm raised: sleeve falls back to the elbow, bare forearm, fist up."""
    svg.seed('armBup-bell')
    bell = [(150, -150), (250, -120), (270, -10), (246, 110), (196, 140), (150, 60), (120, -40)]
    Bl = svg.fill(bell, shade(GOLD, 0.45))
    svg.clip_begin(Bl)
    brocade(svg, bell, cell=44, color=mix(RED, GOLD, 0.2), op=0.7)
    svg.clip_end()
    svg.outline(Bl, 3.2, closed_pts=True)
    svg.fine([(210, -60), (226, 60)], 1.8)
    svg.fine([(176, -20), (186, 90)], 1.6)
    svg.seed('armBup-sleeve')
    sl = [(-60, -10), (-10, -70), (70, -110), (150, -190), (232, -170), (262, -120), (220, -60), (120, 10),
          (40, 60), (-40, 70)]
    S = svg.fill(sl, shade(GOLD, 0.3))
    svg.clip_begin(S)
    brocade(svg, sl, cell=44, color=mix(RED, GOLD, 0.2), op=0.85)
    svg.clip_end()
    svg.outline(S, 3.2, closed_pts=True)
    svg.ink([(40, -40), (110, -90), (170, -130)], 2.4, taper=(0.5, 0.5))
    svg.seed('armBup-fore')
    fo = [(150, -190), (240, -176), (222, -300), (176, -420), (100, -430), (118, -300)]
    Fo = svg.fill(fo, SKIN_D)
    svg.clip_begin(Fo)
    svg.poly(np.array([(80, -440), (140, -440), (180, -170), (140, -170)]), SKIN, 0.9)
    ticks(svg, fo, 40, (4, 7), angle=-1.7, spread=0.4, w=1.6, color=INK, op=0.6)
    svg.clip_end()
    svg.outline(Fo, 3.2, closed_pts=True)
    svg.seed('armBup-cuff')
    cf = [(140, -176), (190, -216), (250, -200), (262, -168), (200, -160), (150, -150)]
    C = svg.fill(cf, shade(CREAM))
    svg.outline(C, 2.8, closed_pts=True)
    svg.fine([(160, -180), (200, -190), (244, -184)], 1.4)
    fist(svg, 136, -480, 1.55, 'armBup-fist', lit_left=True)


# -------------------------------------------------------------------- build all parts
PART_BOX = {
    'torso': (-470, -60, 940, 800),
    'head': (-330, -800, 660, 1040),
    'lectern': (-420, 560, 840, 680),
    'armA': (-150, -60, 340, 720),
    'armB': (-220, -60, 340, 720),
    'armBup': (-90, -600, 400, 760),
}
PIVOTS = {  # where each part's local (0,0) sits in torso space
    'torso': (0, 0), 'head': (0, 0), 'lectern': (0, 0), 'armA': (-300, 110), 'armB': (300, 110), 'armBup': (300, 110),
}


def build(outdir, ls_list=(1.0, 0.62)):
    import os
    os.makedirs(outdir, exist_ok=True)
    parts = {}
    for ls in ls_list:
        key = 'n' if ls == 1.0 else 'c'

        def mk(name, fn, *a):
            s = Svg(*PART_BOX[name.split(':')[0]], scale=2.0, ls=ls)
            fn(s, *a)
            parts[(name, key)] = s.render(os.path.join(outdir, '%s_%s.png' % (name.replace(':', '_'), key)))

        mk('torso', torso)
        mk('lectern', lectern)
        mk('armA', arm_a_down)
        mk('armA:tap', arm_a_down, True)
        mk('armB', arm_b_down)
        mk('armBup', arm_b_up)
        for e in EXPR:
            mk('head:' + e, head, e, 'h')
    return parts
