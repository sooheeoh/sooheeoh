"""Old-cartoon finish pass + caption burn-in."""
import numpy as np
from PIL import Image, ImageFilter, ImageDraw, ImageFont

W, H = 1080, 1920


def _blur(a, r):
    """Gaussian blur of a float HxW(xC) array in [0,1] via PIL (fast C path), 16-bit-ish precision via two passes."""
    if a.ndim == 2:
        im = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8))
        return np.asarray(im.filter(ImageFilter.GaussianBlur(r)), np.float32) / 255
    im = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r)), np.float32) / 255


class Finisher:
    def __init__(self, seed=7):
        rng = np.random.default_rng(seed)
        self.mot = [rng.standard_normal((20, 12)).astype(np.float32) for _ in range(8)]
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
        self.vig = (1 - 0.30 * np.clip(d - 0.35, 0, 1) ** 1.5)[..., None].astype(np.float32)
        self.rng = rng
        self.lift = np.array([0x2a, 0x15, 0x0e], np.float32) / 255

    def mottle(self, t):
        # slow drift between low-frequency noise fields
        p = (t * 0.6) % len(self.mot)
        i = int(p)
        f = p - i
        f = f * f * (3 - 2 * f)
        m = self.mot[i] * (1 - f) + self.mot[(i + 1) % len(self.mot)] * f
        im = Image.fromarray(((m * 0.25 + 0.5).clip(0, 1) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
        return (np.asarray(im, np.float32) / 255 - 0.5) * 4  # ~[-1,1]

    def __call__(self, rgb_u8, t, frame_seed):
        a = rgb_u8.astype(np.float32) / 255
        # 1. soften the ink ~1px
        a = _blur(a, 0.9)
        # 2. unsharp radius 5, 60% -> faint pale rim beside each stroke
        a = np.clip(a + 0.6 * (a - _blur(a, 5)), 0, 1)
        # 3. slow, slight mottling of flat fills
        a = a * (1 + 0.022 * self.mottle(t)[..., None])
        # 4. chroma: blur colour more than brightness, shift 2px off-register
        Y = 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]
        cb = a[..., 2] - Y
        cr = a[..., 0] - Y
        cb = _blur(cb * 0.5 + 0.5, 2.2) * 2 - 1
        cr = _blur(cr * 0.5 + 0.5, 2.2) * 2 - 1
        cr = np.roll(cr, 2, axis=1)
        cb = np.roll(cb, -2, axis=1)
        r = Y + cr
        b = Y + cb
        g = (Y - 0.299 * r - 0.114 * b) / 0.587
        a = np.clip(np.stack([r, g, b], -1), 0, 1)
        # 5. gentle bloom
        hi = np.clip(a - 0.72, 0, 1) * 2.2
        a = a + 0.22 * _blur(hi, 16)
        # 6. warm tone, lifted blacks to deep brown
        a = a * np.array([1.03, 1.0, 0.93], np.float32)
        a = self.lift + a * (1 - self.lift)
        # 7. light vignette
        a = a * self.vig
        # 8. fine grain, brightness only
        g = np.random.default_rng(frame_seed).standard_normal((H, W)).astype(np.float32) * 0.014
        a = a + g[..., None]
        return (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)


# ---------------------------------------------------------------- captions
FONT = '/usr/share/fonts/opentype/mplus/Mplus1-Black.otf'
YELLOW = (0xff, 0xe2, 0x1a)
OUTLINE = (0x17, 0x0b, 0x08)


def _disk(r):
    return ImageFilter.MaxFilter(2 * r + 1)


_cache = {}


def caption_layer(text, size=104):
    """Bold rounded yellow word art with a dark outline -> RGBA sprite (cached)."""
    if (text, size) in _cache:
        return _cache[(text, size)]
    font = ImageFont.truetype(FONT, size)
    pad = 40
    bb = font.getbbox(text)
    w, h = bb[2] - bb[0] + pad * 2, bb[3] - bb[1] + pad * 2
    m = Image.new('L', (w, h), 0)
    ImageDraw.Draw(m).text((pad - bb[0], pad - bb[1]), text, font=font, fill=255)
    # round the glyph corners: dilate then soften
    core = m.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1.6))
    core = core.point(lambda v: 255 if v > 110 else int(v * 255 / 110))
    out = core.filter(ImageFilter.MaxFilter(17)).filter(ImageFilter.GaussianBlur(2.2))
    out = out.point(lambda v: min(255, v * 2))
    shadow = out.filter(ImageFilter.GaussianBlur(6))
    img = Image.new('RGBA', (w, h + 10), (0, 0, 0, 0))
    sh = Image.new('RGBA', (w, h), OUTLINE + (0,))
    sh.putalpha(shadow.point(lambda v: int(v * 0.55)))
    img.alpha_composite(sh, (0, 8))
    o = Image.new('RGBA', (w, h), OUTLINE + (255,))
    o.putalpha(out)
    img.alpha_composite(o, (0, 0))
    y = Image.new('RGBA', (w, h), YELLOW + (255,))
    y.putalpha(core)
    img.alpha_composite(y, (0, 0))
    _cache[(text, size)] = img
    return img


def burn_caption(frame_img, text, dim, cy=1545, pop=1.0):
    if not text:
        return frame_img
    sp = caption_layer(text)
    if pop != 1.0:
        sp = sp.resize((int(sp.width * pop), int(sp.height * pop)), Image.BICUBIC)
    if dim:
        r, g, b, a = sp.split()
        sp = Image.merge('RGBA', (r.point(lambda v: int(v * 0.5)), g.point(lambda v: int(v * 0.5)),
                                  b.point(lambda v: int(v * 0.5)), a.point(lambda v: int(v * 0.75))))
    x = (W - sp.width) // 2
    y = cy - sp.height // 2
    frame_img.alpha_composite(sp, (x, y))
    return frame_img
