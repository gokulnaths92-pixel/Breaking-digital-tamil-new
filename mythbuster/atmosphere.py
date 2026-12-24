"""Atmosphere, simple physics and film-look post processing for the story reels.

- ambient particles per background (dust motes, fireflies, twinkles, candle flicker, sun shafts, fog)
- particle bursts with gravity / drag / flutter (water drops, feathers, dust, debris)
- soft contact shadows that shrink when a character hops
- easing with bounce for falls
- colour grade + vignette + film grain (numpy, one pass per frame)
"""
import math

import numpy as np
from PIL import Image, ImageFilter
from scipy.ndimage import gaussian_filter

W, H = 1080, 1920


# ------------------------------------------------------------------ sprites
def soft_dot(r, color, peak=1.0):
    s = int(r * 4) + 2
    y, x = np.mgrid[0:s, 0:s]
    d = np.sqrt((x - s / 2) ** 2 + (y - s / 2) ** 2) / (r * 2)
    a = np.clip(1 - d, 0, 1) ** 2 * 255 * peak
    arr = np.zeros((s, s, 4), np.uint8)
    arr[..., :3] = color
    arr[..., 3] = a.astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def _alpha_levels(img, n=6):
    out = []
    for k in range(1, n + 1):
        im = img.copy()
        im.putalpha(im.getchannel("A").point(lambda v, k=k: int(v * k / n)))
        out.append(im)
    return out


def _paste(frame, levels, x, y, alpha):
    if alpha <= 0.02:
        return
    im = levels[min(len(levels) - 1, int(alpha * len(levels)))]
    xi, yi = int(x - im.width / 2), int(y - im.height / 2)
    if -im.width < xi < W and -im.height < yi < H:
        frame.alpha_composite(im, (max(0, xi), max(0, yi)),
                              (max(0, -xi), max(0, -yi)))


_SHADOWS = {}


def shadow(width):
    w = int(max(20, width) // 8 * 8)
    if w not in _SHADOWS:
        h = max(10, int(w * 0.16))
        arr = np.zeros((h * 3, w + 40), np.float32)
        yy, xx = np.mgrid[0:h * 3, 0:w + 40]
        e = ((xx - (w + 40) / 2) / (w / 2)) ** 2 + ((yy - h * 1.5) / (h / 2)) ** 2
        arr[e < 1] = 1
        arr = gaussian_filter(arr, h * 0.35)
        img = np.zeros(arr.shape + (4,), np.uint8)
        img[..., :3] = (20, 10, 30)
        img[..., 3] = (np.clip(arr, 0, 1) * 120).astype(np.uint8)
        _SHADOWS[w] = _alpha_levels(Image.fromarray(img, "RGBA"), 8)
    return _SHADOWS[w]


def draw_shadow(frame, x, ground_y, width, lift=0.0):
    """Contact shadow; lift (px above the ground) makes it smaller and lighter."""
    k = max(0.35, 1 - lift / 140)
    lv = shadow(width * k)
    _paste(frame, lv, x, ground_y, 0.95 * k)


# ------------------------------------------------------------------ easing
def bounce(p):
    p = min(max(p, 0), 1)
    n, d = 7.5625, 2.75
    if p < 1 / d:
        return n * p * p
    if p < 2 / d:
        p -= 1.5 / d
        return n * p * p + .75
    if p < 2.5 / d:
        p -= 2.25 / d
        return n * p * p + .9375
    p -= 2.625 / d
    return n * p * p + .984375


# ------------------------------------------------------------------ particle bursts (physics)
KINDS = {
    "drop": dict(color=(190, 230, 240), r=(4, 9), speed=(500, 1100), angle=(-150, -30), g=2200, drag=0.4, life=(0.6, 1.1)),
    "feather": dict(color=(252, 246, 236), r=(6, 11), speed=(250, 600), angle=(-170, -10), g=260, drag=2.6,
                    life=(1.4, 2.4), flutter=60),
    "dust": dict(color=(200, 170, 160), r=(10, 22), speed=(80, 260), angle=(-180, 0), g=-30, drag=2.2, life=(0.7, 1.3)),
    "debris": dict(color=(150, 140, 170), r=(3, 6), speed=(300, 700), angle=(-160, -20), g=2000, drag=0.5,
                   life=(0.5, 0.9)),
    "spark": dict(color=(255, 230, 120), r=(3, 6), speed=(300, 800), angle=(-180, 180), g=600, drag=1.5, life=(0.3, 0.6)),
    "bubble": dict(color=(220, 244, 250), r=(4, 8), speed=(40, 120), angle=(-110, -70), g=-120, drag=1.0,
                   life=(0.8, 1.6), flutter=12),
}
_SPRITES = {}


def _sprite(kind, r):
    key = (kind, r)
    if key not in _SPRITES:
        c = KINDS[kind]["color"]
        if kind == "feather":
            s = r * 4
            arr = np.zeros((s, s, 4), np.uint8)
            yy, xx = np.mgrid[0:s, 0:s]
            e = ((xx - s / 2) / (r * 1.6)) ** 2 + ((yy - s / 2) / (r * .6)) ** 2
            arr[..., :3] = c
            arr[..., 3] = (np.clip(1.2 - e, 0, 1) * 255).astype(np.uint8)
            img = Image.fromarray(arr, "RGBA")
        elif kind == "bubble":
            s = r * 4
            arr = np.zeros((s, s, 4), np.uint8)
            yy, xx = np.mgrid[0:s, 0:s]
            d = np.sqrt((xx - s / 2) ** 2 + (yy - s / 2) ** 2)
            arr[..., :3] = c
            arr[..., 3] = (np.clip(1 - abs(d - r) / 1.6, 0, 1) * 255).astype(np.uint8)
            img = Image.fromarray(arr, "RGBA")
        elif kind == "dust":
            img = soft_dot(r, c, 0.55)
        else:
            img = soft_dot(r * 0.6, c, 1.0).resize((r * 2 + 2, r * 2 + 2))
        _SPRITES[key] = _alpha_levels(img, 6)
    return _SPRITES[key]


class Burst:
    def __init__(self, kind, x, y, t0, n=24, seed=0, floor=None, spread=None, scale=1.0):
        k = KINDS[kind]
        r = np.random.default_rng(seed)
        a0, a1 = spread or k["angle"]
        ang = np.radians(r.uniform(a0, a1, n))
        sp = r.uniform(*k["speed"], n) * scale
        self.kind, self.t0, self.floor = kind, t0, floor
        self.x0, self.y0 = x + r.uniform(-20, 20, n) * scale, y + r.uniform(-10, 10, n) * scale
        self.vx, self.vy = np.cos(ang) * sp, np.sin(ang) * sp
        self.life = r.uniform(*k["life"], n)
        self.rad = r.integers(k["r"][0], k["r"][1] + 1, n)
        self.phase = r.uniform(0, 6.28, n)
        self.g, self.drag, self.flutter = k["g"], k["drag"], k.get("flutter", 0)

    def draw(self, frame, t):
        dt = t - self.t0
        if dt < 0 or dt > self.life.max():
            return
        # analytic solution of v' = -drag*v + g (y)
        dr = self.drag
        f = (1 - math.exp(-dr * dt)) / dr if dr > 0 else dt
        x = self.x0 + self.vx * f + self.flutter * np.sin(dt * 5 + self.phase)
        y = self.y0 + self.vy * f + self.g / dr * (dt - f) if dr > 0 else self.y0 + self.vy * dt + .5 * self.g * dt * dt
        if self.floor is not None:
            y = np.minimum(y, self.floor)
        for i in range(len(x)):
            a = 1 - dt / self.life[i]
            if a > 0:
                _paste(frame, _sprite(self.kind, int(self.rad[i])), x[i], y[i], a)


# ------------------------------------------------------------------ ambient atmosphere per background
def _fog_layer(seed, h=420, alpha=70, color=(230, 220, 240)):
    r = np.random.default_rng(seed)
    n = gaussian_filter(r.standard_normal((h // 4, (W * 2) // 4)), (6, 18), mode="wrap")
    n = (n - n.min()) / (n.max() - n.min())
    ramp = np.sin(np.linspace(0, math.pi, h // 4))[:, None]
    a = np.clip((n - 0.35) * 1.6, 0, 1) * ramp * alpha
    arr = np.zeros(a.shape + (4,), np.uint8)
    arr[..., :3] = color
    arr[..., 3] = a.astype(np.uint8)
    return Image.fromarray(arr, "RGBA").resize((W * 2, h), Image.BILINEAR)


def _sun_shafts():
    arr = np.zeros((H, W), np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    for x0, w in ((200, 90), (330, 60), (470, 110)):
        d = np.abs((xx - x0) - (yy - 700) * 0.45)
        arr += np.clip(1 - d / w, 0, 1) * (yy > 600) * np.clip((1400 - yy) / 700, 0, 1)
    arr = gaussian_filter(arr, 12)
    img = np.zeros((H, W, 4), np.uint8)
    img[..., :3] = (255, 240, 200)
    img[..., 3] = (np.clip(arr, 0, 1) * 60).astype(np.uint8)
    return Image.fromarray(img, "RGBA")


CONFIG = {
    "desert": dict(motes=26, mote_col=(255, 226, 200), twinkle=[(120, 300), (300, 180), (640, 140), (980, 560), (760, 420)],
                   fog=(960, 66, (210, 170, 220)), grade=(0.96, 0.93, 1.06)),
    "desert_dark": dict(motes=18, mote_col=(220, 200, 255), twinkle=[(120, 300), (300, 180), (640, 140), (980, 560)],
                        fog=(980, 80, (150, 120, 190)), grade=(0.86, 0.84, 1.02)),
    "hut": dict(motes=30, mote_col=(255, 220, 160), candle=(960, 548), grade=(1.07, 0.98, 0.88)),
    "river": dict(fireflies=14, shimmer=True, fog=(990, 70, (240, 200, 210)), grade=(1.03, 0.97, 0.98)),
    "mountain": dict(motes=16, mote_col=(255, 230, 230), fog=(820, 90, (240, 220, 235)), grade=(1.0, 0.95, 1.02)),
    "river_storm": dict(rain=110, lightning=True, fog=(880, 90, (170, 180, 200)), grade=(0.9, 0.95, 1.06)),
    "doorstep_rain": dict(rain=80, grade=(0.95, 0.97, 1.05)),
    "home": dict(motes=24, mote_col=(255, 236, 190), shafts=True, grade=(1.04, 1.0, 0.95)),
    "doorstep": dict(motes=18, mote_col=(255, 236, 190), grade=(1.04, 1.0, 0.95)),
}


class Atmosphere:
    def __init__(self):
        self.mote = _alpha_levels(soft_dot(3, (255, 236, 210), 0.9), 6)
        self.fly = _alpha_levels(soft_dot(7, (220, 255, 140), 1.0), 6)
        self.twk = _alpha_levels(soft_dot(9, (255, 250, 230), 1.0), 6)
        self.glint = _alpha_levels(soft_dot(5, (230, 250, 255), 1.0), 6)
        self.candle = _alpha_levels(soft_dot(110, (255, 190, 110), 0.55), 8)
        self.fogs, self.shafts = {}, None
        r = np.random.default_rng(5)
        self.mx, self.my = r.uniform(0, W, 40), r.uniform(300, 1500, 40)
        self.mv, self.mp = r.uniform(8, 26, 40), r.uniform(0, 6.28, 40)
        self.fx, self.fy = r.uniform(80, 1000, 20), r.uniform(880, 1250, 20)
        self.gx, self.gy = r.uniform(0, W, 24), r.uniform(1000, 1200, 24)
        self.grades = {}
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        d = ((x - W / 2) / (W * .62)) ** 2 + ((y - H * .46) / (H * .52)) ** 2
        self.vig = np.clip(1 - 0.32 * np.clip(d, 0, 1.6) ** 1.3, 0, 1)[..., None].astype(np.float32)
        self.grain = [r.normal(0, 4.2, (H // 2, W // 2)).astype(np.float32) for _ in range(4)]

    def draw(self, frame, bg, t):
        c = CONFIG.get(bg)
        if not c:
            return
        if c.get("rain"):
            if not hasattr(self, "rain"):
                r = np.random.default_rng(3)
                self.rain = (r.uniform(-200, W + 200, 160), r.uniform(0, H, 160), r.uniform(1500, 2100, 160),
                             r.uniform(30, 60, 160))
                drop = Image.new("RGBA", (12, 70), (0, 0, 0, 0))
                from PIL import ImageDraw
                ImageDraw.Draw(drop).line([(10, 0), (2, 70)], fill=(210, 225, 240, 150), width=3)
                self.drop = drop
            xs, ys, vs, _ = self.rain
            for i in range(c["rain"]):
                y = (ys[i] + t * vs[i]) % (H + 100) - 80
                x = (xs[i] - (y + 80) * 0.12) % (W + 40) - 20
                if 0 <= x < W - 12 and 0 <= y < H - 70:
                    frame.alpha_composite(self.drop, (int(x), int(y)))
        if c.get("lightning"):
            ph = t % 6.0
            if ph < 0.25 and int(ph * 20) % 2 == 0:
                flash = Image.new("RGBA", frame.size, (235, 240, 255, 70))
                frame.alpha_composite(flash)
        if c.get("shafts"):
            if self.shafts is None:
                self.shafts = _alpha_levels(_sun_shafts(), 8)
            _paste(frame, self.shafts, W / 2, H / 2, 0.75 + 0.2 * math.sin(t * 0.8))
        if c.get("candle"):
            x, y = c["candle"]
            fl = 0.7 + 0.15 * math.sin(t * 11) + 0.1 * math.sin(t * 23 + 1) + 0.05 * math.sin(t * 37)
            _paste(frame, self.candle, x, y, fl)
        if c.get("fog"):
            y0, a, col = c["fog"]
            key = (bg,)
            if key not in self.fogs:
                self.fogs[key] = (_fog_layer(len(bg), alpha=a, color=col), _fog_layer(len(bg) + 7, 300, a * .8, col))
            f1, f2 = self.fogs[key]
            o1 = int(t * 14) % W
            o2 = int(t * 26) % W
            frame.alpha_composite(f1.crop((o1, 0, o1 + W, f1.height)), (0, int(y0 - f1.height / 2)))
            frame.alpha_composite(f2.crop((W - o2, 0, 2 * W - o2, f2.height)), (0, int(y0 + 120 - f2.height / 2)))
        for (x, y) in c.get("twinkle", []):
            _paste(frame, self.twk, x, y, max(0, math.sin(t * 2.3 + x * 0.01)) ** 3)
        n = c.get("motes", 0)
        if n:
            lv = self.mote
            for i in range(n):
                x = (self.mx[i] + t * self.mv[i]) % W
                y = self.my[i] + 30 * math.sin(t * 0.6 + self.mp[i])
                _paste(frame, lv, x, y, 0.35 + 0.35 * math.sin(t * 1.7 + self.mp[i]))
        for i in range(c.get("fireflies", 0)):
            x = self.fx[i] + 60 * math.sin(t * 0.5 + self.mp[i]) + 25 * math.sin(t * 1.3 + i)
            y = self.fy[i] + 40 * math.sin(t * 0.7 + self.mp[i] * 2)
            _paste(frame, self.fly, x, y, max(0, math.sin(t * 1.9 + self.mp[i])) ** 2)
        if c.get("shimmer"):
            for i in range(len(self.gx)):
                x = (self.gx[i] + t * 30) % W
                _paste(frame, self.glint, x, self.gy[i], max(0, math.sin(t * 3 + i * 1.7)) ** 4)

    def post(self, frame, bg, fi):
        """Colour grade + vignette + film grain. Returns an RGB PIL image."""
        if bg == "outro":
            return frame.convert("RGB")
        g = CONFIG.get(bg, {}).get("grade", (1, 1, 1))
        if bg not in self.grades:
            self.grades[bg] = (self.vig * np.array(g, np.float32)[None, None, :]).astype(np.float32)
        arr = np.asarray(frame.convert("RGB"), np.float32)
        arr *= self.grades[bg]
        gr = self.grain[fi % 4]
        arr[0::2, 0::2] += gr[..., None]
        arr[1::2, 1::2] += gr[..., None]
        return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def depth_blur(img, radius=1.3):
    return img.filter(ImageFilter.GaussianBlur(radius))
