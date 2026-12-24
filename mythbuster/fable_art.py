"""Original cartoon art for the 'hen and the cobra' fable (outlined storybook style)."""
import math

import numpy as np
from PIL import Image

import art
from art import Pen, W, H

OL = (52, 36, 52)          # outline colour
OW = 5                     # outline width
CREAM, CREAM_D = (252, 244, 228), (238, 222, 198)
COMB = (226, 52, 52)
BEAK = (246, 170, 40)
LEG = (236, 146, 36)
BLUSH = (250, 168, 168)
SN, SN_D, SN_Y = (30, 122, 108), (20, 88, 80), (234, 198, 86)
TEAR = (120, 196, 240)


def _e(p, box, fill, ow=OW):
    p.ellipse(box, fill=fill, outline=OL, width=ow)


def _c(p, x, y, r, fill, ow=OW):
    p.circle(x, y, r, fill=fill, outline=OL, width=ow)


def _tube(p, pts, w, fill=SN, stripe=SN_Y):
    p.line(pts, OL, w + OW * 2)
    p.line(pts, fill, w)
    if stripe:
        p.line([(x, y + w * 0.22) for x, y in pts], stripe, w * 0.28)


def _rot(img, ang):
    return img.rotate(ang, expand=True, resample=Image.BICUBIC) if ang else img


# --------------------------------------------------------------------- hen
def hen(size=300, eye="open", tear=False, brow=None, beak_open=False, flip=False, angle=0, herb=False):
    s = size / 300
    p = Pen(int(300 * s), int(340 * s))

    def S(*v):
        return tuple(x * s for x in v)
    for x0, x1 in ((130, 124), (176, 182)):  # legs + toes
        p.line([S(x0, 268), S(x1, 318)], LEG, 7 * s)
        for dx in (-16, 0, 16):
            p.line([S(x1, 318), S(x1 + dx, 334)], LEG, 6 * s)
    for box in ((16, 112, 92, 184), (6, 146, 82, 212), (22, 182, 98, 238)):  # tail
        _e(p, S(*box), CREAM)
    for x, y, r in ((182, 60, 16), (204, 50, 18), (226, 58, 15)):  # comb
        _c(p, *S(x, y, r), COMB)
    _e(p, S(38, 126, 252, 298), CREAM)  # body
    _c(p, *S(204, 118, 62), CREAM)      # head
    p.ellipse(S(146, 150, 236, 214), fill=CREAM)  # merge neck
    _e(p, S(70, 178, 184, 262), CREAM_D)  # wing
    for k in range(3):
        p.arc(S(88 + k * 24, 214, 136 + k * 24, 262), 20, 160, OL, 3 * s)
    if beak_open:
        p.poly([S(256, 108), S(296, 116), S(258, 124)], fill=BEAK, outline=OL, width=4)
        p.poly([S(258, 128), S(290, 140), S(256, 142)], fill=BEAK, outline=OL, width=4)
    else:
        p.poly([S(256, 110), S(298, 126), S(256, 142)], fill=BEAK, outline=OL, width=4)
    _e(p, S(238, 140, 262, 176), COMB, 4)  # wattle
    p.ellipse(S(176, 134, 210, 152), fill=BLUSH)
    if eye == "closed":
        p.arc(S(198, 96, 238, 128), 200, 340, OL, 5 * s)
    elif eye == "sad":
        _e(p, S(198, 86, 238, 132), (255, 255, 255), 4)
        p.circle(*S(216, 116, 10), fill=OL)
        p.circle(*S(219, 111, 3.5), fill=(255, 255, 255))
        p.line([S(196, 80), S(232, 72)], OL, 5 * s)
    elif eye == "shut_tight":  # pain
        p.line([S(200, 100), S(226, 110), S(200, 120)], OL, 5 * s)
    else:
        _e(p, S(198, 84, 238, 132), (255, 255, 255), 4)
        p.circle(*S(222, 110, 10), fill=OL)
        p.circle(*S(225, 104, 3.5), fill=(255, 255, 255))
    if brow == "worried":
        p.line([S(196, 76), S(234, 70)], OL, 5 * s)
    if tear:
        p.poly([S(208, 136), S(200, 160), S(216, 160)], fill=TEAR)
        p.circle(*S(208, 160, 8), fill=TEAR)
    if herb:
        leaves(p, 270 * s, 132 * s, 0.45 * s)
    img = p.img()
    if flip:
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    return _rot(img, angle)


def leaves(p, cx, cy, k=1.0):
    g, gd = (70, 170, 80), (40, 120, 60)
    for a in (-0.7, 0, 0.7):
        pts = []
        for t in np.linspace(0, math.pi, 30):
            u = 80 * t / math.pi
            v = 26 * math.sin(t)
            pts.append((u, v))
        pts += [(u, -v) for u, v in reversed(pts)]
        ca, sa = math.cos(a - math.pi / 2), math.sin(a - math.pi / 2)
        poly = [(cx + (u * ca - v * sa) * k, cy + (u * sa + v * ca) * k) for u, v in pts]
        p.poly(poly, fill=g, outline=OL, width=max(1, int(4 * k)))
        p.line([(cx, cy), (cx + 70 * ca * k, cy + 70 * sa * k)], gd, 4 * k)


def herb(size=220):
    p = Pen(size, size)
    leaves(p, size / 2, size * .78, size / 200)
    p.line([(size / 2, size * .78), (size / 2, size * .95)], (40, 120, 60), size * .03)
    return p.img()


# --------------------------------------------------------------------- cobra
def _snake_eye(p, x, y, r, mood="normal"):
    if mood == "closed":
        p.arc((x - r, y - r * .6, x + r, y + r * .6), 20, 160, OL, 4)
        return
    _c(p, x, y, r, (250, 210, 60), 4)
    p.ellipse((x - r * .22, y - r * .8, x + r * .22, y + r * .8), fill=OL)
    if mood == "sad":
        p.line([(x - r * 1.1, y - r * 1.2), (x + r * 1.1, y - r * 1.6)], OL, 4)
    if mood in ("cold", "angry"):  # heavy upper lid
        p.poly([(x - r * 1.15, y - r * 1.2), (x + r * 1.15, y - r * 1.2), (x + r * 1.15, y - r * (.1 if mood == "cold" else .3)),
                (x - r * 1.15, y - r * (.45 if mood == "cold" else -.2))], fill=SN)
        p.line([(x - r * 1.1, y - r * (.45 if mood == "cold" else -.2)), (x + r * 1.1, y - r * (.1 if mood == "cold" else .3))],
               OL, 4)


def cobra_lying(size=520, mood="normal", spines=False, bandage=False, tear=False, phase=0.0):
    s = size / 520
    p = Pen(size, int(200 * s))
    amp = 14 if phase == 0 else 16
    pts = [((20 + i * 5.4) * s, (128 + amp * math.sin(i / 9 + phase) * (0.35 + 0.65 * min(1, (76 - i) / 20 + 0.0))) * s)
           for i in range(76)]
    _tube(p, pts, 34 * s)
    hx, hy = 455 * s, 104 * s
    p.line([pts[-1], (hx - 30 * s, hy + 8 * s)], OL, 34 * s + OW * 2)
    p.line([pts[-1], (hx - 30 * s, hy + 8 * s)], SN, 34 * s)
    _e(p, (hx - 52 * s, hy - 34 * s, hx + 56 * s, hy + 34 * s), SN)
    p.ellipse((hx - 30 * s, hy + 6 * s, hx + 48 * s, hy + 28 * s), fill=SN_Y)
    _snake_eye(p, hx + 6 * s, hy - 8 * s, 15 * s, mood)
    if tear:
        p.circle(hx + 4 * s, hy + 30 * s, 7 * s, fill=TEAR)
        p.poly([(hx + 4 * s, hy + 12 * s), (hx - 3 * s, hy + 28 * s), (hx + 11 * s, hy + 28 * s)], fill=TEAR)
    if spines:
        r = np.random.default_rng(4)
        for i in range(4, 70, 5):
            x, y = pts[i]
            a = -math.pi / 2 + r.uniform(-.5, .5)
            L = r.uniform(26, 40) * s
            p.line([(x, y - 10 * s), (x + math.cos(a) * L, y - 10 * s + math.sin(a) * L)], (240, 220, 190), 3 * s)
            p.circle(x + math.cos(a) * L, y - 10 * s + math.sin(a) * L, 3.5 * s, fill=(220, 40, 40))
    if bandage:
        for i in (20, 34, 48):
            x, y = pts[i]
            p.rect((x - 9 * s, y - 22 * s, x + 9 * s, y + 22 * s), fill=(250, 248, 240), outline=OL, width=3)
    return p.img()


def cobra_crawl(size=520, **kw):
    """Slithering frames: a travelling body wave (tail to head) for forward motion."""
    return [cobra_lying(size, phase=k * 2 * math.pi / 8, **kw) for k in range(8)]


def _coils(p, s, cx, base):
    for k, (w, h) in enumerate(((250, 76), (200, 66), (150, 56))):
        y = base - k * 44
        _e(p, ((cx - w / 2) * s, (y - h / 2) * s, (cx + w / 2) * s, (y + h / 2) * s), SN)
        p.arc(((cx - w / 2 + 14) * s, (y - h / 2 + 18) * s, (cx + w / 2 - 14) * s, (y + h / 2 - 4) * s), 20, 160, SN_Y,
              8 * s)


def cobra_coiled(size=320, mood="closed", bandage=False):
    s = size / 320
    p = Pen(size, int(300 * s))
    _coils(p, s, 160, 250)
    p.line([(170 * s, 170 * s), (200 * s, 110 * s)], OL, 40 * s + OW * 2)
    p.line([(170 * s, 170 * s), (200 * s, 110 * s)], SN, 40 * s)
    _e(p, (160 * s, 64 * s, 262 * s, 128 * s), SN)
    p.ellipse((176 * s, 98 * s, 252 * s, 122 * s), fill=SN_Y)
    _snake_eye(p, 222 * s, 88 * s, 14 * s, mood)
    if bandage:
        for x in (110, 200):
            p.rect(((x - 8) * s, 200 * s, (x + 8) * s, 280 * s), fill=(250, 248, 240), outline=OL, width=3)
    return p.img()


def cobra_hood(size=320, mood="normal", mouth="closed", bandage=False, angle=0):
    s = size / 320
    p = Pen(size, int(460 * s))
    _coils(p, s, 160, 410)
    p.line([(160 * s, 340 * s), (160 * s, 190 * s)], OL, 64 * s + OW * 2)
    p.line([(160 * s, 340 * s), (160 * s, 190 * s)], SN, 64 * s)
    _e(p, (62 * s, 70 * s, 258 * s, 290 * s), SN)                 # hood
    _e(p, (96 * s, 112 * s, 224 * s, 290 * s), SN_D, 0)
    for side in (-1, 1):
        _c(p, (160 + side * 42) * s, 170 * s, 14 * s, SN_Y, 3)
        p.circle((160 + side * 42) * s, 170 * s, 6 * s, fill=OL)
    p.rect((128 * s, 210 * s, 192 * s, 360 * s), fill=SN_Y, outline=OL, width=4, r=int(26 * s))  # belly plate
    for y in range(232, 350, 22):
        p.line([(132 * s, y * s), (188 * s, y * s)], (200, 160, 60), 3 * s)
    _e(p, (96 * s, 26 * s, 224 * s, 124 * s), SN)                 # head
    for side in (-1, 1):
        _snake_eye(p, (160 + side * 30) * s, 66 * s, 17 * s, mood)
    if mouth == "open":
        p.ellipse((126 * s, 92 * s, 194 * s, 150 * s), fill=(150, 30, 40), outline=OL, width=4)
        for side in (-1, 1):
            p.poly([((160 + side * 20) * s, 94 * s), ((160 + side * 12) * s, 94 * s), ((160 + side * 16) * s, 122 * s)],
                   fill=(255, 255, 255), outline=OL, width=2)
        p.line([(160 * s, 140 * s), (160 * s, 162 * s), (150 * s, 172 * s)], (220, 50, 70), 4 * s)
        p.line([(160 * s, 162 * s), (170 * s, 172 * s)], (220, 50, 70), 4 * s)
    elif mouth == "smirk":
        p.arc((134 * s, 92 * s, 186 * s, 112 * s), 10, 120, OL, 4 * s)
    else:
        p.arc((136 * s, 90 * s, 184 * s, 110 * s), 30, 150, OL, 4 * s)
    if bandage:
        p.rect((60 * s, 380 * s, 76 * s, 440 * s), fill=(250, 248, 240), outline=OL, width=3)
        p.rect((236 * s, 380 * s, 252 * s, 440 * s), fill=(250, 248, 240), outline=OL, width=3)
    return _rot(p.img(), angle)


# --------------------------------------------------------------------- other props
def _rotp(pts, c, deg):
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    return [(c[0] + (x - c[0]) * ca - (y - c[1]) * sa, c[1] + (x - c[0]) * sa + (y - c[1]) * ca) for x, y in pts]


def crocodile(size=560, open_=True, jaw=None, eyes="angry"):
    """Crocodile head + back in the water, snout to the left. jaw = opening in degrees (hinged near the eye)."""
    s = size / 700
    p = Pen(size, int(430 * s))
    DY = 100
    g, gd, gl = (96, 146, 70), (70, 112, 52), (184, 204, 120)
    jaw = (26 if open_ else 0) if jaw is None else jaw
    hinge = (470, 172)

    def S(pts):
        return [(x * s, (y + DY) * s) for x, y in pts]
    # back with scutes (behind the head)
    p.poly(S([(470, 150), (530, 136), (620, 140), (690, 168), (690, 214), (470, 214)]), fill=g, outline=OL, width=OW)
    for k in range(5):
        x = 500 + k * 38
        p.poly(S([(x, 146), (x + 16, 116 + k * 3), (x + 32, 146)]), fill=gd, outline=OL, width=3)
    # mouth inside
    up_tip, lo_tip = _rotp([(40, 168)], hinge, jaw * 0.45)[0], _rotp([(46, 178)], hinge, -jaw * 0.55)[0]
    if jaw > 1:
        p.poly(S([hinge, up_tip, lo_tip]), fill=(170, 40, 56), outline=OL, width=3)
        p.poly(S([(hinge[0] - 20, hinge[1]), ((up_tip[0] + lo_tip[0]) / 2 + 80, (up_tip[1] + lo_tip[1]) / 2),
                  (hinge[0] - 60, hinge[1] + 6)]), fill=(230, 110, 120))  # tongue
    # lower jaw
    lower = [(46, 172), (470, 160), (488, 214), (70, 210)]
    teeth_lo = [[(x, 172 - (x - 46) * 0.028), (x + 18, 172 - (x + 18 - 46) * 0.028), (x + 9, 148 - (x - 46) * 0.028)]
                for x in range(80, 440, 44)]
    lr = -jaw * 0.55
    for t in teeth_lo:
        p.poly(S(_rotp(t, hinge, lr)), fill=(255, 255, 255), outline=OL, width=2)
    p.poly(S(_rotp(lower, hinge, lr)), fill=gl, outline=OL, width=OW)
    # upper snout (rounded) + teeth
    ur = jaw * 0.45
    snout = [(250 + 245 * math.cos(t), 140 + 46 * math.sin(t)) for t in np.linspace(math.pi * 0.5, math.pi * 2.45, 60)]
    teeth_up = [[(x, 172), (x + 18, 172), (x + 9, 200)] for x in range(70, 440, 44)]
    for t in teeth_up:
        p.poly(S(_rotp(t, hinge, ur)), fill=(255, 255, 255), outline=OL, width=2)
    p.poly(S(_rotp(snout + [(470, 186), (250, 186)], hinge, ur)), fill=g, outline=OL, width=OW)
    for x, y in ((120, 130), (190, 124), (260, 122), (330, 126)):
        p.poly(S(_rotp([(x - 14, y), (x, y - 8), (x + 14, y), (x, y + 8)], hinge, ur)), fill=gd)
    nx, ny = _rotp([(30, 118)], hinge, ur)[0]
    _c(p, nx * s, (ny + DY) * s, 16 * s, g, 4)
    p.circle(nx * s, (ny + DY) * s, 5 * s, fill=OL)
    # eye on top of the head
    _c(p, 440 * s, (104 + DY) * s, 56 * s, g)
    _e(p, (406 * s, (74 + DY) * s, 474 * s, (130 + DY) * s), (240, 220, 80), 4)
    if eyes in ("kind", "sad", "happy"):
        if eyes == "happy":
            p.arc((414 * s, (86 + DY) * s, 466 * s, (126 + DY) * s), 200, 340, OL, 6 * s)
        else:
            p.circle(442 * s, (104 + DY) * s, 13 * s, fill=OL)
            p.circle(447 * s, (98 + DY) * s, 4.5 * s, fill=(255, 255, 255))
            if eyes == "sad":
                p.line([(404 * s, (80 + DY) * s), (476 * s, (66 + DY) * s)], OL, 6 * s)
                p.poly(S([(420, 136), (412, 160), (428, 160)]), fill=TEAR)
                p.circle(420 * s, (160 + DY) * s, 8 * s, fill=TEAR)
            else:
                p.arc((404 * s, (52 + DY) * s, 480 * s, (92 + DY) * s), 200, 340, OL, 5 * s)  # soft raised brow
        if jaw <= 1:  # gentle smile along the jaw line
            p.arc((300 * s, (130 + DY) * s, 470 * s, (190 + DY) * s), 20, 80, OL, 5 * s)
        p.ellipse((380 * s, (150 + DY) * s, 416 * s, (166 + DY) * s), fill=(214, 140, 120))  # blush
    elif eyes == "dizzy":
        for r in (24, 14, 5):
            p.arc(((440 - r) * s, (102 - r + DY) * s, (440 + r) * s, (102 + r + DY) * s), 0, 300, OL, 3 * s)
    else:
        p.ellipse((434 * s, (76 + DY) * s, 446 * s, (128 + DY) * s), fill=OL)
        p.line([(398 * s, (72 + DY) * s), (480 * s, (86 + DY) * s)], OL, 6 * s)  # angry brow
    return p.img()


def croc_swim(size=560, eyes="kind", chick_on=False):
    """Swimming frames: body bobs and the tail-side water ripples."""
    out = []
    for k in range(6):
        im = crocodile(size, jaw=0, eyes=eyes)
        if chick_on:
            c = chick(int(size * 0.26), eye="happy")
            im.alpha_composite(c, (int(im.width * 0.74), int(im.height * 0.08)))
        dy = int(6 * math.sin(k * math.pi / 3))
        f = Image.new("RGBA", (im.width, im.height + 14), (0, 0, 0, 0))
        f.alpha_composite(im, (0, 7 + dy))
        out.append(f)
    return out


YEL, YEL_D = (255, 214, 72), (240, 176, 40)


def chick(size=160, eye="open", flip=False, angle=0, tear=False, beak_open=False):
    s = size / 160
    p = Pen(int(160 * s), int(170 * s))

    def S(*v):
        return tuple(x * s for x in v)
    for x in (66, 94):
        p.line([S(x, 140), S(x, 162)], LEG, 5 * s)
        for dx in (-8, 0, 8):
            p.line([S(x, 162), S(x + dx, 168)], LEG, 4 * s)
    _e(p, S(22, 64, 134, 148), YEL)          # body
    _c(p, *S(96, 52, 38), YEL)               # head
    p.ellipse(S(70, 64, 124, 100), fill=YEL)
    for dx in (-6, 6):                       # tuft
        p.line([S(94, 16), S(94 + dx, 4)], OL, 3 * s)
    _e(p, S(36, 92, 92, 134), YEL_D, 4)      # wing
    if beak_open:
        p.poly([S(128, 46), S(152, 50), S(128, 56)], fill=BEAK, outline=OL, width=3)
        p.poly([S(128, 60), S(148, 66), S(128, 68)], fill=BEAK, outline=OL, width=3)
    else:
        p.poly([S(128, 48), S(154, 58), S(128, 66)], fill=BEAK, outline=OL, width=3)
    p.ellipse(S(88, 66, 110, 78), fill=BLUSH)
    if eye == "happy":
        p.arc(S(100, 34, 124, 54), 200, 340, OL, 4 * s)
    elif eye == "scared":
        _e(p, S(100, 30, 126, 62), (255, 255, 255), 3)
        p.circle(*S(113, 47, 5), fill=OL)
        p.line([S(98, 26), S(124, 20)], OL, 4 * s)
    else:
        p.circle(*S(112, 44, 7), fill=OL)
        p.circle(*S(114, 41, 2.5), fill=(255, 255, 255))
    if tear:
        p.circle(*S(104, 66, 5), fill=TEAR)
    img = p.img()
    if flip:
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    return _rot(img, angle)


def chick_float(size=160):
    """Chick bobbing and spinning in flood water (frames)."""
    out = []
    for k in range(8):
        c = chick(size, eye="scared", beak_open=True, angle=int(14 * math.sin(k * math.pi / 4)))
        f = Image.new("RGBA", (c.width, c.height + 20), (0, 0, 0, 0))
        f.alpha_composite(c, (0, 10 + int(8 * math.sin(k * math.pi / 4))))
        out.append(f)
    return out


def wave(size=700, phase=0.0):
    """A big rolling flood wave crest."""
    s = size / 700
    p = Pen(size, int(260 * s))
    pts = [(x * s, (150 + 40 * math.sin(x / 70 + phase)) * s) for x in range(0, 701, 10)]
    p.poly(pts + [(700 * s, 260 * s), (0, 260 * s)], fill=(58, 98, 112), outline=OL, width=4)
    for x in range(0, 700, 140):
        cx = (x + 60 + 30 * math.sin(phase)) * s
        cy = (150 + 40 * math.sin((x + 60) / 70 + phase)) * s
        p.arc((cx - 40 * s, cy - 30 * s, cx + 40 * s, cy + 30 * s), 180, 330, (230, 244, 248), 6 * s)
    return p.img()


def wave_roll(size=700):
    return [wave(size, k * math.pi / 4) for k in range(8)]


def umbrella(size=360, stick=380):
    s = size / 360
    p = Pen(size, int((stick + 30) * s))
    p.line([(180 * s, 120 * s), (180 * s, stick * s)], (60, 44, 40), 8 * s)
    p.arc((180 * s, (stick - 30) * s, 220 * s, (stick + 20) * s), 0, 180, (60, 44, 40), 8 * s)
    p.d.chord([10 * s * art.SS, 20 * s * art.SS, 350 * s * art.SS, 260 * s * art.SS], 180, 360,
              fill=(38, 40, 54), outline=OL, width=int(OW * art.SS))
    for x in (68, 124, 180, 236, 292):
        p.line([(180 * s, 24 * s), (x * s, 138 * s)], (70, 74, 96), 3 * s)
    for k in range(6):
        x0 = 10 + k * 56.7
        p.arc((x0 * s, 124 * s, (x0 + 56.7) * s, 152 * s), 0, 180, OL, 4 * s)
    p.circle(180 * s, 18 * s, 8 * s, fill=(60, 44, 40))
    return p.img()


def croc_snap(size=560):
    """Frames of the jaw snapping open and shut."""
    return [crocodile(size, jaw=j) for j in (4, 14, 26, 32, 26, 14, 4, 0)]


def splash_fx(size=420):
    """Water burst: drops flying up and out."""
    p = Pen(size, size)
    s = size / 420
    c = (170, 220, 230)
    for k in range(11):
        a = math.pi + k * math.pi / 10
        r = 150 + 40 * (k % 2)
        x, y = 210 + math.cos(a) * r, 330 + math.sin(a) * r * 1.2
        p.circle(x * s, y * s, (18 - (k % 3) * 4) * s, fill=c, outline=OL, width=3)
    p.poly([(60 * s, 400 * s), (120 * s, 250 * s), (170 * s, 360 * s), (210 * s, 200 * s), (250 * s, 360 * s),
            (300 * s, 250 * s), (360 * s, 400 * s)], fill=(120, 196, 210), outline=OL, width=4)
    return p.img()


def bubbles(size=200):
    p = Pen(size, size)
    s = size / 200
    for x, y, r in ((60, 160, 18), (110, 110, 14), (80, 60, 10), (140, 40, 8), (150, 150, 12)):
        p.circle(x * s, y * s, r * s, outline=(220, 244, 250), width=3)
    return p.img()


def dizzy(size=220, phase=0.0):
    p = Pen(size, int(size * .5))
    s = size / 220
    for k in range(4):
        a = phase + k * math.pi / 2
        art.star(p, (110 + 80 * math.cos(a)) * s, (55 + 24 * math.sin(a)) * s, 15 * s, (255, 224, 80))
    return p.img()


def dizzy_spin(size=220):
    return [dizzy(size, k * math.pi / 8) for k in range(4)]


def ghost_cobra(size=420):
    """Faint cobra shadow standing behind a person."""
    img = cobra_hood(size, mood="cold", mouth="smirk")
    a = img.getchannel("A").point(lambda v: int(v * 0.35))
    img.putalpha(a)
    return img


def ripple(size=640):
    p = Pen(size, int(size * .22))
    s = size / 640
    p.ellipse((0, 40 * s, size, 140 * s), fill=(56, 132, 146))
    for k in range(6):
        x = 40 + k * 100
        p.arc((x * s, 50 * s, (x + 90) * s, 90 * s), 200, 340, (190, 230, 236), 5 * s)
    return p.img()


def cactus(size=380):
    s = size / 380
    p = Pen(size, int(440 * s))
    g, gl = (64, 150, 84), (96, 182, 104)
    p.rect((40 * s, 150 * s, 104 * s, 300 * s), fill=g, outline=OL, width=OW, r=int(32 * s))   # left arm
    p.rect((70 * s, 260 * s, 160 * s, 312 * s), fill=g, outline=OL, width=OW, r=int(24 * s))
    p.rect((276 * s, 110 * s, 340 * s, 250 * s), fill=g, outline=OL, width=OW, r=int(32 * s))  # right arm
    p.rect((220 * s, 210 * s, 310 * s, 262 * s), fill=g, outline=OL, width=OW, r=int(24 * s))
    p.rect((130 * s, 30 * s, 250 * s, 440 * s), fill=g, outline=OL, width=OW, r=int(58 * s))   # trunk
    p.rect((150 * s, 50 * s, 172 * s, 420 * s), fill=gl, r=int(10 * s))
    r = np.random.default_rng(9)
    for _ in range(46):
        x, y = r.uniform(140, 240), r.uniform(50, 420)
        if r.random() < .3:
            x, y = r.choice([r.uniform(46, 98), r.uniform(282, 334)]), r.uniform(160, 240)
        a = r.uniform(0, 2 * math.pi)
        p.line([(x * s, y * s), ((x + 14 * math.cos(a)) * s, (y + 14 * math.sin(a)) * s)], (250, 236, 200), 2.5 * s)
        p.circle((x + 14 * math.cos(a)) * s, (y + 14 * math.sin(a)) * s, 2.5 * s, fill=(220, 50, 50))
    return p.img()


def nest(size=380):
    s = size / 380
    p = Pen(size, int(150 * s))
    _e(p, (10 * s, 40 * s, 370 * s, 140 * s), (196, 142, 56))
    r = np.random.default_rng(3)
    for _ in range(70):
        x, y = r.uniform(20, 360), r.uniform(50, 132)
        a = r.uniform(-.5, .5)
        L = r.uniform(30, 70)
        p.line([(x * s, y * s), ((x + L * math.cos(a)) * s, (y + L * math.sin(a)) * s)],
               (236, 190, 86) if r.random() < .6 else (170, 116, 40), 3 * s)
    return p.img()


def spine_bits(size=260):
    p = Pen(size, int(size * .5))
    s = size / 260
    r = np.random.default_rng(5)
    for _ in range(14):
        x, y = r.uniform(20, 240), r.uniform(20, 110)
        a = r.uniform(0, 2 * math.pi)
        p.line([(x * s, y * s), ((x + 22 * math.cos(a)) * s, (y + 22 * math.sin(a)) * s)], (250, 236, 200), 3 * s)
        p.circle((x + 22 * math.cos(a)) * s, (y + 22 * math.sin(a)) * s, 3 * s, fill=(220, 50, 50))
    return p.img()


def bowl(size=200):
    s = size / 200
    p = Pen(size, int(130 * s))
    for k in range(18):
        x, y = 50 + (k * 37) % 100, 40 + (k * 13) % 26
        p.circle(x * s, y * s, 8 * s, fill=(240, 200, 80), outline=OL, width=2)
    p.d.chord([20 * s * art.SS, -10 * s * art.SS, 180 * s * art.SS, 120 * s * art.SS], 0, 180, fill=(170, 90, 50),
              outline=OL, width=OW * art.SS)
    return p.img()


def stone(size=160):
    s = size / 160
    p = Pen(size, size)
    p.poly([(20 * s, 110 * s), (40 * s, 40 * s), (100 * s, 20 * s), (145 * s, 70 * s), (130 * s, 135 * s), (50 * s, 145 * s)],
           fill=(146, 140, 170), outline=OL, width=OW)
    p.line([(60 * s, 60 * s), (90 * s, 50 * s)], (190, 186, 210), 6 * s)
    return p.img()


def tear(size=60):
    p = Pen(size, size)
    s = size / 60
    p.poly([(30 * s, 4 * s), (14 * s, 36 * s), (46 * s, 36 * s)], fill=TEAR)
    p.circle(30 * s, 38 * s, 16 * s, fill=TEAR)
    p.circle(24 * s, 34 * s, 4 * s, fill=(230, 245, 255))
    return p.img()


def dots(size=200):
    """'…' speech bubble for the silent cobra."""
    p = Pen(size, int(size * .7))
    s = size / 200
    p.rect((4 * s, 4 * s, 196 * s, 104 * s), fill=(255, 255, 255), outline=OL, width=4, r=int(40 * s))
    p.poly([(40 * s, 100 * s), (80 * s, 100 * s), (30 * s, 136 * s)], fill=(255, 255, 255))
    for x in (60, 100, 140):
        p.circle(x * s, 54 * s, 11 * s, fill=OL)
    return p.img()


def think(size=320, icon="herb"):
    p = Pen(size, size)
    s = size / 320
    p.circle(40 * s, 290 * s, 12 * s, fill=(255, 255, 255), outline=OL, width=3)
    p.circle(76 * s, 250 * s, 20 * s, fill=(255, 255, 255), outline=OL, width=3)
    p.circle(190 * s, 140 * s, 125 * s, fill=(255, 255, 255), outline=OL, width=4)
    if icon == "herb":
        leaves(p, 190 * s, 196 * s, 1.0 * s)
    return p.img()


def zzz(size=140):
    p = Pen(size, size)
    for i, (x, y, k) in enumerate(((30, 110, 28), (70, 70, 36), (110, 30, 44))):
        p.text((x * size / 140, y * size / 140), "Z", "ExtraBold", int(k * size / 140), (240, 236, 255))
    return p.img()


def hit(size=220):
    p = Pen(size, size)
    c = size / 2
    pts = []
    for k in range(16):
        a = k * math.pi / 8
        r = c * (0.95 if k % 2 == 0 else 0.5)
        pts.append((c + r * math.cos(a), c + r * math.sin(a)))
    p.poly(pts, fill=(255, 226, 90), outline=OL, width=4)
    return p.img()


def flash(size=400):
    return art.glow(size // 2, color=(255, 255, 255), strength=0.9)


def chip_icon(name, p, ox, oy):
    if name == "clock":
        p.circle(ox + 50, oy + 50, 38, fill=(255, 255, 255), outline=OL, width=6)
        p.line([(ox + 50, oy + 50), (ox + 50, oy + 26)], OL, 6)
        p.line([(ox + 50, oy + 50), (ox + 68, oy + 58)], OL, 6)
        return True
    if name == "dove":
        p.ellipse((ox + 14, oy + 36, ox + 80, oy + 72), fill=(255, 255, 255), outline=OL, width=4)
        p.circle(ox + 78, oy + 40, 14, fill=(255, 255, 255), outline=OL, width=4)
        p.poly([(ox + 90, oy + 38), (ox + 100, oy + 44), (ox + 90, oy + 46)], fill=BEAK)
        p.poly([(ox + 30, oy + 44), (ox + 50, oy + 8), (ox + 62, oy + 46)], fill=(230, 236, 246), outline=OL, width=3)
        leaves(p, ox + 96, oy + 54, 0.18)
        return True
    if name == "heart":
        p.circle(ox + 34, oy + 40, 22, fill=COMB)
        p.circle(ox + 66, oy + 40, 22, fill=COMB)
        p.poly([(ox + 13, oy + 48), (ox + 87, oy + 48), (ox + 50, oy + 90)], fill=COMB)
        return True
    return False


_orig_icon = art._icon


def _icon(name, p, ox, oy):
    if not chip_icon(name, p, ox, oy):
        _orig_icon(name, p, ox, oy)


art._icon = _icon


# --------------------------------------------------------------------- backgrounds
def _grad(p, y0, y1, c0, c1, step=8):
    c0, c1 = np.array(c0), np.array(c1)
    for y in range(y0, y1, step):
        c = tuple(int(v) for v in c0 + (c1 - c0) * (y - y0) / max(1, y1 - y0))
        p.rect((0, y, W, y + step), fill=c)


def _moon(p, x, y, r):
    p.im.alpha_composite(art.glow(int(r * 2.2), (255, 236, 200), .45).resize((int(r * 4.4 * art.SS),) * 2),
                         (int((x - r * 2.2) * art.SS), int((y - r * 2.2) * art.SS)))
    p.circle(x, y, r, fill=(252, 244, 222))
    for dx, dy, rr in ((-30, -20, 16), (25, 30, 12), (10, -40, 8)):
        p.circle(x + dx, y + dy, rr, fill=(238, 228, 204))


GROUND = 1260


def bg_desert(dark=False):
    p = Pen(W, H)
    top, hor = ((40, 26, 70), (130, 80, 130)) if not dark else ((24, 16, 44), (80, 46, 90))
    _grad(p, 0, 1060, top, hor)
    for x, y in ((120, 300), (300, 180), (980, 560), (640, 140), (200, 640), (760, 420), (430, 520)):
        art.star(p, x, y, 7, (255, 246, 220))
    _moon(p, 820, 380, 105)
    mesa = (96, 60, 104) if not dark else (60, 38, 72)
    p.poly([(0, 1060), (0, 900), (90, 880), (130, 940), (260, 950), (300, 1060)], fill=mesa)
    p.poly([(560, 1060), (620, 920), (780, 905), (830, 960), (1080, 950), (1080, 1060)], fill=mesa)
    _grad(p, 1040, H, (150, 88, 110) if not dark else (100, 58, 84), (110, 60, 90) if not dark else (70, 40, 66))
    r = np.random.default_rng(2)
    for _ in range(120):
        x, y = r.uniform(0, W), r.uniform(1080, H)
        p.ellipse((x - 8, y - 3, x + 8, y + 3), fill=(124, 72, 96) if not dark else (84, 48, 72))
    for x in (90, 980):
        p.poly([(x - 60, 1240), (x - 30, 1180), (x + 20, 1170), (x + 60, 1240)], fill=(110, 90, 130), outline=OL, width=4)
    return p.img()


def bg_hut():
    p = Pen(W, H)
    p.rect((0, 0, W, 1160), fill=(146, 82, 48))
    for x in range(0, W, 120):
        p.rect((x, 0, x + 6, 1160), fill=(110, 58, 32))
    for y in (300, 700):
        for x in range(60, W, 240):
            p.circle(x, y, 5, fill=(110, 58, 32))
    # round window with a moonlit view
    cx, cy, r = 360, 520, 200
    p.circle(cx, cy, r + 26, fill=(96, 52, 28), outline=OL, width=5)
    p.circle(cx, cy, r, fill=(70, 46, 100))
    p.circle(cx + 70, cy - 70, 46, fill=(252, 244, 222))
    p.poly([(cx - r, cy + 120), (cx - 60, cy + 10), (cx + 40, cy + 90), (cx + 120, cy + 30), (cx + r, cy + 120),
            (cx + r, cy + r), (cx - r, cy + r)], fill=(110, 70, 120))
    p.rect((cx - 6, cy - r, cx + 6, cy + r), fill=(96, 52, 28))
    p.rect((cx - r, cy - 6, cx + r, cy + 6), fill=(96, 52, 28))
    # shelf with pots + candle
    p.rect((640, 640, 1020, 664), fill=(96, 52, 28), outline=OL, width=4)
    for x, c in ((690, (190, 90, 50)), (780, (90, 130, 110)), (870, (200, 140, 60))):
        p.ellipse((x - 40, 560, x + 40, 640), fill=c, outline=OL, width=4)
        p.rect((x - 18, 548, x + 18, 566), fill=c, outline=OL, width=4)
    p.im.alpha_composite(art.glow(150, (255, 200, 110), .6).resize((300 * art.SS,) * 2), (810 * art.SS, 400 * art.SS))
    p.rect((948, 570, 972, 640), fill=(250, 240, 210), outline=OL, width=3)
    p.ellipse((950, 534, 970, 570), fill=(255, 190, 60))
    # plank floor
    p.rect((0, 1160, W, H), fill=(178, 104, 58))
    for y in range(1160, H, 70):
        p.rect((0, y, W, y + 5), fill=(130, 72, 38))
        off = (y // 70) % 2 * 150
        for x in range(off, W, 300):
            p.rect((x, y, x + 5, y + 70), fill=(130, 72, 38))
    return p.img()


def bg_mountain():
    p = Pen(W, H)
    _grad(p, 0, 1100, (70, 50, 100), (240, 150, 140))
    _moon(p, 820, 300, 80)
    for pts, c in (([(-100, 1100), (260, 520), (620, 1100)], (150, 96, 130)),
                   ([(300, 1100), (700, 420), (1180, 1100)], (170, 110, 140))):
        p.poly(pts, fill=c, outline=OL, width=4)
        tx, ty = pts[1]
        p.poly([(tx - 70, ty + 110), (tx, ty), (tx + 70, ty + 110), (tx + 30, ty + 90), (tx, ty + 120), (tx - 30, ty + 90)],
               fill=(250, 246, 250))
    p.rect((0, 1100, W, H), fill=(150, 92, 100))
    p.poly([(0, 1500), (1080, 900), (1080, 1060), (0, 1680)], fill=(200, 130, 80), outline=OL, width=5)  # path
    for k in range(10):
        x = 60 + k * 105
        y = 1500 - x * 600 / 1080
        p.poly([(x, y), (x + 30, y - 18), (x + 56, y)], fill=(170, 100, 60))
    return p.img()


def bg_river():
    p = Pen(W, H)
    _grad(p, 0, 980, (90, 70, 130), (246, 160, 130))
    _moon(p, 300, 420, 90)
    p.poly([(0, 980), (0, 880), (200, 860), (420, 920), (700, 870), (1080, 900), (1080, 980)], fill=(130, 90, 120))
    p.rect((0, 980, W, 1210), fill=(46, 112, 128))
    for y in (1010, 1060, 1110, 1160):
        for x in range((y * 7) % 160, W, 200):
            p.rect((x, y, x + 70, y + 6), fill=(110, 176, 186), r=3)
    p.rect((0, 1200, W, H), fill=(156, 96, 88))
    p.rect((0, 1200, W, 1216), fill=(120, 70, 70))
    r = np.random.default_rng(6)
    for _ in range(90):
        x, y = r.uniform(0, W), r.uniform(1240, H)
        p.ellipse((x - 8, y - 3, x + 8, y + 3), fill=(136, 82, 78))
    return p.img()


def bg_river_storm():
    p = Pen(W, H)
    _grad(p, 0, 900, (50, 56, 76), (110, 118, 136))
    for cx, cy, r in ((180, 300, 150), (420, 250, 190), (720, 320, 170), (960, 260, 150), (560, 420, 160)):
        p.circle(cx, cy, r, fill=(78, 84, 104))
        p.circle(cx + 40, cy + 40, r * 0.8, fill=(92, 98, 118))
    p.poly([(0, 900), (0, 820), (240, 800), (460, 850), (760, 800), (1080, 830), (1080, 900)], fill=(70, 66, 84))
    p.rect((0, 900, W, 1230), fill=(54, 88, 100))
    for y in range(930, 1220, 46):
        for x in range((y * 11) % 180, W, 210):
            p.arc((x, y - 14, x + 90, y + 14), 200, 340, (150, 186, 196), 6)
    p.rect((0, 1220, W, H), fill=(110, 82, 74))
    p.rect((0, 1220, W, 1236), fill=(86, 60, 56))
    r = np.random.default_rng(9)
    for _ in range(70):
        x, y = r.uniform(0, W), r.uniform(1260, H)
        p.ellipse((x - 26, y - 5, x + 26, y + 5), fill=(80, 110, 120))  # puddles
    return p.img()


def bg_doorstep_rain():
    im = art.BACKGROUNDS["doorstep"]().convert("RGB")
    arr = np.asarray(im, np.float32)
    arr[:350] = np.linspace([96, 102, 120], [140, 146, 160], 350)[:, None, :]  # overcast sky, no sun
    arr *= np.array([0.66, 0.7, 0.8])
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8)).convert("RGBA")


art.BACKGROUNDS.update({"river_storm": bg_river_storm, "doorstep_rain": bg_doorstep_rain})
art.BACKGROUNDS.update({"desert": bg_desert, "desert_dark": lambda: bg_desert(True), "hut": bg_hut,
                        "mountain": bg_mountain, "river": bg_river})

PROPS = {"hen": hen, "cobra_lying": cobra_lying, "cobra_crawl": cobra_crawl, "cobra_coiled": cobra_coiled, "cobra_hood": cobra_hood,
         "crocodile": crocodile, "ripple": ripple, "cactus": cactus, "nest": nest, "spine_bits": spine_bits,
         "bowl": bowl, "stone": stone, "tear": tear, "dots": dots, "think": think, "zzz": zzz, "hit": hit,
         "herb": herb, "flash": flash, "croc_snap": croc_snap, "splash_fx": splash_fx, "bubbles": bubbles,
         "dizzy_spin": dizzy_spin, "ghost_cobra": ghost_cobra, "croc_swim": croc_swim, "chick": chick,
         "chick_float": chick_float, "wave_roll": wave_roll, "umbrella": umbrella}
