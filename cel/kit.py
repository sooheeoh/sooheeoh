"""Hand-inked cel kit: variable-width ink, hand-cut fills, textures, eyes, teeth, hands.

Every line is a filled polygon (never SVG stroke). Every part reseeds its own RNG
by name so it redraws identically on every render.
"""
import math, os, random, subprocess, zlib
import numpy as np
from PIL import Image

INK = '#170b08'
FINE = '#4d140a'


# ---------------------------------------------------------------- colour utils
def hx(c):
    c = c.lstrip('#')
    return np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], float)


def mix(a, b, t):
    v = hx(a) * (1 - t) + hx(b) * t
    return '#%02x%02x%02x' % tuple(int(round(x)) for x in v)


# ---------------------------------------------------------------- geometry
def catmull(pts, closed=False, step=3.0):
    P = np.asarray(pts, float)
    if len(P) < 2:
        return P
    if len(P) == 2 and not closed:
        P = np.array([P[0], (P[0] + P[1]) / 2, P[1]])
    if closed:
        Q = np.vstack([P[-1], P, P[0], P[1]])
    else:
        Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(Q) - 2):
        p0, p1, p2, p3 = Q[i - 1], Q[i], Q[i + 1], Q[i + 2]
        m = max(2, int(np.linalg.norm(p2 - p1) / step))
        t = np.linspace(0, 1, m, endpoint=False)[:, None]
        t2, t3 = t * t, t * t * t
        out.append(0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                          + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    if not closed:
        out.append(Q[-2][None])
    return np.vstack(out)


def resample(P, spacing, closed=False):
    P = np.asarray(P, float)
    if closed:
        P = np.vstack([P, P[:1]])
    d = np.hypot(*np.diff(P, axis=0).T)
    s = np.concatenate([[0], np.cumsum(d)])
    L = s[-1]
    n = max(3, int(L / spacing) + 1)
    su = np.linspace(0, L, n, endpoint=not closed)
    return np.stack([np.interp(su, s, P[:, 0]), np.interp(su, s, P[:, 1])], 1), L


def normals(P, closed=False):
    if closed:
        t = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    else:
        t = np.gradient(P, axis=0)
    l = np.hypot(t[:, 0], t[:, 1]) + 1e-9
    return np.stack([-t[:, 1] / l, t[:, 0] / l], 1)


def snoise(n, rng, corr):
    """Smooth noise in [-1,1], correlation ~corr samples (cosine interpolated)."""
    k = int(n / max(corr, 1)) + 3
    c = np.array([rng.uniform(-1, 1) for _ in range(k)])
    x = np.linspace(0, k - 2.0001, n)
    i = x.astype(int)
    f = x - i
    f = (1 - np.cos(f * math.pi)) / 2
    return c[i] * (1 - f) + c[i + 1] * f


def inside(poly, pts):
    poly = np.asarray(poly)
    x, y = pts[:, 0], pts[:, 1]
    res = np.zeros(len(pts), bool)
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        c = ((yi > y) != (yj > y)) & (x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi)
        res ^= c
        j = i
    return res


def ellipse(cx, cy, rx, ry, n=24, rot=0.0):
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    x, y = rx * np.cos(a), ry * np.sin(a)
    cr, sr = math.cos(rot), math.sin(rot)
    return np.stack([cx + x * cr - y * sr, cy + x * sr + y * cr], 1)


def path_d(poly):
    return 'M' + 'L'.join('%.1f,%.1f' % (p[0], p[1]) for p in poly) + 'Z'


# ---------------------------------------------------------------- the ink pen
def stroke_poly(pts, w, rng, taper=(0.35, 0.35), press=0.3, wob=0.6, smooth=True):
    P = catmull(pts) if smooth else np.asarray(pts, float)
    P, L = resample(P, 1.5)
    if L < 0.5:
        return None
    n = len(P)
    N = normals(P)
    P = P + N * (snoise(n, rng, max(4, 25)) * wob)[:, None]
    s = np.linspace(0, L, n)
    tl0 = max(min(taper[0] * L, 9 * w), 1e-3)
    tl1 = max(min(taper[1] * L, 9 * w), 1e-3)
    a = np.clip(s / tl0, 0, 1) if taper[0] > 0 else np.ones(n)
    b = np.clip((L - s) / tl1, 0, 1) if taper[1] > 0 else np.ones(n)
    env = np.minimum(np.sin(a * math.pi / 2) ** 0.7, np.sin(b * math.pi / 2) ** 0.7)
    width = w * env * (1 + press * snoise(n, rng, max(6, n / 3)))
    left = P + N * (width / 2)[:, None]
    right = P - N * (width / 2)[:, None]
    return np.vstack([left, right[::-1]])


class Svg:
    """Collects filled-polygon art for one part; renders with rsvg-convert at 2x."""

    def __init__(self, x0, y0, w, h, scale=2.0, ls=1.0):
        self.box = (x0, y0, w, h)
        self.scale = scale
        self.ls = ls
        self.els, self.defs, self.stack = [], [], []
        self.nclip = 0
        self.rng = random.Random(1)

    # -- seeding: call at the start of every body part
    def seed(self, name):
        self.rng = random.Random(zlib.crc32(name.encode()))
        return self.rng

    # -- primitives
    def poly(self, poly, color, op=1.0):
        if poly is None or len(poly) < 3:
            return
        o = '' if op >= 1 else ' fill-opacity="%.2f"' % op
        self.els.append('<path d="%s" fill="%s"%s/>' % (path_d(poly), color, o))

    def cut(self, pts, jit=0.9, smooth=True):
        """Hand-cut closed outline: smoothed, resampled, edge-jittered."""
        P = catmull(pts, closed=True) if smooth else np.asarray(pts, float)
        P, _ = resample(P, 4.0, closed=True)
        N = normals(P, closed=True)
        return P + N * (snoise(len(P), self.rng, 5) * jit)[:, None]

    def fill(self, pts, color, op=1.0, jit=0.9, smooth=True):
        P = self.cut(pts, jit, smooth)
        self.poly(P, color, op)
        return P

    def ink(self, pts, w=3.2, color=INK, op=1.0, taper=(0.35, 0.35), press=0.3, wob=0.6, smooth=True):
        p = stroke_poly(pts, w * self.ls, self.rng, taper, press, wob * min(1, self.ls + 0.3), smooth)
        self.poly(p, color, op)

    def fine(self, pts, w=1.5, op=0.72, **kw):
        self.ink(pts, w, FINE, op, **kw)

    def outline(self, pts, w=3.2, color=INK, closed_pts=False, parts=None, op=1.0):
        """Ink around a closed shape in 2-3 overlapping tapered strokes."""
        P = pts if closed_pts else catmull(pts, closed=True)
        P, L = resample(P, 2.0, closed=True)
        n = len(P)
        k = parts or self.rng.choice([2, 3, 3])
        start = self.rng.randrange(n)
        for i in range(k):
            a = start + int(i * n / k) - int(0.04 * n)
            b = start + int((i + 1) * n / k) + int(0.04 * n)
            idx = np.arange(a, b) % n
            self.ink(P[idx], w, color, op, taper=(0.12, 0.12), smooth=False)

    def shape(self, pts, color, w=3.2, jit=0.9, op=1.0):
        P = self.fill(pts, color, op, jit)
        self.outline(P, w, closed_pts=True)
        return P

    # -- clipping
    def clip_begin(self, poly):
        self.stack.append((len(self.els), poly))

    def clip_end(self):
        i, poly = self.stack.pop()
        inner = self.els[i:]
        del self.els[i:]
        self.nclip += 1
        cid = 'c%d' % self.nclip
        self.defs.append('<clipPath id="%s"><path d="%s"/></clipPath>' % (cid, path_d(poly)))
        self.els.append('<g clip-path="url(#%s)">%s</g>' % (cid, ''.join(inner)))

    # -- output
    def svg_text(self):
        x0, y0, w, h = self.box
        return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="%g %g %g %g" width="%d" height="%d">'
                '<defs>%s</defs>%s</svg>' % (x0, y0, w, h, int(w * self.scale), int(h * self.scale),
                                              ''.join(self.defs), ''.join(self.els)))

    def render(self, path):
        svgp = path[:-4] + '.svg'
        with open(svgp, 'w') as f:
            f.write(self.svg_text())
        subprocess.run(['rsvg-convert', '-o', path, svgp], check=True)
        os.remove(svgp)
        return Part(Image.open(path).convert('RGBA'), self.box[0], self.box[1], self.scale)


class Part:
    """A rendered layer: image + mapping from pixels back to local coordinates."""

    def __init__(self, img, x0, y0, scale):
        self.img, self.x0, self.y0, self.scale = img, x0, y0, scale

    def pix_to_local(self):
        s = 1 / self.scale
        return np.array([[s, 0, self.x0], [0, s, self.y0], [0, 0, 1.0]])


# ---------------------------------------------------------------- textures
def scatter(svg, region, n, margin=0.0):
    r = svg.rng
    R = np.asarray(region)
    x0, y0 = R.min(0)
    x1, y1 = R.max(0)
    pts = np.array([[r.uniform(x0, x1), r.uniform(y0, y1)] for _ in range(n * 3)])
    pts = pts[inside(R, pts)]
    return pts[:n]


def ticks(svg, region, n, length=(4, 8), angle=None, spread=0.6, w=1.6, color=FINE, op=0.75):
    r = svg.rng
    for p in scatter(svg, region, n):
        a = (angle if angle is not None else r.uniform(0, math.pi)) + r.uniform(-spread, spread)
        l = r.uniform(*length)
        d = np.array([math.cos(a), math.sin(a)]) * l / 2
        svg.ink([p - d, p + d * 0.1, p + d], w, color, op, taper=(0.5, 0.5), wob=0.2)


def dots(svg, region, n, rad=(0.8, 1.6), color=FINE, op=0.8):
    r = svg.rng
    for p in scatter(svg, region, n):
        rr = r.uniform(*rad) * svg.ls
        svg.poly(ellipse(p[0], p[1], rr, rr * r.uniform(0.7, 1.0), 7, r.uniform(0, 3)), color, op)


def dash_rows(svg, region, spacing=9, dash=6, gap=4, angle=0.0, w=1.5, color=FINE, op=0.7, curve=0.0):
    """Rows of short dashes: wool, knit, fur."""
    r = svg.rng
    R = np.asarray(region)
    c = R.mean(0)
    rad = np.hypot(*(R - c).T).max()
    ca, sa = math.cos(angle), math.sin(angle)
    row = 0
    for v in np.arange(-rad, rad, spacing):
        row += 1
        u = -rad + (row % 2) * (dash + gap) / 2
        while u < rad:
            l = dash * r.uniform(0.7, 1.15)
            bend = curve * math.sin(u / 40.0) * 3
            a = np.array([u, v + bend])
            b = np.array([u + l, v + bend + r.uniform(-1, 1)])
            pa = c + [a[0] * ca - a[1] * sa, a[0] * sa + a[1] * ca]
            pb = c + [b[0] * ca - b[1] * sa, b[0] * sa + b[1] * ca]
            if inside(R, np.array([pa, pb])).all():
                svg.ink([pa, (pa + pb) / 2, pb], w, color, op, taper=(0.5, 0.5), wob=0.2)
            u += l + gap * r.uniform(0.7, 1.3)


def crack(svg, start, angle, length, depth=0, w=2.0, color=INK):
    r = svg.rng
    pts = [np.array(start, float)]
    a = angle
    seg = length / 6
    for i in range(6):
        a += r.uniform(-0.6, 0.6)
        pts.append(pts[-1] + [math.cos(a) * seg, math.sin(a) * seg])
        if depth < 2 and r.random() < 0.3:
            crack(svg, pts[-1], a + r.choice([-1, 1]) * r.uniform(0.5, 1.1), length * 0.45, depth + 1, w * 0.7, color)
    svg.ink(pts, w * (1 - depth * 0.25), color, 0.9, taper=(0.05, 0.6), smooth=False, wob=0.3)


def masonry(svg, x0, y0, x1, y1, course=60, stone=(80, 150), w=2.2, color=INK, op=0.8, clip=None):
    """Broken course lines and offset joints."""
    r = svg.rng
    y = y0 + course
    while y < y1:
        x = x0
        while x < x1:
            l = r.uniform(*stone)
            if r.random() < 0.82:  # broken course line
                svg.ink([[x + 3, y + r.uniform(-1.5, 1.5)], [x + l * 0.5, y + r.uniform(-2, 2)],
                         [x + l - 4, y + r.uniform(-1.5, 1.5)]], w, color, op, taper=(0.2, 0.2))
            if r.random() < 0.9 and x + l < x1:  # joint
                svg.ink([[x + l, y], [x + l + r.uniform(-2, 2), y - course + 4]], w * 0.9, color, op,
                        taper=(0.3, 0.3))
            x += l
        y += course


def scroll(svg, cx, cy, rad, flip=1, w=1.8, color=FINE, op=0.85, turns=1.5):
    t = np.linspace(0, turns * 2 * math.pi, 40)
    rr = rad * (1 - t / (turns * 2 * math.pi) * 0.85)
    pts = np.stack([cx + flip * rr * np.cos(t), cy + rr * np.sin(t)], 1)
    tail = np.array([[cx + flip * rad, cy], [cx + flip * rad * 1.6, cy + rad * 0.8], [cx + flip * rad * 2.4, cy + rad * 0.6]])
    svg.ink(np.vstack([pts[::-1], tail]), w, color, op, taper=(0.6, 0.4))


def brocade(svg, region, cell=46, color=FINE, fillc=None, op=0.8):
    """Paired brocade scrolls with a leaf dot, on a staggered grid inside region."""
    R = np.asarray(region)
    x0, y0 = R.min(0)
    x1, y1 = R.max(0)
    row = 0
    for y in np.arange(y0, y1, cell):
        row += 1
        for x in np.arange(x0 + (row % 2) * cell / 2, x1, cell):
            if inside(R, np.array([[x, y], [x - cell * .3, y], [x + cell * .3, y]])).all():
                if fillc:
                    svg.poly(ellipse(x, y - cell * 0.05, cell * 0.12, cell * 0.2, 10), fillc, 0.95)
                scroll(svg, x - cell * 0.15, y, cell * 0.14, -1, color=color, op=op)
                scroll(svg, x + cell * 0.15, y, cell * 0.14, 1, color=color, op=op)


def medallion(svg, cx, cy, rad, fillc, ringc, w=1.8):
    svg.fill(ellipse(cx, cy, rad, rad, 20), ringc, jit=0.4)
    svg.fill(ellipse(cx, cy, rad * 0.68, rad * 0.68, 18), fillc, jit=0.3)
    for k in range(8):
        a = k * math.pi / 4
        svg.poly(ellipse(cx + math.cos(a) * rad * 0.84, cy + math.sin(a) * rad * 0.84, rad * 0.09, rad * 0.09, 6), FINE, 0.8)
    svg.outline(ellipse(cx, cy, rad, rad, 20), w, parts=2)
    svg.fine(ellipse(cx, cy, rad * 0.68, rad * 0.68, 18)[list(range(18)) + [0]], 1.3)


def sparkle(svg, cx, cy, rad, color='#fff7e0'):
    pts = []
    for k in range(8):
        a = k * math.pi / 4 - math.pi / 2
        rr = rad if k % 2 == 0 else rad * 0.22
        pts.append([cx + math.cos(a) * rr, cy + math.sin(a) * rr])
    svg.poly(np.array(pts), color, 1.0)


def barbed(svg, pts_top, pts_bot, color=INK, spikes=9, spike_len=6):
    """Solid hair mass (brow, moustache) whose bottom edge breaks into barbs."""
    r = svg.rng
    top = catmull(pts_top)
    bot = catmull(pts_bot)
    bot, _ = resample(bot, 2)
    N = normals(bot)
    out = []
    n = len(bot)
    for i in range(n):
        ph = (i / n) * spikes
        f = abs((ph % 1) - 0.5) * 2  # triangle wave
        out.append(bot[i] + N[i] * (1 - f) * spike_len * r.uniform(0.6, 1.2) * -1)
    poly = np.vstack([top, np.array(out)[::-1]])
    svg.poly(poly, color)
    return poly


# ---------------------------------------------------------------- features
def eye(svg, cx, cy, rx, ry, skin, skin_dark, look=(0, 0), lid=0.35, pupil=0.42,
        white='#cdbfe8', mode='open', tilt=0.0, w=3.0):
    """Small hooded eye: lilac white, pupil, skin lid, thick lash line, crease."""
    if mode == 'closed':
        lidp = np.array([[cx - rx * 1.15, cy - ry * 0.2], [cx - rx * 0.4, cy - ry * 1.0], [cx + rx * 0.5, cy - ry * 1.0],
                         [cx + rx * 1.15, cy - ry * 0.1], [cx + rx * 0.6, cy + ry * 0.55], [cx - rx * 0.6, cy + ry * 0.55]])
        svg.fill(lidp, skin, jit=0.3)
        svg.ink([[cx - rx * 1.15, cy + ry * 0.1], [cx, cy + ry * 0.6], [cx + rx * 1.15, cy + ry * 0.1]], w * 1.5,
                taper=(0.25, 0.15))
        svg.fine([[cx - rx, cy - ry * 0.8], [cx, cy - ry * 1.2], [cx + rx, cy - ry * 0.75]], 1.4)
        return
    if mode == 'shock':
        rx, ry = rx * 1.55, ry * 2.1
        lid = 0.0
        pupil = 0.05
    E = ellipse(cx, cy, rx, ry, 26, tilt)
    Ew = svg.fill(E, white, jit=0.3)
    svg.clip_begin(Ew)
    pr = ry * pupil * 2.2
    svg.poly(ellipse(cx + look[0] * rx * 0.5, cy + look[1] * ry * 0.4 + ry * 0.1, pr, pr * 1.05, 14), INK)
    if lid > 0:
        ly = cy - ry + 2 * ry * lid
        svg.poly(np.array([[cx - rx * 1.4, cy - ry * 2], [cx + rx * 1.4, cy - ry * 2],
                           [cx + rx * 1.4, ly - tilt * rx], [cx, ly + ry * 0.12], [cx - rx * 1.4, ly + tilt * rx]]), skin)
    svg.poly(np.array([[cx - rx * 1.4, cy + ry * 0.75], [cx + rx * 1.4, cy + ry * 0.75], [cx + rx * 1.4, cy + ry * 2],
                       [cx - rx * 1.4, cy + ry * 2]]), skin_dark, 0.35)
    svg.clip_end()
    ly = cy - ry + 2 * ry * lid
    # lash line: thick, along the lid edge, heavier toward the outer corner
    svg.ink([[cx - rx * 1.1, cy + ry * 0.05], [cx - rx * 0.5, ly - ry * 0.05 + tilt * rx * .5],
             [cx + rx * 0.4, ly - ry * 0.05], [cx + rx * 1.15, cy - ry * 0.05 - tilt * rx]], w * 1.6,
            taper=(0.2, 0.08), press=0.25)
    # lower lid
    svg.fine([[cx - rx * 0.9, cy + ry * 0.55], [cx, cy + ry * 1.05], [cx + rx * 0.95, cy + ry * 0.5]], 1.5)
    # crease of the hooded lid
    svg.ink([[cx - rx * 1.0, ly - ry * 0.75], [cx, ly - ry * 1.15], [cx + rx * 1.2, ly - ry * 0.65]], w * 0.6,
            taper=(0.4, 0.4))


def teeth_row(svg, x0, x1, y, h, n, upper=True, gold=None, curve=6.0, cream='#f6ead0', goldc='#e2a93b'):
    """Individual teeth, each its own outlined slab, along a gentle arch."""
    r = svg.rng
    xs = np.linspace(x0, x1, n + 1)
    for i in range(n):
        a, b = xs[i], xs[i + 1]
        mid = (a + b) / 2
        t = (mid - (x0 + x1) / 2) / ((x1 - x0) / 2 + 1e-6)
        dy = curve * t * t
        hh = h * (1 - 0.25 * abs(t)) * r.uniform(0.9, 1.08)
        sgn = 1 if upper else -1
        yb = y + (dy if upper else -dy)
        tip = yb + sgn * hh
        pts = [[a + 0.6, yb], [b - 0.6, yb], [b - 0.8, tip - sgn * hh * 0.25], [mid + (b - a) * 0.25, tip],
               [mid - (b - a) * 0.25, tip], [a + 0.8, tip - sgn * hh * 0.25]]
        col = goldc if gold is not None and i == gold else cream
        P = svg.fill(pts, col, jit=0.25, smooth=False)
        svg.fine(np.array(pts[1:5]), 1.3, op=0.9)
        if col == goldc:
            sparkle(svg, mid, yb + sgn * hh * 0.45, hh * 0.35)


def finger(svg, base, tip, width, skin, skin_dark, nail='#3a1610', shade=False, joints=2, w=2.6):
    """Padded finger: rounded segments, crease ticks, short nail inside the tip."""
    base, tip = np.array(base, float), np.array(tip, float)
    d = tip - base
    L = np.linalg.norm(d)
    u = d / L
    nrm = np.array([-u[1], u[0]])
    pts = []
    segs = joints + 1
    # left edge with pad bulges, round tip, right edge back
    for side in (1, -1):
        edge = []
        for k in range(segs * 4 + 1):
            t = k / (segs * 4)
            bulge = 0.12 * math.sin(math.pi * ((t * segs) % 1)) * width
            wd = width / 2 * (1 - 0.18 * t) + bulge
            edge.append(base + d * t * 0.92 + nrm * wd * side)
        pts.append(edge if side == 1 else edge[::-1])
    tipc = base + d * 0.92
    arc = [tipc + nrm * math.cos(a) * width * 0.41 + u * math.sin(a) * width * 0.5
           for a in np.linspace(0.0, math.pi, 9)]
    outline = np.array(pts[0] + arc + pts[1])
    P = svg.fill(outline, skin_dark if shade else skin, jit=0.4)
    svg.outline(P, w, closed_pts=True, parts=2)
    # nail: short, dark, stops before the fingertip
    nc = base + d * 0.86
    svg.poly(ellipse(nc[0], nc[1], width * 0.26, L * 0.09, 12, math.atan2(u[1], u[0]) + math.pi / 2), nail, 0.85)
    # crease ticks at each joint
    for j in range(1, segs):
        c = base + d * (j / segs) * 0.92
        svg.fine([c - nrm * width * 0.3, c + u * 1.2, c + nrm * width * 0.25], 1.5, op=0.85)
        svg.fine([c - nrm * width * 0.15 + u * 3, c + nrm * width * 0.1 + u * 4], 1.2, op=0.7)
    return P
