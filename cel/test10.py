"""10-second test scene: Pope Stephen VI, night basilica, smug -> anger, captions on (no voice)."""
import json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import kit
import stephen as ST
import basilica as BS
from finish import Finisher, burn_caption, W, H

ROOT = os.path.dirname(os.path.abspath(__file__))
SP = os.environ.get('CEL_CACHE', '/tmp/cel_cache')
OUT = os.path.join(ROOT, '..', 'out')
FPS = 30
DUR = 10.0
NF = int(DUR * FPS)

# ------------------------------------------------------------------ assets (built once, cached)


def load_assets():
    meta_p = os.path.join(SP, 'meta.json')
    if not os.path.exists(meta_p):
        parts = ST.build(os.path.join(SP, 'rig'))
        layers = BS.build(os.path.join(SP, 'set'))
        meta = {}
        for (name, key), p in parts.items():
            meta['rig|%s|%s' % (name, key)] = [os.path.join(SP, 'rig', '%s_%s.png' % (name.replace(':', '_'), key)), p.x0, p.y0, p.scale]
        for name, p in layers.items():
            fn = {'back': 'set_back', 'mid': 'set_mid', 'fore': 'set_fore', 'lamp': 'lamp'}.get(name, name)
            meta['set|%s' % name] = [os.path.join(SP, 'set', fn + '.png'), p.x0, p.y0, p.scale]
        json.dump(meta, open(meta_p, 'w'))
    meta = json.load(open(meta_p))
    A = {}
    for k, (path, x0, y0, sc) in meta.items():
        A[k] = Mip(Image.open(path).convert('RGBA'), x0, y0, sc)
    return A


class Mip:
    def __init__(self, img, x0, y0, scale):
        self.levels = [img]
        self.x0, self.y0, self.scale = x0, y0, scale

    def level(self, zoom):
        L = max(0, int(math.floor(math.log2(max(self.scale / max(zoom, 1e-3), 1.0)))))
        while len(self.levels) <= L:
            im = self.levels[-1]
            self.levels.append(im.resize((max(1, im.width // 2), max(1, im.height // 2)), Image.LANCZOS))
        s = self.scale / (2 ** L)
        p2l = np.array([[1 / s, 0, self.x0], [0, 1 / s, self.y0], [0, 0, 1.0]])
        return self.levels[L], p2l


# ------------------------------------------------------------------ matrices
def Tm(x, y):
    return np.array([[1, 0, x], [0, 1, y], [0, 0, 1.0]])


def Rm(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def Sm(sx, sy=None):
    return np.array([[sx, 0, 0], [0, sx if sy is None else sy, 0], [0, 0, 1.0]])


def blit(canvas, mip, M, zoom):
    """Draw a layer onto canvas with local->output affine M (one transform, straight to output size)."""
    img, p2l = mip.level(zoom)
    A = M @ p2l
    w, h = img.size
    corners = A @ np.array([[0, w, w, 0], [0, 0, h, h], [1, 1, 1, 1.0]])
    bx0, by0 = int(max(0, math.floor(corners[0].min()))), int(max(0, math.floor(corners[1].min())))
    bx1, by1 = int(min(canvas.width, math.ceil(corners[0].max()))), int(min(canvas.height, math.ceil(corners[1].max())))
    if bx1 <= bx0 or by1 <= by0:
        return
    inv = np.linalg.inv(A) @ Tm(bx0, by0)
    t = img.transform((bx1 - bx0, by1 - by0), Image.AFFINE, tuple(inv[:2].ravel()), Image.BICUBIC)
    canvas.alpha_composite(t, (bx0, by0))


# ------------------------------------------------------------------ timing helpers
def ease_out_back(x, k=1.5):
    x = min(max(x, 0), 1) - 1
    return 1 + (k + 1) * x ** 3 + k * x ** 2


def spring(dt, amp=1.0, freq=3.2, damp=7.0):
    """Overshoot term after a one-frame snap: starts at +amp, rings and settles to 0."""
    if dt < 0:
        return 0.0
    return amp * math.exp(-damp * dt) * math.cos(2 * math.pi * freq * dt)


def noise1(t, seed, rate=1.0):
    return (math.sin(t * 2.1 * rate + seed) * 0.5 + math.sin(t * 3.7 * rate + seed * 1.7) * 0.3
            + math.sin(t * 7.3 * rate + seed * 2.3) * 0.2)


# ------------------------------------------------------------------ script: captions, expressions, shots
CAPTIONS = [(0.00, 'ROME, 897.'), (1.10, 'POPE STEPHEN'), (2.20, 'HAS A GUEST.'), (3.30, 'HIS RIVAL.'),
            (4.40, 'NINE MONTHS'), (5.50, 'DEAD.'), (6.60, 'AND TODAY'), (7.70, "HE'S ON"), (8.60, 'TRIAL!')]

EXPRS = [(0.00, 'smug'), (0.75, 'smug_blink'), (0.88, 'smug'), (1.40, 'smug_chuckle'), (1.78, 'smug'),
         (2.30, 'smug_chuckle'), (2.75, 'smug'), (3.20, 'smug_blink'), (3.33, 'smug'), (3.80, 'smug_chuckle'),
         (4.20, 'smug'), (5.00, 'smug_blink'), (5.13, 'smug'), (6.72, 'anger_shout'), (7.20, 'anger_teeth'),
         (7.62, 'anger_shout'), (8.08, 'anger_teeth'), (8.42, 'anger_blink'), (8.52, 'anger_teeth'),
         (8.62, 'anger_shout'), (9.30, 'anger_teeth'), (9.62, 'anger_shout')]
ANGER_T = 6.72
PUNCH_T = 8.62

CHAR_POS = (900.0, 1480.0)
REF = np.array([900.0, 1480.0])

# shot: (start, end, framing_from, framing_to) framing = (cx, cy, zoom)
SHOTS = [
    (0.0, 2.2, (890, 1500, 0.74), (915, 1450, 0.81), 'wide'),
    (2.2, 4.4, (895, 1165, 1.52), (925, 1150, 1.64), 'closeup'),
    (4.4, 6.6, (650, 2150, 2.45), (705, 2160, 2.62), 'insert'),
    (6.6, 8.6, (935, 1335, 0.98), (930, 1310, 1.04), 'reaction'),
    (8.6, 10.0, (985, 1265, 1.24), (990, 1250, 1.31), 'punch'),
]
TRANS = 0.30  # camera travel between framings (fast eased move with overshoot, no hard cut)


def at(table, t):
    v = table[0][1]
    for ts, val in table:
        if t >= ts:
            v = val
    return v


def since(table, t):
    s = table[0][0]
    for ts, _ in table:
        if t >= ts:
            s = ts
    return t - s


def clamp_cam(cx, cy, z):
    hw, hh = W / 2 / z, H / 2 / z
    return min(max(cx, hw), BS.WW - hw), min(max(cy, hh), BS.WH - hh), z


def camera(t):
    for i, (a, b, f0, f1, _) in enumerate(SHOTS):
        if a <= t < b or i == len(SHOTS) - 1:
            u = (t - a) / (b - a)
            u = u * u * (3 - 2 * u) * 0.4 + u * 0.6
            cur = np.array(f0) + (np.array(f1) - np.array(f0)) * u
            if i > 0 and t - a < TRANS:
                prev = np.array(SHOTS[i - 1][3])
                e = ease_out_back((t - a) / TRANS, 1.2)
                cur = prev + (cur - prev) * e
            cx, cy, z = cur
            # breathing drift so the camera is never still
            cx += 6 * math.sin(t * 1.3)
            cy += 4 * math.sin(t * 0.9 + 1)
            if t >= PUNCH_T:
                k = spring(t - PUNCH_T, 1.0, 9, 9)
                cx += 10 * k * math.sin(t * 90)
                cy += 8 * k * math.cos(t * 77)
                z *= 1 + 0.05 * spring(t - PUNCH_T, 1.0, 2.5, 6)
            return clamp_cam(float(cx), float(cy), float(z)), i
    return clamp_cam(*SHOTS[-1][3]), len(SHOTS) - 1


def cam_matrix(cam, d):
    cx, cy, z = cam
    c = REF + (np.array([cx, cy]) - REF) * d
    zd = z ** d
    return Tm(W / 2, H / 2) @ Sm(zd) @ Tm(-c[0], -c[1]), zd


# ------------------------------------------------------------------ rig posing
def rig(t):
    """Returns list of (asset key, local->char matrix) in draw order, plus head key/matrix for glints."""
    angry = t >= ANGER_T
    da = t - ANGER_T
    expr = at(EXPRS, t)
    # torso: slow breath; angry -> heaving chest
    if angry:
        br = 1 + 0.018 * math.sin(2 * math.pi * da / 0.75) + 0.03 * spring(da, 1, 2.5, 6)
    else:
        br = 1 + 0.007 * math.sin(2 * math.pi * t / 3.0)
    Mt = Tm(0, 700) @ Sm(1 + (br - 1) * 0.4, br) @ Tm(0, -700)
    # head
    if not angry:
        ha = -0.055 + 0.012 * math.sin(t * 1.1)          # chin up, head cocked
        hy = -8.0
        hs = 1.0
        if expr == 'smug_chuckle':                         # silent chuckle: little bounces
            hy += 5 * abs(math.sin(since(EXPRS, t) * 2 * math.pi * 3.0))
            ha -= 0.02
        if 2.2 <= t < 4.4:
            ha -= 0.03 * min(1, (t - 2.2) / 0.3)
    else:
        ha = 0.035 + 0.06 * spring(da, -1, 2.8, 6)
        hy = 16 + 22 * spring(da, -1, 2.8, 6)
        hs = 1.05 + 0.04 * spring(da, 1, 2.8, 6)
        if expr == 'anger_shout':
            hy += 2.5 * math.sin(t * 61)
            ha += 0.008 * math.sin(t * 47)
        if t >= PUNCH_T:
            hs += 0.04 * spring(t - PUNCH_T, 1, 3, 7)
            hy += 14 * spring(t - PUNCH_T, 1, 3, 7)
    Mh = Mt @ Tm(0, hy) @ Rm(ha) @ Sm(hs)
    out = [('torso', Mt), ('head:' + expr, Mh), ('lectern', np.eye(3))]
    # arm A (lit, ring): drums its fingers during the insert
    tap = 4.4 <= t < 6.6 and int((t - 4.4) / 0.17) % 2 == 1
    Ma = Mt @ Tm(*ST.PIVOTS['armA']) @ Rm(0.004 * math.sin(t * 2))
    out.append(('armA:tap' if tap else 'armA', Ma))
    # arm B: down, then snaps up in one frame with spring overshoot
    if angry:
        a = -0.22 * spring(da, 1, 2.6, 5.5) + 0.02 * math.sin(2 * math.pi * da / 0.75)
        s = 1 + 0.07 * spring(da, 1, 2.6, 5.5)
        if t >= PUNCH_T:
            a += -0.12 * spring(t - PUNCH_T, 1, 3, 7)
        Mb = Mt @ Tm(*ST.PIVOTS['armBup']) @ Rm(a) @ Sm(s)
        out.append(('armBup', Mb))
    else:
        Mb = Mt @ Tm(*ST.PIVOTS['armB']) @ Rm(-0.004 * math.sin(t * 1.7))
        out.append(('armB', Mb))
    return out, Mh, Ma


# ------------------------------------------------------------------ particles & glints
SHAFT = np.array([(390, 620), (150, 1120), (980, 3000), (1900, 3000), (1900, 2300)])


def draw_dots(canvas, pts, rad, color, alpha):
    ov = Image.new('RGBA', canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for (x, y), r, a in zip(pts, rad, alpha):
        if -10 < x < W + 10 and -10 < y < H + 10 and a > 0:
            d.ellipse([x - r, y - r, x + r, y + r], fill=color + (int(255 * a),))
    canvas.alpha_composite(ov)


def embers(t, src, n=10, seed=0):
    pts, rad, al = [], [], []
    for k in range(n):
        life = 1.8 + (k * 0.37 % 0.8)
        ph = (t + k * life / n + seed * 0.31) % life
        u = ph / life
        x = src[0] + 18 * math.sin(ph * 3 + k) + (k % 3 - 1) * 8 * u
        y = src[1] - 30 - u * (140 + 30 * (k % 4))
        pts.append((x, y))
        rad.append(2.6 * (1 - u) + 1.0)
        al.append(math.sin(math.pi * u) * 0.9)
    return pts, rad, al


def motes(t, n=46):
    rng = np.random.default_rng(3)
    base = rng.uniform([300, 700], [1700, 2350], (n, 2))
    ph = rng.uniform(0, 6.28, n)
    pts = base + np.stack([30 * np.sin(t * 0.3 + ph), 20 * np.sin(t * 0.21 + ph * 2) - (t * 6) % 40], 1)
    keep = kit.inside(SHAFT, pts)
    return pts, keep, ph


def star(canvas, x, y, r, a=1.0, color=(255, 247, 224)):
    if r < 1:
        return
    ov = Image.new('RGBA', (int(4 * r + 4), int(4 * r + 4)), (0, 0, 0, 0))
    c = 2 * r + 2
    pts = []
    for k in range(8):
        ang = k * math.pi / 4 - math.pi / 2
        rr = 2 * r if k % 2 == 0 else r * 0.35
        pts.append((c + math.cos(ang) * rr, c + math.sin(ang) * rr))
    ImageDraw.Draw(ov).polygon(pts, fill=color + (int(255 * a),))
    canvas.alpha_composite(ov, (int(x - c), int(y - c)))


def apply(M, p):
    v = M @ np.array([p[0], p[1], 1.0])
    return v[0], v[1]


# ------------------------------------------------------------------ frame
ASSETS = None
FIN = None


def frame(fi):
    t = fi / FPS
    cam, shot = camera(t)
    z = cam[2]
    key = 'c' if z > 1.3 else 'n'
    canvas = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    # back layer + lamp + dust
    Mb, zb = cam_matrix(cam, 0.88)
    blit(canvas, ASSETS['set|back'], Mb, zb)
    pts, keep, ph = motes(t)
    P = [apply(Mb, p) for p in pts]
    draw_dots(canvas, [P[i] for i in range(len(P)) if keep[i]], [1.2 * zb + 0.6] * int(keep.sum()), (255, 236, 210),
              [0.35 + 0.25 * math.sin(t * 2 + ph[i]) for i in range(len(P)) if keep[i]])
    Ml, zl = cam_matrix(cam, 0.92)
    sway = 0.035 * math.sin(t * 1.2)
    Mlamp = Ml @ Tm(*BS.LAMP_PIVOT) @ Rm(sway)
    blit(canvas, ASSETS['set|lamp'], Mlamp, zl)
    fl = int(abs(noise1(t * 9, 4)) * 6) % 6
    blit(canvas, ASSETS['set|flame%d' % fl], Mlamp @ Tm(*BS.LAMP_FLAME) @ Sm(1.0, 1 + 0.1 * noise1(t * 6, 2)), zl)
    gx, gy = apply(Mlamp, BS.LAMP_GLINT)
    star(canvas, gx, gy, (5 + 3 * math.sin(t * 5)) * zl, 0.95)
    # mid layer + candle flames + embers
    Mm, zm = cam_matrix(cam, 1.0)
    blit(canvas, ASSETS['set|mid'], Mm, zm)
    for i, (x, top) in enumerate(BS.CANDLES):
        fl = int(abs(noise1(t * 8 + i * 3, i)) * 6 + i * 2) % 6
        blit(canvas, ASSETS['set|flame%d' % fl], Mm @ Tm(x, top - 64) @ Sm(1.0, 1 + 0.12 * noise1(t * 7, i + 5)), zm)
        e = embers(t, (x, top - 64), 8, i)
        draw_dots(canvas, [apply(Mm, p) for p in e[0]], [r * zm for r in e[1]], (255, 200, 90), e[2])
    # depth of field: throw the set out of focus behind close-ups
    rb = max(0.0, min(7.0, (z - 1.12) * 8))
    if rb > 0.3:
        canvas = canvas.filter(ImageFilter.GaussianBlur(rb))
    # character
    Mc = Mm @ Tm(*CHAR_POS)
    parts, Mh, Ma = rig(t)
    for name, M in parts:
        blit(canvas, ASSETS['rig|%s|%s' % (name, key)], Mc @ M, zm)
    # glints: ring and cap jewel twinkle
    rx, ry = apply(Mc @ Ma, (53.25, 586))
    star(canvas, rx + 4 * zm, ry - 8 * zm, (4 + 4 * max(0, math.sin(t * 4.0))) * zm, 1.0)
    jx, jy = apply(Mc @ Mh, (-6, -472))
    star(canvas, jx, jy, (3 + 3 * max(0, math.sin(t * 3.1 + 1))) * zm, 0.95)
    # fore layer (always a little soft)
    Mf, zf = cam_matrix(cam, 1.25)
    fore = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    blit(fore, ASSETS['set|fore'], Mf, zf)
    fx, ftop = BS.FORE_CANDLE
    fl = int(abs(noise1(t * 8, 9)) * 6 + 3) % 6
    blit(fore, ASSETS['set|flame%d' % fl], Mf @ Tm(fx, ftop - 20) @ Sm(2.4, 2.4 * (1 + 0.1 * noise1(t * 6, 3))), zf)
    e = embers(t, (fx, ftop - 40), 7, 5)
    draw_dots(fore, [apply(Mf, p) for p in e[0]], [r * zf * 1.6 for r in e[1]], (255, 200, 90), e[2])
    fore = fore.filter(ImageFilter.GaussianBlur(2.2 + rb * 0.6))
    canvas.alpha_composite(fore)
    # candle flicker on the whole frame
    rgb = np.asarray(canvas.convert('RGB'), np.float32)
    rgb *= 1 + 0.012 * noise1(t * 5, 1)
    rgb = np.clip(rgb, 0, 255).astype(np.uint8)
    out = FIN(rgb, t, fi)
    img = Image.fromarray(out).convert('RGBA')
    # captions (after the finish so text stays crisp): dim for 3 frames, then full
    ci = max(i for i, (ts, _) in enumerate(CAPTIONS) if t >= ts)
    cs = CAPTIONS[ci][0]
    dim = (fi - round(cs * FPS)) < 3
    pop = 1.0 + 0.08 * spring(t - cs, 1, 4, 14) if not dim else 0.94
    if CAPTIONS[ci][1] == 'TRIAL!':
        pop *= 1.25
    burn_caption(img, CAPTIONS[ci][1], dim, cy=(1720 if shot == 0 else 1548), pop=pop)
    return np.asarray(img.convert('RGB')).tobytes()


def init():
    global ASSETS, FIN
    ASSETS = load_assets()
    FIN = Finisher()


def encode_shot(path, frames, procs):
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H),
           '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', path]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for buf in procs.imap(frame, frames, chunksize=2):
        p.stdin.write(buf)
    p.stdin.close()
    p.wait()


if __name__ == '__main__':
    import multiprocessing as mp
    os.makedirs(OUT, exist_ok=True)
    init()
    if len(sys.argv) > 1 and sys.argv[1] == 'stills':
        # one still per shot (mid-shot) for checking
        for i, (a, b, *_r) in enumerate(SHOTS):
            fi = int((a + (b - a) * 0.6) * FPS)
            Image.frombytes('RGB', (W, H), frame(fi)).save(os.path.join(SP, 'still_%d.png' % i))
        for fi in [int(x * FPS) for x in map(float, sys.argv[2:])]:
            Image.frombytes('RGB', (W, H), frame(fi)).save(os.path.join(SP, 'still_f%03d.png' % fi))
        sys.exit()
    shot_dir = os.path.join(SP, 'shots')
    os.makedirs(shot_dir, exist_ok=True)
    files = []
    with mp.get_context('fork').Pool(4) as pool:
        for i, (a, b, *_r) in enumerate(SHOTS):
            f0, f1 = int(round(a * FPS)), int(round(b * FPS))
            path = os.path.join(shot_dir, 'shot%02d.mp4' % i)
            encode_shot(path, range(f0, f1), pool)
            files.append(path)
            print('shot', i, 'done', flush=True)
    lst = os.path.join(shot_dir, 'list.txt')
    open(lst, 'w').write(''.join("file '%s'\n" % f for f in files))
    final = os.path.join(OUT, 'test10_stephen.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', final], check=True)
    print('wrote', final)
