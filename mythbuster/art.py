"""Flat vector-style illustrations drawn with Pillow (supersampled for smooth edges)."""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_DIR = os.path.join(ROOT, "assets", "fonts")
W, H = 1080, 1920
FLOOR = 1300          # y where the wall meets the floor in room scenes
SS = 2                # supersampling factor

ORANGE = (249, 115, 22)
TEAL = (22, 101, 92)
TEAL_BG = (19, 115, 108)
YELLOW = (255, 210, 63)
WHITE = (255, 255, 255)
INK = (30, 34, 48)
RED = (226, 54, 54)
SKIN = (122, 74, 46)
SKIN_D = (98, 58, 36)
MAROON = (138, 38, 66)
GOLD = (226, 166, 38)
GREEN = (24, 120, 96)
GREY_HAIR = (205, 205, 212)
TERRACOTTA = (182, 78, 44)


_FONTS = {}


def font(weight, size, latin=False):
    """Noto Sans Tamil for Tamil text, Poppins for pure Latin text (Noto Tamil has no Latin letters)."""
    key = (weight, size, latin)
    if key not in _FONTS:
        name = f"Poppins-{'Bold' if weight == 'SemiBold' else weight}.ttf" if latin else f"NotoSansTamil-{weight}.ttf"
        _FONTS[key] = ImageFont.truetype(os.path.join(FONT_DIR, name), size, layout_engine=ImageFont.Layout.RAQM)
    return _FONTS[key]


def is_latin(s):
    return not any("\u0b80" <= ch <= "\u0bff" for ch in s) and any(ch.isalpha() for ch in s)


class Pen:
    """Draw in 1x coordinates on a supersampled canvas; .img() returns the 1x RGBA image."""

    def __init__(self, w, h, fill=(0, 0, 0, 0)):
        self.w, self.h = w, h
        self.im = Image.new("RGBA", (w * SS, h * SS), fill)
        self.d = ImageDraw.Draw(self.im)

    @staticmethod
    def _p(pts):
        return [(x * SS, y * SS) for x, y in pts]

    def ellipse(self, box, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = box
        self.d.ellipse([x0 * SS, y0 * SS, x1 * SS, y1 * SS], fill=fill, outline=outline, width=width * SS)

    def circle(self, cx, cy, r, **kw):
        self.ellipse((cx - r, cy - r, cx + r, cy + r), **kw)

    def rect(self, box, fill=None, outline=None, width=1, r=0):
        x0, y0, x1, y1 = box
        b = [x0 * SS, y0 * SS, x1 * SS, y1 * SS]
        if r:
            self.d.rounded_rectangle(b, r * SS, fill=fill, outline=outline, width=width * SS)
        else:
            self.d.rectangle(b, fill=fill, outline=outline, width=width * SS)

    def poly(self, pts, fill=None, outline=None, width=1):
        self.d.polygon(self._p(pts), fill=fill, outline=outline, width=width * SS)

    def line(self, pts, fill, width, curve=True):
        self.d.line(self._p(pts), fill=fill, width=int(width * SS), joint="curve" if curve else None)
        for x, y in (pts[0], pts[-1]):  # round caps
            self.circle(x, y, width / 2, fill=fill)

    def arc(self, box, start, end, fill, width):
        x0, y0, x1, y1 = box
        self.d.arc([x0 * SS, y0 * SS, x1 * SS, y1 * SS], start, end, fill=fill, width=int(width * SS))

    def text(self, xy, s, fnt_w, size, fill, anchor="mm", stroke=0, stroke_fill=None):
        self.d.text((xy[0] * SS, xy[1] * SS), s, font=font(fnt_w, size * SS, is_latin(s)), fill=fill, anchor=anchor,
                    stroke_width=stroke * SS, stroke_fill=stroke_fill)

    def textlen(self, s, fnt_w, size):
        return self.d.textlength(s, font=font(fnt_w, size * SS, is_latin(s))) / SS

    def img(self):
        return self.im.resize((self.w, self.h), Image.LANCZOS)


# --------------------------------------------------------------------- rich text
def parse_marked(s):
    """'இது {நம்ம} முன்னோர்கள்' -> [(word, highlighted)]"""
    import re
    s = re.sub(r"\{([^}]*)\}([^\s{]+)", r"{\1\2}", s)  # "{என்ன தப்பு}னு" -> "{என்ன தப்புனு}"
    out, hl = [], False
    for tok in s.replace("{", " { ").replace("}", " } ").split():
        if tok == "{":
            hl = True
        elif tok == "}":
            hl = False
        elif out and all(not ch.isalnum() and not ("\u0b80" <= ch <= "\u0bff") for ch in tok):
            out[-1] = (out[-1][0] + tok, out[-1][1])  # stray punctuation sticks to the word before
        else:
            out.append((tok, hl))
    return out


def rich_lines(pen, words, weight, size, max_w):
    lines, cur = [], []
    for w in words:
        trial = " ".join(x for x, _ in cur + [w])
        if cur and pen.textlen(trial, weight, size) > max_w:
            lines.append(cur)
            cur = [w]
        else:
            cur.append(w)
    if cur:
        lines.append(cur)
    return lines


def draw_rich(pen, cx, cy, words, weight, size, max_w, color, hl_color, line_h=1.3, stroke=0,
              stroke_fill=None):
    lines = rich_lines(pen, words, weight, size, max_w)
    lh = size * line_h
    y = cy - (len(lines) - 1) * lh / 2
    sp = pen.textlen(" ", weight, size)
    for ln in lines:
        widths = [pen.textlen(w, weight, size) for w, _ in ln]
        x = cx - (sum(widths) + sp * (len(ln) - 1)) / 2
        for (w, hl), ww in zip(ln, widths):
            pen.text((x, y), w, weight, size, hl_color if hl else color, anchor="lm", stroke=stroke,
                     stroke_fill=stroke_fill)
            x += ww + sp
        y += lh
    return len(lines)


# --------------------------------------------------------------------- characters
def _face(p, cx, cy, r, glasses=False):
    p.circle(cx - r * .32, cy + r * .05, r * .07, fill=INK)
    p.circle(cx + r * .32, cy + r * .05, r * .07, fill=INK)
    if glasses:
        for dx in (-.32, .32):
            p.circle(cx + r * dx, cy + r * .05, r * .26, outline=(60, 50, 50), width=3)
        p.line([(cx - r * .06, cy + r * .05), (cx + r * .06, cy + r * .05)], (60, 50, 50), 3)
    p.arc((cx - r * .3, cy + r * .2, cx + r * .3, cy + r * .6), 20, 160, (70, 30, 25), 4)


def _arm(p, shoulder, hand, color, sleeve=None, sleeve_len=0.35):
    p.line([shoulder, hand], SKIN, 26)
    p.circle(hand[0], hand[1], 17, fill=SKIN)
    if sleeve:
        sx = shoulder[0] + (hand[0] - shoulder[0]) * sleeve_len
        sy = shoulder[1] + (hand[1] - shoulder[1]) * sleeve_len
        p.line([shoulder, (sx, sy)], sleeve, 34)


def patti(pose="stand"):
    p = Pen(420, 800)
    cx = 210
    # arms behind body
    if pose == "point":
        _arm(p, (285, 250), (395, 170), SKIN, GREEN, .25)
    else:
        _arm(p, (285, 250), (330, 470), SKIN, GREEN, .25)
    _arm(p, (135, 250), (95, 470), SKIN, GREEN, .25)
    # saree skirt
    p.poly([(140, 380), (280, 380), (310, 770), (110, 770)], fill=MAROON)
    p.rect((110, 735, 310, 770), fill=GOLD)
    # blouse / torso
    p.rect((135, 225, 285, 400), fill=GREEN, r=30)
    p.rect((150, 330, 270, 400), fill=SKIN)  # midriff
    p.poly([(140, 380), (280, 380), (282, 410), (138, 410)], fill=MAROON)
    # pallu across chest
    p.poly([(240, 225), (285, 235), (180, 600), (140, 585)], fill=MAROON)
    p.line([(262, 228), (160, 595)], GOLD, 12)
    # neck + head
    p.rect((192, 185, 228, 235), fill=SKIN)
    p.ellipse((140, 60, 280, 175), fill=GREY_HAIR)
    p.circle(210, 62, 32, fill=GREY_HAIR)
    p.ellipse((150, 80, 270, 205), fill=SKIN)
    p.ellipse((150, 70, 270, 120), fill=GREY_HAIR)
    p.circle(210, 120, 7, fill=RED)
    _face(p, cx, 148, 58, glasses=True)
    # feet
    p.ellipse((140, 762, 200, 785), fill=SKIN_D)
    p.ellipse((220, 762, 280, 785), fill=SKIN_D)
    return p.img()


def thatha(pose="stand"):
    p = Pen(420, 800)
    shirt = (246, 246, 240)
    if pose == "point":
        _arm(p, (280, 245), (400, 170), SKIN, shirt, .45)
    else:
        _arm(p, (280, 245), (320, 470), SKIN, shirt, .45)
    _arm(p, (140, 245), (100, 470), SKIN, shirt, .45)
    # veshti
    p.poly([(140, 450), (280, 450), (295, 765), (125, 765)], fill=(250, 250, 246))
    p.line([(210, 470), (205, 765)], (225, 225, 220), 4)
    p.rect((125, 735, 295, 752), fill=GOLD)
    # shirt
    p.rect((135, 220, 285, 470), fill=shirt, r=28)
    # towel
    p.poly([(150, 222), (192, 222), (285, 440), (250, 455)], fill=GREEN)
    # head
    p.rect((192, 185, 228, 230), fill=SKIN)
    p.ellipse((148, 75, 272, 205), fill=SKIN)
    p.ellipse((140, 115, 168, 170), fill=GREY_HAIR)
    p.ellipse((252, 115, 280, 170), fill=GREY_HAIR)
    for i in range(3):
        p.line([(185, 98 + i * 10), (235, 98 + i * 10)], WHITE, 4)
    p.circle(210, 118, 5, fill=RED)
    _face(p, 210, 140, 60)
    p.ellipse((176, 166, 244, 186), fill=WHITE)  # moustache
    p.ellipse((165, 172, 255, 214), fill=(235, 235, 235))  # beard
    p.ellipse((190, 176, 230, 192), fill=SKIN)
    p.ellipse((140, 755, 200, 780), fill=SKIN_D)
    p.ellipse((220, 755, 280, 780), fill=SKIN_D)
    return p.img()


def boy(holding=None):
    p = Pen(420, 800)
    tee, shorts = (251, 128, 36), (30, 110, 150)
    # legs
    p.rect((168, 560, 200, 770), fill=SKIN, r=14)
    p.rect((220, 560, 252, 770), fill=SKIN, r=14)
    p.rect((150, 470, 270, 600), fill=shorts, r=18)
    if holding:
        _arm(p, (270, 330), (300, 420), SKIN, tee, .35)
    else:
        _arm(p, (270, 330), (300, 520), SKIN, tee, .3)
    _arm(p, (150, 330), (120, 520), SKIN, tee, .3)
    p.rect((145, 310, 275, 500), fill=tee, r=30)
    p.rect((192, 280, 228, 320), fill=SKIN)
    p.ellipse((145, 150, 275, 300), fill=SKIN)
    p.ellipse((140, 140, 280, 220), fill=(28, 24, 26))
    p.ellipse((140, 160, 170, 230), fill=(28, 24, 26))
    _face(p, 210, 238, 60)
    p.ellipse((150, 760, 205, 785), fill=SKIN_D)
    p.ellipse((215, 760, 270, 785), fill=SKIN_D)
    img = p.img()
    if holding:
        tool = holding(70)
        img.alpha_composite(tool.rotate(25, expand=True), (300 - 45, 360))
    return img


def baby():
    p = Pen(360, 260)
    p.rect((110, 160, 150, 245), fill=SKIN, r=18)   # back arm
    p.rect((240, 150, 280, 240), fill=SKIN, r=18)   # back leg
    p.ellipse((90, 90, 300, 200), fill=(255, 220, 90))  # body (yellow onesie)
    p.rect((70, 170, 110, 245), fill=SKIN, r=18)
    p.rect((280, 160, 320, 240), fill=SKIN, r=18)
    p.circle(80, 110, 62, fill=SKIN)
    p.ellipse((30, 55, 120, 95), fill=(28, 24, 26))
    _face(p, 70, 115, 45)
    return p.img()


# --------------------------------------------------------------------- props
def clipper(size=260, crossed=False, card=False):
    p = Pen(size, size)
    s = size / 260
    if card:
        p.rect((14 * s, 30 * s, 246 * s, 246 * s), fill=(0, 0, 0, 50), r=int(28 * s))
        p.rect((10 * s, 20 * s, 250 * s, 236 * s), fill=WHITE, r=int(28 * s))
        p.rect((10 * s, 20 * s, 250 * s, 62 * s), fill=RED, r=int(28 * s))
        p.rect((10 * s, 44 * s, 250 * s, 62 * s), fill=RED)
        p.text((130 * s, 41 * s), "இரவு", "Bold", int(26 * s), WHITE)
        p.circle(70 * s, 20 * s, 8 * s, fill=INK)
        p.circle(190 * s, 20 * s, 8 * s, fill=INK)
    metal, dark = (196, 202, 214), (128, 134, 150)
    p.rect((30 * s, 120 * s, 230 * s, 150 * s), fill=metal, r=int(14 * s))
    p.poly([(30 * s, 120 * s), (230 * s, 112 * s), (230 * s, 128 * s), (30 * s, 132 * s)], fill=dark)
    p.rect((30 * s, 150 * s, 230 * s, 178 * s), fill=metal, r=int(14 * s))
    p.poly([(60 * s, 100 * s), (220 * s, 70 * s), (230 * s, 86 * s), (70 * s, 116 * s)], fill=(160, 166, 180))
    p.circle(70 * s, 112 * s, 12 * s, fill=dark)
    p.rect((210 * s, 118 * s, 238 * s, 182 * s), fill=dark, r=int(8 * s))
    if crossed:
        cross(p, size)
    return p.img()


def cross(p, size, color=RED, width=None):
    w = width or size * .07
    p.line([(size * .12, size * .12), (size * .88, size * .88)], color, w)
    p.line([(size * .88, size * .12), (size * .12, size * .88)], color, w)


def knife(size=300):
    p = Pen(size, size)
    s = size / 300
    p.poly([(40 * s, 170 * s), (200 * s, 110 * s), (270 * s, 95 * s), (215 * s, 150 * s), (60 * s, 195 * s)],
           fill=(208, 214, 224))
    p.line([(60 * s, 186 * s), (230 * s, 120 * s)], (240, 244, 250), 4 * s)
    p.poly([(40 * s, 170 * s), (60 * s, 195 * s), (20 * s, 235 * s), (5 * s, 215 * s)], fill=(120, 72, 36))
    p.circle(30 * s, 210 * s, 5 * s, fill=(220, 190, 120))
    return p.img()


def lamp(size=300, flame_scale=1.0):
    """Clay agal vilakku with flame."""
    p = Pen(size, size)
    s = size / 300
    p.ellipse((40 * s, 180 * s, 260 * s, 280 * s), fill=(150, 72, 40))
    p.ellipse((40 * s, 175 * s, 260 * s, 225 * s), fill=(186, 96, 52))
    p.ellipse((60 * s, 185 * s, 240 * s, 218 * s), fill=(120, 60, 30))
    p.poly([(240 * s, 195 * s), (285 * s, 188 * s), (250 * s, 215 * s)], fill=(186, 96, 52))
    fx, fy = 265 * s, 185 * s
    fh = 120 * s * flame_scale
    p.poly([(fx, fy - fh), (fx + 26 * s, fy - fh * .35), (fx + 18 * s, fy), (fx - 18 * s, fy),
            (fx - 26 * s, fy - fh * .35)], fill=(255, 170, 40))
    p.ellipse((fx - 26 * s, fy - fh * .55, fx + 26 * s, fy + 6 * s), fill=(255, 170, 40))
    p.ellipse((fx - 13 * s, fy - fh * .45, fx + 13 * s, fy), fill=(255, 236, 140))
    return p.img()


def plate(size=280):
    p = Pen(size, int(size * .6))
    s = size / 280
    p.ellipse((10 * s, 40 * s, 270 * s, 160 * s), fill=(170, 176, 188))
    p.ellipse((30 * s, 50 * s, 250 * s, 145 * s), fill=(214, 220, 230))
    p.ellipse((70 * s, 35 * s, 210 * s, 120 * s), fill=WHITE)
    for i in range(14):
        a = i * 2.4
        p.ellipse((90 * s + 50 * s * math.cos(a) * .9 + 40 * s, 50 * s + 20 * s * math.sin(a) + 20 * s,
                   90 * s + 50 * s * math.cos(a) * .9 + 52 * s, 50 * s + 20 * s * math.sin(a) + 26 * s),
                  fill=(236, 236, 228))
    p.ellipse((170 * s, 80 * s, 230 * s, 125 * s), fill=(232, 176, 50))  # sambar/kootu
    return p.img()


def question(size=300):
    p = Pen(size, size)
    p.text((size / 2, size / 2), "?", "ExtraBold", int(size * .9), ORANGE, stroke=10, stroke_fill=WHITE)
    return p.img()


def warning(size=150):
    p = Pen(size, size)
    p.poly([(size / 2, 8), (size - 8, size - 14), (8, size - 14)], fill=YELLOW)
    p.poly([(size / 2, 8), (size - 8, size - 14), (8, size - 14)], outline=INK, width=6)
    p.text((size / 2, size * .62), "!", "ExtraBold", int(size * .55), INK)
    return p.img()


def nail_bits(size=220):
    p = Pen(size, size)
    pts = [(40, 60), (150, 40), (100, 130), (180, 150), (50, 170)]
    for i, (x, y) in enumerate(pts):
        a = i * 70
        p.arc((x - 18, y - 12, x + 18, y + 12), a, a + 160, (250, 238, 220), 6)
    for x, y in [(80, 30), (195, 95), (20, 120)]:
        star(p, x, y, 12, YELLOW)
    return p.img()


def star(p, cx, cy, r, fill):
    pts = []
    for i in range(8):
        a = math.pi / 4 * i - math.pi / 2
        rr = r if i % 2 == 0 else r * .35
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    p.poly(pts, fill=fill)


# icons for the round "chip" badges (drawn into a 100x100 box)
def _icon(name, p, ox, oy):
    def P(x, y):
        return (ox + x, oy + y)
    if name == "shield":
        p.poly([P(50, 8), P(88, 22), P(82, 62), P(50, 92), P(18, 62), P(12, 22)], fill=(30, 140, 220))
        p.line([P(32, 50), P(46, 64), P(70, 36)], WHITE, 9)
    elif name == "clean":
        star(p, ox + 46, oy + 52, 36, (40, 180, 230))
        star(p, ox + 78, oy + 22, 14, YELLOW)
        star(p, ox + 20, oy + 22, 10, YELLOW)
    elif name == "baby":
        p.circle(ox + 50, oy + 40, 26, fill=SKIN)
        p.ellipse((ox + 24, oy + 64, ox + 76, oy + 96), fill=(255, 196, 210))
        p.circle(ox + 40, oy + 40, 4, fill=INK)
        p.circle(ox + 60, oy + 40, 4, fill=INK)
        p.ellipse((ox + 34, oy + 10, ox + 66, oy + 24), fill=(28, 24, 26))
    elif name == "bulb_x":
        p.circle(ox + 50, oy + 40, 28, fill=YELLOW)
        p.rect((ox + 38, oy + 64, ox + 62, oy + 84), fill=(150, 150, 160), r=4)
        p.line([P(14, 14), P(86, 86)], RED, 9)
    elif name == "clip_x":
        p.im.alpha_composite(clipper(100 * SS).resize((90 * SS, 90 * SS)), (int((ox + 5) * SS), int((oy + 5) * SS)))
        p.line([P(14, 14), P(86, 86)], RED, 9)
    elif name == "knife":
        p.im.alpha_composite(knife(96 * SS), (int((ox + 2) * SS), int(oy * SS)))
    elif name == "eye_x":
        p.ellipse((ox + 10, oy + 28, ox + 90, oy + 72), fill=WHITE, outline=INK, width=5)
        p.circle(ox + 50, oy + 50, 16, fill=INK)
        p.line([P(14, 14), P(86, 86)], RED, 9)
    elif name == "plate":
        p.im.alpha_composite(plate(96 * SS), (int((ox + 2) * SS), int((oy + 20) * SS)))
    elif name == "hand":
        p.rect((ox + 30, oy + 30, ox + 70, oy + 92), fill=SKIN, r=16)
        for i, h in enumerate([42, 52, 48, 38]):
            p.rect((ox + 28 + i * 11, oy + 70 - h - 10, ox + 38 + i * 11, oy + 50), fill=SKIN, r=5)
        p.circle(ox + 64, oy + 24, 10, fill=RED)


def chip(icon, label, size=170):
    """Round white badge with an icon and a dark label pill underneath (like 'வயல்?')."""
    lw0 = Pen(10, 10).textlen(label, "Bold", 28) + 70 if label else 0
    cw = int(max(size + 60, lw0))
    p = Pen(cw, size + 70)
    cx = cw / 2
    p.circle(cx, size / 2 + 6, size / 2, fill=(0, 0, 0, 50))
    p.circle(cx, size / 2, size / 2, fill=WHITE)
    _icon(icon, p, cx - 50 * size / 170, size / 2 - 50 * size / 170)
    if label:
        lw = p.textlen(label, "Bold", 28) + 30
        p.rect((cx - lw / 2, size - 6, cx + lw / 2, size + 40), fill=TEAL, r=22)
        p.text((cx, size + 17), label, "Bold", 28, WHITE)
    return p.img()


def bubble(text, width=520, tail="left"):
    words = parse_marked(text)
    probe = Pen(10, 10)
    n = len(rich_lines(probe, words, "Bold", 40, width - 60))
    h = 60 + n * 54
    p = Pen(width, h + 50)
    p.rect((4, 8, width - 4, h + 8), fill=(0, 0, 0, 40), r=34)
    p.rect((0, 0, width - 8, h), fill=WHITE, r=34)
    if tail == "left":
        p.poly([(90, h - 4), (150, h - 4), (80, h + 46)], fill=WHITE)
    else:
        p.poly([(width - 98, h - 4), (width - 158, h - 4), (width - 88, h + 46)], fill=WHITE)
    draw_rich(p, (width - 8) / 2, h / 2, words, "Bold", 40, width - 60, INK, (230, 90, 20))
    return p.img()


def reason_stamp(n, size=300):
    p = Pen(size, size)
    p.circle(size / 2, size / 2, size / 2 - 4, fill=ORANGE)
    r = size / 2 - 22
    for i in range(36):
        a0 = i * 10
        p.arc((size / 2 - r, size / 2 - r, size / 2 + r, size / 2 + r), a0, a0 + 6, WHITE, 5)
    p.text((size / 2, size * .3), "காரணம்", "Bold", int(size * .11), WHITE)
    p.text((size / 2, size * .58), str(n), "ExtraBold", int(size * .42), WHITE)
    return p.img()


def number_badge(n, size=88):
    p = Pen(size, size)
    p.circle(size / 2, size / 2, size / 2 - 2, fill=ORANGE)
    p.circle(size / 2, size / 2, size / 2 - 8, outline=WHITE, width=3)
    p.text((size / 2, size * .5), str(n), "ExtraBold", int(size * .5), WHITE)
    return p.img()


def brand_tag():
    p = Pen(460, 70)
    a = "BREAKING DIGITAL "
    wa = p.textlen(a, "ExtraBold", 26)
    wb = p.textlen("TAMIL", "ExtraBold", 26)
    p.rect((0, 6, wa + wb + 44, 62), fill=(0, 0, 0, 50), r=28)
    p.rect((0, 0, wa + wb + 44, 56), fill=ORANGE, r=28)
    p.text((22, 28), a, "ExtraBold", 26, WHITE, anchor="lm")
    p.text((22 + wa, 28), "TAMIL", "ExtraBold", 26, INK, anchor="lm")
    return p.img()


def topic_pill(text):
    words = parse_marked(text)
    p0 = Pen(10, 10)
    tw = p0.textlen(" ".join(w for w, _ in words), "ExtraBold", 44)
    w = int(min(980, tw + 90))
    p = Pen(w, 112)
    p.rect((0, 8, w, 108), fill=(0, 0, 0, 70), r=20)
    p.rect((0, 0, w, 100), fill=TEAL, r=20)
    p.rect((4, 4, w - 4, 96), outline=(255, 255, 255, 230), width=4, r=17)
    draw_rich(p, w / 2, 50, words, "ExtraBold", 44, w - 60, WHITE, YELLOW)
    return p.img()


def caption(text):
    words = parse_marked(text)
    p = Pen(W, 300)
    draw_rich(p, W / 2, 150, words, "ExtraBold", 74, W - 140, WHITE, YELLOW, line_h=1.22, stroke=9,
              stroke_fill=(40, 20, 20))
    return p.img()


# --------------------------------------------------------------------- backgrounds
def _kolam(p, cx, cy, color=(255, 240, 225)):
    for dy in (-110, 110):
        for i in range(-3, 4):
            p.circle(cx + i * 42, cy + dy, 5, fill=color)
    for k in range(4):
        a = k * math.pi / 4
        dx, dy = math.cos(a) * 70, math.sin(a) * 70
        pts = []
        for t in np.linspace(0, 2 * math.pi, 40):
            u, v = math.cos(t) * 78, math.sin(t) * 26
            pts.append((cx + u * math.cos(a) - v * math.sin(a), cy + u * math.sin(a) + v * math.cos(a)))
        p.line(pts + [pts[0]], color, 5)
    p.circle(cx, cy, 16, outline=color, width=5)


def _room(p, wall, dado, floor, night=False, door=True, window=True):
    p.rect((0, 0, W, FLOOR), fill=wall)
    p.rect((0, FLOOR - 230, W, FLOOR), fill=dado)
    p.rect((0, FLOOR - 236, W, FLOOR - 224), fill=tuple(max(0, c - 25) for c in dado))
    p.rect((0, FLOOR, W, H), fill=floor)
    p.rect((0, FLOOR, W, FLOOR + 14), fill=tuple(max(0, c - 35) for c in floor))
    if window:
        p.rect((100, 620, 330, 900), fill=(110, 62, 34))
        sky = (24, 34, 74) if night else (40, 92, 110)
        p.rect((116, 636, 314, 884), fill=sky)
        if night:
            p.circle(250, 700, 34, fill=(250, 240, 200))
            p.circle(266, 690, 30, fill=sky)
            for x, y in [(150, 670), (190, 760), (290, 800), (160, 840)]:
                star(p, x, y, 8, (250, 240, 200))
        for i in range(6):
            p.rect((128 + i * 33, 636, 136 + i * 33, 884), fill=GOLD if not night else (160, 130, 60))
        p.rect((90, 900, 340, 920), fill=(130, 76, 40))
    if door:
        p.rect((560, 440, 860, FLOOR), fill=(96, 52, 26))
        p.rect((580, 460, 840, FLOOR), fill=(60, 32, 18) if night else (40, 24, 14))
        p.rect((690, 460, 840, FLOOR), fill=(126, 70, 34))
        for y in range(520, FLOOR - 40, 120):
            p.circle(720, y, 5, fill=GOLD)
            p.circle(810, y, 5, fill=GOLD)
        for i in range(8):  # mango-leaf thoranam
            x = 590 + i * 34
            p.poly([(x, 450), (x + 14, 450), (x + 7, 520)], fill=(60, 150, 70))


def bg_home(night=False):
    p = Pen(W, H)
    if night:
        _room(p, (92, 82, 120), (78, 66, 100), (120, 56, 40), night=True)
    else:
        _room(p, (246, 226, 190), (235, 205, 160), TERRACOTTA)
    _kolam(p, W / 2, 1720)
    return p.img()


def bg_dark():
    p = Pen(W, H)
    _room(p, (44, 48, 62), (38, 40, 52), (70, 40, 32), night=True, door=False)
    _kolam(p, W / 2, 1720, (200, 170, 150))
    return p.img()


def bg_kitchen():
    p = Pen(W, H)
    _room(p, (240, 220, 178), (226, 196, 150), TERRACOTTA, door=False, window=False)
    p.rect((80, 560, 1000, 584), fill=(120, 66, 34))  # shelf
    for i, (x, c) in enumerate([(160, (196, 110, 50)), (300, (200, 204, 214)), (440, (176, 90, 40)),
                                (640, (200, 204, 214)), (800, (196, 110, 50)), (920, (176, 90, 40))]):
        r = 52 if i % 2 == 0 else 42
        p.ellipse((x - r, 560 - r * 1.7, x + r, 560), fill=c)
        p.rect((x - r * .45, 560 - r * 1.9, x + r * .45, 560 - r * 1.5), fill=c)
    p.rect((60, 1060, 1020, FLOOR), fill=(130, 80, 50))  # low wooden plank
    _kolam(p, W / 2, 1720)
    return p.img()


def bg_floor():
    """Lower horizon so the mat, plate and crawling baby sit on the floor."""
    p = Pen(W, H)
    p.rect((0, 0, W, 760), fill=(92, 82, 120))
    p.rect((0, 560, W, 760), fill=(78, 66, 100))
    p.rect((0, 760, W, H), fill=(140, 62, 40))
    p.rect((0, 760, W, 772), fill=(110, 48, 30))
    p.poly([(140, 840), (940, 840), (1040, 1220), (40, 1220)], fill=(214, 182, 110))  # mat
    for i in range(1, 9):
        y = 840 + i * 42
        k = (y - 840) / 380
        p.line([(140 - 100 * k, y), (940 + 100 * k, y)], (190, 156, 90), 4)
    p.rect((0, 1300, W, H), fill=(140, 62, 40))
    _kolam(p, W / 2, 1720)
    return p.img()


def bg_outro():
    p = Pen(W, H, fill=TEAL_BG + (255,))
    for y in range(40, H, 46):
        for x in range(20, W, 46):
            p.circle(x, y, 2.4, fill=(60, 150, 142))
    return p.img()


BACKGROUNDS = {"home": lambda: bg_home(False), "home_night": lambda: bg_home(True), "dark": bg_dark,
               "kitchen": bg_kitchen, "floor": bg_floor, "outro": bg_outro}


def outro_card():
    p = Pen(W, 900)
    p.circle(W / 2, 260, 230, fill=(0, 0, 0, 40))
    p.circle(W / 2, 250, 230, fill=ORANGE)
    p.poly([(600, 90), (440, 290), (530, 290), (470, 420), (650, 210), (555, 210), (610, 90)], fill=YELLOW)
    p.text((W / 2, 580), "BREAKING DIGITAL", "ExtraBold", 92, WHITE)
    p.text((W / 2, 690), "TAMIL", "ExtraBold", 92, YELLOW)
    p.rect((W / 2 - 150, 780, W / 2 + 150, 870), fill=WHITE, r=45)
    p.text((W / 2, 825), "+ Follow", "ExtraBold", 44, TEAL)
    return p.img()


def glow(radius, color=(255, 190, 90), strength=0.7):
    s = radius * 2
    y, x = np.mgrid[0:s, 0:s]
    d = np.sqrt((x - radius) ** 2 + (y - radius) ** 2) / radius
    a = np.clip(1 - d, 0, 1) ** 2 * 255 * strength
    arr = np.zeros((s, s, 4), np.uint8)
    arr[..., :3] = color
    arr[..., 3] = a.astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def vignette(strength=0.75):
    y, x = np.mgrid[0:H, 0:W]
    d = np.sqrt(((x - W / 2) / (W * .6)) ** 2 + ((y - 900) / (H * .45)) ** 2)
    a = np.clip(d, 0, 1) ** 1.5 * 255 * strength
    arr = np.zeros((H, W, 4), np.uint8)
    arr[..., 3] = a.astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


# --------------------------------------------------------------------- props for "sweeping at night"
def broom(size=300, crossed=False, card=False):
    """Traditional Tamil grass broom (thudaippam): tied bundle with fanned strands."""
    p = Pen(size, size)
    s = size / 300
    if card:
        p.rect((14 * s, 30 * s, 286 * s, 290 * s), fill=(0, 0, 0, 50), r=int(30 * s))
        p.rect((10 * s, 20 * s, 290 * s, 280 * s), fill=WHITE, r=int(30 * s))
        p.rect((10 * s, 20 * s, 290 * s, 68 * s), fill=RED, r=int(30 * s))
        p.rect((10 * s, 48 * s, 290 * s, 68 * s), fill=RED)
        p.text((150 * s, 44 * s), "இரவு", "Bold", int(28 * s), WHITE)
        p.circle(80 * s, 20 * s, 9 * s, fill=INK)
        p.circle(220 * s, 20 * s, 9 * s, fill=INK)
        ox, oy, k = 0, 30 * s, 0.8
    else:
        ox, oy, k = 0, 0, 1.0

    def P(x, y):
        return (ox + (150 + (x - 150) * k) * s, oy + (150 + (y - 150) * k) * s)
    straw, straw_d = (222, 184, 102), (186, 146, 70)
    for i in range(23):  # fanned strands
        t = i / 22
        x_end = 60 + 180 * t
        p.line([P(140 + 20 * t, 120), P(x_end, 270)], straw_d if i % 3 == 0 else straw, 6 * s * k)
    p.poly([P(132, 40), P(168, 40), P(176, 130), P(124, 130)], fill=straw)  # handle bundle
    for y in (60, 95, 122):
        p.rect((P(122, y)[0], P(122, y)[1], P(178, y + 12)[0], P(178, y + 12)[1]), fill=RED)
    if crossed:
        cross(p, size)
    return p.img()


def crumbs(size=260):
    p = Pen(size, int(size * .5))
    s = size / 260
    brown, light = (196, 132, 58), (226, 170, 90)
    for cx, cy, r in [(60, 70, 26), (150, 85, 30), (215, 60, 18)]:
        for k in range(3):  # spiral-ish murukku
            p.circle(cx * s, cy * s, (r - k * 8) * s, outline=brown if k % 2 == 0 else light, width=int(7 * s))
    for x, y in [(20, 100), (100, 110), (110, 40), (190, 115), (245, 95), (30, 40), (250, 30)]:
        p.circle(x * s, y * s, 5 * s, fill=brown)
    return p.img()


def jewels(size=300):
    p = Pen(size, int(size * .6))
    s = size / 300
    gold, gold_d = (246, 196, 50), (200, 146, 20)
    # jimikki earring
    p.circle(60 * s, 40 * s, 14 * s, outline=gold, width=int(6 * s))
    p.poly([(60 * s, 50 * s), (30 * s, 110 * s), (90 * s, 110 * s)], fill=gold)
    p.ellipse((26 * s, 100 * s, 94 * s, 125 * s), fill=gold_d)
    for i in range(5):
        p.circle((34 + i * 13) * s, 130 * s, 5 * s, fill=(240, 240, 250))
    # ring with red stone
    p.circle(160 * s, 105 * s, 34 * s, outline=gold, width=int(11 * s))
    p.ellipse((143 * s, 52 * s, 177 * s, 82 * s), fill=RED)
    p.ellipse((150 * s, 56 * s, 162 * s, 66 * s), fill=(255, 160, 160))
    # coins
    for x, y in [(245, 120), (265, 95)]:
        p.circle(x * s, y * s, 28 * s, fill=gold_d)
        p.circle(x * s, y * s, 22 * s, fill=gold)
        p.circle(x * s, y * s, 12 * s, outline=gold_d, width=int(3 * s))
    for x, y in [(110, 30), (285, 50), (200, 150)]:
        star(p, x * s, y * s, 12 * s, (255, 250, 210))
    return p.img()


def scorpion(size=280):
    p = Pen(size, int(size * .8))
    s = size / 280
    c, cd = (58, 40, 34), (90, 62, 50)
    for side in (-1, 1):  # legs
        for i in range(4):
            x = 120 + i * 22
            p.line([(x * s, 150 * s), ((x - 10) * s, (150 + side * 45) * s), ((x - 24) * s, (150 + side * 62) * s)],
                   c, 6 * s)
    p.ellipse((90 * s, 120 * s, 220 * s, 180 * s), fill=c)
    p.ellipse((100 * s, 128 * s, 210 * s, 150 * s), fill=cd)
    for side in (-1, 1):  # pincers
        p.line([(100 * s, (150 + side * 15) * s), (55 * s, (150 + side * 45) * s)], c, 10 * s)
        p.ellipse((18 * s, (150 + side * 45 - 18) * s, 66 * s, (150 + side * 45 + 18) * s), fill=c)
        p.poly([(22 * s, (150 + side * 45) * s), (0, (150 + side * 38) * s), (10 * s, (150 + side * 52) * s)], fill=c)
    pts = [(215, 150), (245, 130), (262, 95), (255, 60), (230, 40), (205, 52)]  # curled tail
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        p.line([(x0 * s, y0 * s), (x1 * s, y1 * s)], c, (26 - i * 3) * s)
    p.poly([(205 * s, 52 * s), (185 * s, 70 * s), (200 * s, 40 * s)], fill=RED)  # stinger
    return p.img()


def centipede(size=300):
    p = Pen(size, int(size * .5))
    s = size / 300
    c, legs = (170, 60, 30), (110, 40, 20)
    pts = [(30 + i * 22, 75 + 22 * math.sin(i * .8)) for i in range(12)]
    for i, (x, y) in enumerate(pts):
        for side in (-1, 1):
            p.line([(x * s, y * s), ((x - 6) * s, (y + side * 30) * s)], legs, 4 * s)
    for i, (x, y) in enumerate(pts):
        p.circle(x * s, y * s, (15 if i else 17) * s, fill=c if i % 2 else (190, 76, 40))
    hx, hy = pts[-1]
    p.line([(hx * s, hy * s), ((hx + 30) * s, (hy - 25) * s)], legs, 4 * s)
    p.line([(hx * s, hy * s), ((hx + 32) * s, (hy + 18) * s)], legs, 4 * s)
    return p.img()


def dust(size=420):
    p = Pen(size, int(size * .7))
    s = size / 420
    g = (205, 200, 196, 210)
    for cx, cy, r in [(110, 170, 70), (200, 140, 90), (300, 175, 70), (160, 210, 60), (260, 215, 60),
                      (90, 100, 36), (330, 95, 30), (210, 50, 26)]:
        p.circle(cx * s, cy * s, r * s, fill=g)
    for x, y in [(40, 60), (380, 60), (60, 250), (370, 250), (150, 30), (280, 20)]:
        p.circle(x * s, y * s, 7 * s, fill=(190, 186, 182, 200))
    return p.img()


def bed(size=360):
    """Rolled-out sleeping mat with pillow."""
    p = Pen(size, int(size * .55))
    s = size / 360
    p.poly([(30 * s, 60 * s), (330 * s, 60 * s), (355 * s, 190 * s), (5 * s, 190 * s)], fill=(60, 120, 170))
    for i in range(1, 6):
        y = 60 + i * 22
        p.line([((30 - 25 * i / 6) * s, y * s), ((330 + 25 * i / 6) * s, y * s)], (90, 150, 200), 4 * s)
    p.rect((40 * s, 40 * s, 140 * s, 95 * s), fill=WHITE, r=int(22 * s))
    p.rect((40 * s, 40 * s, 140 * s, 95 * s), outline=(220, 220, 230), width=int(3 * s), r=int(22 * s))
    return p.img()


_extra_icons_orig = _icon


def _icon(name, p, ox, oy):  # noqa: F811  (extends the icon set)
    def paste(img, dx=0, dy=0):
        p.im.alpha_composite(img, (int((ox + dx) * SS), int((oy + dy) * SS)))
    if name == "gold":
        paste(jewels(100 * SS).resize((100 * SS, 60 * SS)), 0, 22)
    elif name == "bug":
        paste(scorpion(100 * SS).resize((100 * SS, 80 * SS)), 0, 10)
    elif name == "health":
        p.circle(ox + 34, oy + 40, 22, fill=RED)
        p.circle(ox + 66, oy + 40, 22, fill=RED)
        p.poly([(ox + 14, oy + 50), (ox + 86, oy + 50), (ox + 50, oy + 90)], fill=RED)
        p.rect((ox + 44, oy + 30, ox + 56, oy + 70), fill=WHITE)
        p.rect((ox + 30, oy + 44, ox + 70, oy + 56), fill=WHITE)
    elif name == "dark":
        p.circle(ox + 50, oy + 50, 38, fill=(40, 46, 90))
        p.circle(ox + 58, oy + 44, 20, fill=(250, 240, 200))
        p.circle(ox + 66, oy + 38, 18, fill=(40, 46, 90))
    elif name == "broom_x":
        paste(broom(100 * SS))
        p.line([(ox + 14, oy + 14), (ox + 86, oy + 86)], RED, 9)
    else:
        _extra_icons_orig(name, p, ox, oy)


# --------------------------------------------------------------------- props for "kolam at the doorstep"
KOLAM_WHITE = (250, 248, 240)
MUD = (122, 92, 66)


def _kolam_paths(R):
    """Pulli kolam strokes (centre 0,0): 13 dots in a diamond, petals, loops and a wavy border."""
    g = R / 3.1
    dots = [(i * g, j * g) for i in range(-2, 3) for j in range(-2, 3) if abs(i) + abs(j) <= 2]
    paths = []
    ts = np.linspace(0, 2 * math.pi, 90)
    for k in range(4):  # 4 big petals through the tip dots
        a = k * math.pi / 2
        pts = []
        for t in ts:
            u = (1 - math.cos(t)) / 2 * 2.55 * g
            v = math.sin(t) * 0.55 * g * (1 - math.cos(t)) / 2 * 1.6
            pts.append((u * math.cos(a) - v * math.sin(a), u * math.sin(a) + v * math.cos(a)))
        paths.append(pts)
    for k in range(4):  # 4 small petals on the diagonals
        a = math.pi / 4 + k * math.pi / 2
        pts = []
        for t in ts:
            u = (1 - math.cos(t)) / 2 * 1.75 * g
            v = math.sin(t) * 0.42 * g
            pts.append((u * math.cos(a) - v * math.sin(a), u * math.sin(a) + v * math.cos(a)))
        paths.append(pts)
    paths.append([(0.42 * g * math.cos(t), 0.42 * g * math.sin(t)) for t in ts])
    for (x, y) in dots:  # loops around the 4 dots next to the centre
        if abs(x) + abs(y) > 0 and abs(abs(x) + abs(y) - g) < 1:
            pass
    for (x, y) in dots:  # little loops around the outer ring of dots
        if abs(abs(x) + abs(y) - 2 * g) < 1 and (x == 0 or y == 0) is False:
            paths.append([(x + 0.32 * g * math.cos(t), y + 0.32 * g * math.sin(t)) for t in ts])
    border = []
    for t in np.linspace(0, 2 * math.pi, 400):
        r = R * (0.9 + 0.07 * math.cos(8 * t))
        border.append((r * math.cos(t), r * math.sin(t)))
    paths.append(border)
    return dots, paths


def kolam(size=420, steps=1, card=False, color=KOLAM_WHITE):
    """Rice-flour kolam. steps>1 returns frames of it being drawn (dots first, then the strokes)."""
    R = size * 0.42
    dots, paths = _kolam_paths(R)
    lens = [sum(math.dist(a, b) for a, b in zip(pp, pp[1:])) for pp in paths]
    total = sum(lens)
    frames = []
    for k in range(steps):
        p = Pen(size, size)
        c = size / 2
        if card:
            p.circle(c, c + 8, size / 2 - 2, fill=(0, 0, 0, 60))
            p.circle(c, c, size / 2 - 4, fill=MUD)
            p.circle(c, c, size / 2 - 4, outline=(255, 255, 255, 200), width=5)
        frac = 1.0 if steps == 1 else k / (steps - 1)
        dot_frac = min(1, frac / 0.18) if steps > 1 else 1
        for i, (x, y) in enumerate(dots):
            if i < len(dots) * dot_frac + 0.01:
                p.circle(c + x, c + y, size * 0.014, fill=color)
        budget = total * max(0, (frac - 0.18) / 0.82) if steps > 1 else total
        for pp, ln in zip(paths, lens):
            if budget <= 0:
                break
            if budget >= ln:
                p.line([(c + x, c + y) for x, y in pp], color, size * 0.011)
            else:
                acc, cut = 0, [pp[0]]
                for a, b in zip(pp, pp[1:]):
                    acc += math.dist(a, b)
                    cut.append(b)
                    if acc >= budget:
                        break
                if len(cut) > 1:
                    p.line([(c + x, c + y) for x, y in cut], color, size * 0.011)
            budget -= ln
        frames.append(p.img())
    return frames if steps > 1 else frames[0]


def sticker(size=320, crossed=False):
    """Shop-bought plastic sticker kolam on a card with a price tag."""
    p = Pen(size, size)
    s = size / 300
    p.rect((14 * s, 30 * s, 286 * s, 290 * s), fill=(0, 0, 0, 50), r=int(30 * s))
    p.rect((10 * s, 20 * s, 290 * s, 280 * s), fill=WHITE, r=int(30 * s))
    p.rect((10 * s, 20 * s, 290 * s, 68 * s), fill=(220, 60, 140), r=int(30 * s))
    p.rect((10 * s, 48 * s, 290 * s, 68 * s), fill=(220, 60, 140))
    p.text((150 * s, 44 * s), "ஸ்டிக்கர்", "Bold", int(26 * s), WHITE)
    k = kolam(int(190 * s), color=(236, 72, 153))
    p.im.alpha_composite(k.resize((k.width * SS, k.height * SS)), (int(55 * s * SS), int(78 * s * SS)))
    for i in range(5):  # glossy shine
        p.line([((70 + i * 10) * s, 90 * s), ((40 + i * 10) * s, 140 * s)], (255, 255, 255, 120), 3 * s)
    p.poly([(290 * s, 230 * s), (290 * s, 280 * s), (240 * s, 280 * s)], fill=(230, 230, 236))  # peeled corner
    p.rect((200 * s, 210 * s, 280 * s, 250 * s), fill=YELLOW, r=int(10 * s))
    p.text((240 * s, 230 * s), "₹10", "Bold", int(24 * s), INK)
    if crossed:
        cross(p, size)
    return p.img()


def ant(p, x, y, s, a=0.0, grain=False):
    c = (40, 26, 22)
    ca, sa = math.cos(a), math.sin(a)

    def P(u, v):
        return (x + (u * ca - v * sa) * s, y + (u * sa + v * ca) * s)
    for u in (-3, 2, 7):
        for side in (-1, 1):
            p.line([P(u, 0), P(u + 3, side * 9), P(u + 1, side * 14)], c, 1.6 * s)
    for u, r in ((-10, 6), (2, 4), (12, 5)):
        p.circle(*P(u, 0), r * s, fill=c)
    p.line([P(15, -2), P(22, -8)], c, 1.4 * s)
    p.line([P(15, 2), P(22, 8)], c, 1.4 * s)
    if grain:
        p.circle(*P(21, 0), 4 * s, fill=KOLAM_WHITE)


def ants(size=360):
    """A line of ants marching right, some carrying flour grains."""
    p = Pen(size, int(size * .3))
    s = size / 360
    for i in range(6):
        x = 30 + i * 58
        y = 55 + 12 * math.sin(i * 1.3)
        ant(p, x * s, y * s, 1.15 * s, a=0.15 * math.sin(i), grain=i % 2 == 0)
    return p.img()


def sparrow(size=200, peck=0.0):
    p = Pen(size, size)
    s = size / 200
    brown, dark, cream = (150, 100, 60), (92, 60, 36), (236, 222, 200)
    p.line([(70 * s, 165 * s), (64 * s, 190 * s)], (200, 150, 110), 4 * s)
    p.line([(95 * s, 165 * s), (100 * s, 190 * s)], (200, 150, 110), 4 * s)
    p.poly([(20 * s, 90 * s), (0, 70 * s), (8 * s, 110 * s), (50 * s, 120 * s)], fill=dark)  # tail
    p.ellipse((30 * s, 85 * s, 150 * s, 170 * s), fill=brown)
    p.ellipse((55 * s, 120 * s, 145 * s, 170 * s), fill=cream)
    p.ellipse((40 * s, 95 * s, 115 * s, 145 * s), fill=dark)
    for i in range(3):
        p.line([((50 + i * 18) * s, 110 * s), ((75 + i * 18) * s, 135 * s)], brown, 3 * s)
    hy = 80 + peck * 55
    hx = 140 + peck * 12
    p.circle(hx * s, hy * s, 32 * s, fill=brown)
    p.ellipse(((hx - 22) * s, (hy - 30) * s, (hx + 18) * s, (hy - 10) * s), fill=(120, 120, 126))  # grey crown
    p.ellipse(((hx - 8) * s, (hy - 4) * s, (hx + 22) * s, (hy + 22) * s), fill=cream)
    p.ellipse(((hx - 4) * s, (hy + 14) * s, (hx + 18) * s, (hy + 34) * s), fill=INK)  # black bib
    p.circle((hx + 10) * s, (hy - 6) * s, 5 * s, fill=INK)
    p.poly([((hx + 28) * s, (hy - 4) * s), ((hx + 48) * s, (hy + 4 + peck * 6) * s), ((hx + 28) * s, (hy + 8) * s)],
           fill=(60, 50, 44))
    return p.img()


def sun(size=300):
    p = Pen(size, size)
    c = size / 2
    for k in range(12):
        a = k * math.pi / 6
        p.line([(c + math.cos(a) * size * .3, c + math.sin(a) * size * .3),
                (c + math.cos(a) * size * .46, c + math.sin(a) * size * .46)], (255, 190, 50), size * .045)
    p.circle(c, c, size * .25, fill=(255, 170, 40))
    p.circle(c, c, size * .2, fill=(255, 214, 80))
    return p.img()


def brain(size=300):
    p = Pen(size, size)
    s = size / 300
    pink, dark = (246, 150, 170), (200, 90, 120)
    for cx, cy, r in [(110, 120, 70), (190, 120, 70), (90, 175, 60), (210, 175, 60), (150, 95, 60), (150, 190, 60)]:
        p.circle(cx * s, cy * s, r * s, fill=pink)
    p.line([(150 * s, 50 * s), (150 * s, 245 * s)], dark, 6 * s)
    for pts in [[(80, 110), (105, 130), (95, 160)], [(220, 110), (195, 130), (205, 160)],
                [(110, 200), (130, 180), (120, 225)], [(190, 200), (170, 180), (180, 225)],
                [(120, 70), (130, 95)], [(180, 70), (170, 95)]]:
        p.line([(x * s, y * s) for x, y in pts], dark, 5 * s)
    for a in (-0.5, 0, 0.5):  # sparkle = focus
        star(p, (150 + 130 * math.sin(a)) * s, (30 + 40 * abs(a)) * s, 14 * s, YELLOW)
    return p.img()


def bend_figure(p, ox, oy, s=1.0, color=ORANGE):
    """Simple figure bending down to the floor, with a curved arrow (exercise icon), 100x100 box."""
    def P(x, y):
        return (ox + x * s, oy + y * s)
    p.line([P(30, 90), P(40, 60), P(50, 90)], color, 8 * s)      # legs
    p.line([P(40, 60), P(70, 40)], color, 9 * s)                  # torso bent forward
    p.line([P(66, 44), P(76, 80)], color, 7 * s)                  # arm reaching the floor
    p.circle(*P(80, 32), 10 * s, fill=color)                      # head
    p.arc((ox + 8 * s, oy + 4 * s, ox + 70 * s, oy + 66 * s), 200, 300, (30, 140, 220), 5 * s)


def bg_doorstep():
    """Village house front in the early morning, wet mud yard in front of the door."""
    p = Pen(W, H)
    top, bot = np.array((255, 206, 150)), np.array((176, 214, 232))
    for y in range(0, 470, 10):  # dawn sky
        c = tuple(int(v) for v in top + (bot - top) * (1 - y / 470))
        p.rect((0, y, W, y + 10), fill=c)
    p.circle(880, 300, 70, fill=(255, 226, 150))
    p.circle(880, 300, 52, fill=(255, 190, 80))
    p.rect((0, 470, W, FLOOR), fill=(250, 230, 170))               # lime-washed wall
    p.poly([(-40, 470), (W + 40, 470), (W - 40, 360), (40, 360)], fill=(176, 70, 40))  # tiled roof
    for x in range(40, W, 46):
        p.line([(x, 362), (x - 22 * (x - W / 2) / W * 2, 468)], (150, 56, 30), 4)
    p.rect((0, 468, W, 486), fill=(90, 50, 30))
    p.rect((0, FLOOR - 150, W, FLOOR), fill=(214, 120, 80))         # red-oxide thinnai band
    p.rect((0, FLOOR - 156, W, FLOOR - 144), fill=(180, 96, 62))
    for x in (60, 480):  # pillars
        p.rect((x, 486, x + 40, FLOOR - 150), fill=(120, 74, 44))
    # window
    p.rect((150, 660, 370, 920), fill=(110, 62, 34))
    p.rect((166, 676, 354, 904), fill=(40, 92, 110))
    for i in range(6):
        p.rect((178 + i * 31, 676, 186 + i * 31, 904), fill=GOLD)
    # door
    p.rect((580, 560, 860, FLOOR), fill=(96, 52, 26))
    p.rect((600, 580, 840, FLOOR), fill=(126, 70, 34))
    p.rect((716, 580, 724, FLOOR), fill=(80, 42, 20))
    for y in range(640, FLOOR - 40, 120):
        p.circle(690, y, 5, fill=GOLD)
        p.circle(750, y, 5, fill=GOLD)
    for i in range(8):  # mango-leaf thoranam
        x = 600 + i * 31
        p.poly([(x, 570), (x + 14, 570), (x + 7, 630)], fill=(60, 150, 70))
    p.line([(590, 568), (850, 568)], (200, 150, 60), 4)
    # wet mud yard (sprinkled with water)
    p.rect((0, FLOOR, W, H), fill=MUD)
    p.rect((0, FLOOR, W, FLOOR + 12), fill=(96, 70, 50))
    r = np.random.default_rng(3)
    for _ in range(260):
        x, y = r.uniform(0, W), r.uniform(FLOOR + 20, H)
        p.circle(x, y, r.uniform(2, 6), fill=(108, 80, 56))
    # tulsi maadam
    p.rect((960, FLOOR - 130, 1060, FLOOR + 30), fill=(232, 200, 150))
    p.rect((960, FLOOR - 70, 1060, FLOOR - 50), fill=(214, 120, 80))
    for k in range(9):
        a = math.pi + k * math.pi / 8
        p.line([(1010, FLOOR - 130), (1010 + math.cos(a) * 60, FLOOR - 140 + math.sin(a) * 90)], (40, 130, 60), 6)
        p.circle(1010 + math.cos(a) * 60, FLOOR - 140 + math.sin(a) * 90, 10, fill=(50, 150, 70))
    # finished small kolam at the bottom (under the captions)
    k = kolam(300)
    p.im.alpha_composite(k.resize((300 * SS, 120 * SS)), (int((W / 2 - 150) * SS), int(1700 * SS)))
    return p.img()


BACKGROUNDS["doorstep"] = bg_doorstep

_extra_icons_orig2 = _icon


def _icon(name, p, ox, oy):  # noqa: F811
    def paste(img, dx=0, dy=0):
        p.im.alpha_composite(img, (int((ox + dx) * SS), int((oy + dy) * SS)))
    if name == "ant":
        ant(p, ox + 50, oy + 50, 2.6, a=-0.5, grain=True)
    elif name == "sun":
        paste(sun(100 * SS))
    elif name == "bend":
        bend_figure(p, ox + 2, oy + 2, 0.96)
    elif name == "brain":
        paste(brain(100 * SS))
    elif name == "kolam":
        paste(kolam(100 * SS, color=(200, 80, 60)))
    elif name == "bird":
        paste(sparrow(100 * SS))
    else:
        _extra_icons_orig2(name, p, ox, oy)
