"""@breaking__digital - Socratic Tutor reel.

python socrates.py preview   -> frames/preview.jpg (contact sheet, seconds)
python socrates.py all       -> Socrates_tutor_reel.mp4 (+ _mobile.mp4), overwritten each build

Film A-rolls for the hook: drop the clips into memes/ with the names in SLOTS.
A missing file is skipped and the built graphic under it shows instead.
"""
import json, math, os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.join(HERE, "build")
RAW = os.path.join(B, "raw.mp4")
OUT = os.path.join(HERE, "Socrates_tutor_reel.mp4")
W, H, FPS = 1080, 1920, 25
SRC_END = 47.20

# ---------------------------------------------------------------- fonts / colours
F = os.path.join(B, "fonts")
def font(name, size): return ImageFont.truetype(os.path.join(F, name), size)
SERIF = lambda s: font("Gelasio_wght_700.ttf", s)
SERIF_I = lambda s: font("Gelasio_ital_wght_1_500.ttf", s)
UI = lambda s: font("Inter_wght_500.ttf", s)
UIB = lambda s: font("Inter_wght_700.ttf", s)
UIX = lambda s: font("Inter_wght_800.ttf", s)
MONO = lambda s: ImageFont.truetype("/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf", s)
PAPER = (245, 245, 247); INK = (22, 22, 26); GREY = (110, 110, 120); LIME = (200, 245, 100)
RED = (226, 54, 54); BLUE = (0, 149, 246); GREEN = (34, 160, 90); CLAUDE = (217, 119, 87)

# ---------------------------------------------------------------- transcript (user's text) + timing
# Sentence bounds in SOURCE seconds, snapped to measured pauses (10 ms energy envelope).
SENT = [
    (0.10, 4.07, "Ippo ellam AI kitta questions ketta, athu udane answer koduthu namma brain-a romba lazy aakkiruthu."),
    (4.38, 8.76, "Itha solve pandrathukku world-oda one of the top trading firm Jane Street oru free skill-a launch pannirukkanga."),
    (9.13, 10.64, "Athoda peru thaan Socratic Tutor."),
    (11.08, 12.60, "Socrates-oda teaching style-e konjam different-a irukkum."),
    (12.60, 18.88, "Eppavume students-kku answer direct-a kodukkama, avanga kitta thirumba thirumba questions kettu, avangale yosikka vechu answer varavapparu."),
    (19.66, 21.65, "Ippo ithe thaan intha skill-ume pannum."),
    (21.83, 23.63, "Itha test pandrakkandi Claude-la intha skill-a call pannittu, Teach me about LLM-nu ketten."),
    (24.85, 30.25, "Ippo antha periya topic-a multiple sub-topic-a pirichittu, athula different questions kettu enoda level-a understand panni vechukkuchu."),
    (30.99, 33.82, "Ippo atha vechukkittu antha topic-a enakku etha maari puriya vechuchu."),
    (34.23, 38.63, "Ippo namma learn panra ovvoru level-layum scorecard koduthu namma-a aduthaduthu improve pannikkitte irukkum."),
    (38.92, 43.05, "Intha skill-oda GitHub repo venumna comment-la skill-nu podunga, ungalukku direct-a send panniduren."),
    (43.61, 46.83, "Intha maari useful-ana AI tricks therinjukkura-kku intha page-a follow panni vechukkonga."),
]
import re
def _syl(w):
    w = w.lower().strip(",.\"")
    if w in ("ai",): return 2
    if w.startswith("llm"): return 3
    return max(1, len(re.findall(r"[aeiouy]+", w)))

def wt(si, token, nth=1):
    """Estimated SOURCE start time of the nth word in sentence si containing token."""
    a, b, s = SENT[si]
    words = s.split(); n = [_syl(w) for w in words]; tot = sum(n); cum = 0; k = 0
    for w, c in zip(words, n):
        if token.lower() in w.lower():
            k += 1
            if k == nth: return a + (b - a) * cum / tot
        cum += c
    raise KeyError(token)

# ---------------------------------------------------------------- edit: pause trims (order untouched)
CUTS = []   # no trims: every sentence and pause plays as recorded
def out_t(s):
    o = s
    for a, b in CUTS:
        if s >= b: o -= b - a
        elif s > a: o -= s - a
    return o
TOTAL_OUT = out_t(SRC_END)
def src_t(o):
    s = o
    for a, b in CUTS:
        if s >= a: s += b - a
    return s

# ---------------------------------------------------------------- film A-roll slots (hook, first ~16 s)
# mode 'aroll' = full screen over the speaker's voice (clip muted, lip/beat-synced)
# mode 'split' = clip in the top half, live face below, over his voice
# cin = in-point (seconds) inside the clip file: set it to the frame where the action starts.
SLOTS = [
    dict(file="a1_chitti_instant_answer.mp4", a=wt(0, "udane"),     b=wt(0, "brain"),        cin=0.3, mode="aroll"),
    dict(file="a2_lazy.mp4",                 a=wt(0, "brain"),     b=4.07,                  cin=0.4, mode="aroll"),
    dict(file="a3_trading_floor.mp4",        a=wt(1, "top"),       b=wt(1, "oru"),          cin=0.4, mode="aroll"),
    dict(file="a4_free.mp4",                 a=wt(1, "free"),      b=8.76,                  cin=0.0, mode="aroll"),
    dict(file="a5_classroom.mp4",            a=wt(4, "students"),  b=wt(4, "thirumba"),     cin=0.6, mode="split"),
    dict(file="a6_kelvi.mp4",                a=wt(4, "thirumba"),  b=wt(4, "avangale"),     cin=0.4, mode="aroll"),
]
for s in SLOTS:
    s["path"] = os.path.join(HERE, "memes", s["file"]); s["on"] = os.path.exists(s["path"])
    s["oa"], s["ob"] = out_t(s["a"]), out_t(s["b"])

# still-image half splits (slow push-in), live face below
IMG_SPLITS = [dict(img="David_-_The_Death_of_Socrates.jpg", a=11.02, b=12.60, focus=(0.56, 0.40), z0=1.0, z1=1.12,
                   cap="Socrates: teach by asking,", cap2="not by telling")]
for s_ in IMG_SPLITS: s_["oa"], s_["ob"] = out_t(s_["a"]), out_t(s_["b"])
_ins = [s_ for s_ in SLOTS if s_["on"]] + IMG_SPLITS
INSERT_STARTS = [s_["oa"] for s_ in _ins]; INSERT_ENDS = [s_["ob"] for s_ in _ins]
_imgs = {}
def img_panel(sp, o):
    if sp["img"] not in _imgs: _imgs[sp["img"]] = Image.open(os.path.join(HERE, "images", "dl", sp["img"])).convert("RGB")
    src = _imgs[sp["img"]]; PH = 960
    k = (o - sp["oa"]) / max(sp["ob"] - sp["oa"], 1e-3); z = sp["z0"] + (sp["z1"] - sp["z0"]) * k
    base = max(W / src.width, PH / src.height) * z; cw, ch = W / base, PH / base
    fx, fy = sp["focus"][0] * src.width, sp["focus"][1] * src.height
    x0 = min(max(fx - cw / 2, 0), src.width - cw); y0 = min(max(fy - ch / 2, 0), src.height - ch)
    pan = src.resize((W, PH), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch)).convert("RGBA")
    d = ImageDraw.Draw(pan)
    pill(d, (W // 2, 760), sp["cap"], UIX(42), LIME, INK, anchor="c")
    pill(d, (W // 2, 840), sp["cap2"], UIX(42), INK, (255, 255, 255), anchor="c")
    return np.asarray(pan.convert("RGB"))

# ---------------------------------------------------------------- light-leaks (sentence ends only) + zoom
LEAKS = [out_t(4.22), out_t(19.27), out_t(24.24)]
ZOOM_END = LEAKS[0]                       # (unused) old zoom-in hold point
FACE = (540, 560)

# ---------------------------------------------------------------- drawing helpers
def ease(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def pop_s(x):  # overshoot scale 0..1
    x = min(max(x, 0), 1); return 1 + 0.12 * math.sin(math.pi * x) if x < 1 else 1

def rr(d, box, r, fill, outline=None, width=1): d.rounded_rectangle(box, r, fill=fill, outline=outline, width=width)

def tw(d, s, f): b = d.textbbox((0, 0), s, font=f); return b[2] - b[0], b[3] - b[1]

def pill(d, xy, s, f, bg, fg, pad=(22, 10), anchor="l"):
    w, h = tw(d, s, f); x, y = xy
    if anchor == "c": x -= (w + 2 * pad[0]) // 2
    if anchor == "r": x -= w + 2 * pad[0]
    rr(d, (x, y, x + w + 2 * pad[0], y + h + 2 * pad[1] + 8), (h + 2 * pad[1]) // 2 + 4, bg)
    d.text((x + pad[0], y + pad[1]), s, font=f, fill=fg)
    return x + w + 2 * pad[0]

def brackets(d, box, col=INK, t=12, arm=26):
    x0, y0, x1, y1 = box
    for x, s in ((x0, 1), (x1, -1)):
        d.rectangle((min(x, x + s * t), y0, max(x, x + s * t), y1), fill=col)
        d.rectangle((min(x, x + s * arm), y0, max(x, x + s * arm), y0 + t), fill=col)
        d.rectangle((min(x, x + s * arm), y1 - t, max(x, x + s * arm), y1), fill=col)

def serif_title(d, cx, y, s, size, col=INK):
    f = SERIF(size); w, h = tw(d, s, f); bb = d.textbbox((0, 0), s, font=f)
    x = cx - w // 2
    d.text((x - bb[0], y - bb[1]), s, font=f, fill=col)
    brackets(d, (x - 46, y - 16, x + w + 46, y + h + 18), col, t=max(8, size // 8), arm=size // 3)

def cursor(img, x, y, click=0.0):
    d = ImageDraw.Draw(img)
    if 0 < click < 1:
        r = 14 + 44 * click; a = int(150 * (1 - click))
        ov = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(ov).ellipse((x - r, y - r, x + r, y + r), outline=(0, 0, 0, a), width=5)
        img.alpha_composite(ov); d = ImageDraw.Draw(img)
    p = [(0, 0), (0, 44), (11, 34), (19, 52), (27, 48), (19, 31), (34, 31)]
    d.polygon([(x + a, y + b) for a, b in p], fill=(255, 255, 255), outline=(0, 0, 0))
    d.line([(x + a, y + b) for a, b in p + [p[0]]], fill=(0, 0, 0), width=3)

_shadow = {}
def card_base(w, h, fill=(255, 255, 255), r=38):
    key = (w, h, fill)
    if key not in _shadow:
        m = 40; im = Image.new("RGBA", (w + 2 * m, h + 2 * m), (0, 0, 0, 0))
        sd = Image.new("L", im.size, 0); ImageDraw.Draw(sd).rounded_rectangle((m, m + 10, m + w, m + h + 10), r, fill=70)
        sd = sd.filter(ImageFilter.GaussianBlur(16)); im.putalpha(sd)
        ImageDraw.Draw(im).rounded_rectangle((m, m, m + w, m + h), r, fill=fill + (255,))
        _shadow[key] = im
    return _shadow[key].copy(), 40

def bulb(im, d, cx, cy, glow):
    if glow > 0:
        ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
        for k in range(5, 0, -1):
            r = 34 + k * 7 * glow
            od.ellipse((cx - r, cy - 4 - r, cx + r, cy - 4 + r), fill=(255, 225, 90, int(40 * glow)))
        im.alpha_composite(ov); d = ImageDraw.Draw(im, "RGBA")
    d.ellipse((cx - 32, cy - 36, cx + 32, cy + 28), fill=(255, 214, 60) if glow > 0 else (225, 225, 230), outline=INK, width=4)
    d.rectangle((cx - 16, cy + 26, cx + 16, cy + 46), fill=(150, 150, 160), outline=INK, width=3)

def check(d, cx, cy, r, col=BLUE):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col)
    d.line([(cx - r * .45, cy), (cx - r * .1, cy + r * .38), (cx + r * .5, cy - r * .35)], fill="white", width=max(3, r // 4))

# ---------------------------------------------------------------- cards (one zone: chest, below the chin)
CARD_CY = 1470          # chin <= ~1000 px at both framings; cards live in 1210..1630
SFX = []                # (out_time, name, gain_db)
def sfx(t, name, g=-14): SFX.append((t, name, g))

class Card:
    def __init__(s, a, b, w, h, draw, fill=(255, 255, 255)):
        s.a, s.b, s.w, s.h, s.draw, s.fill = out_t(a), out_t(b), w, h, draw, fill
    def render(s, t):
        if not (s.a <= t < s.b): return None
        im, m = card_base(s.w, s.h, s.fill)
        s.draw(im, ImageDraw.Draw(im, "RGBA"), m, src_t(t))
        k = ease((t - s.a) / 0.25); ko = ease((s.b - t) / 0.18)
        al = min(k, ko); dy = int(25 * (1 - k))
        if al < 1: im.putalpha(im.getchannel("A").point(lambda v: int(v * al)))
        return im, (W // 2 - im.width // 2, CARD_CY - im.height // 2 + dy)

def typed(s, t0, t, dur):
    n = int(len(s) * min(max((t - t0) / dur, 0), 1)); return s[:n]

CARDS = []

# C1 hook: instant AI answer -> lazy brain
T_Q, T_ANS, T_LAZY = wt(0, "questions"), wt(0, "udane"), wt(0, "lazy")
def c1(im, d, m, t):
    x0, y0 = m + 44, m + 36
    d.text((x0, y0), "AI chat", font=UIB(28), fill=GREY)
    if t >= T_Q - 0.1:
        q = "How does recursion work?"; f = UI(34); w, h = tw(d, q, f)
        rr(d, (m + 860 - 44 - w - 48, y0 + 52, m + 860 - 44, y0 + 52 + 70), 32, INK); d.text((m + 860 - 44 - w - 24, y0 + 66), q, font=f, fill="white")
    if t >= T_ANS:
        a = typed("Recursion = a function that calls itself.\nHere's the full answer + code ...", T_ANS, t, 0.35)
        rr(d, (x0, y0 + 142, m + 760, y0 + 262), 28, (238, 238, 242)); d.multiline_text((x0 + 26, y0 + 160), a, font=UI(31), fill=INK, spacing=10)
        if t < T_LAZY: pill(d, (m + 860 - 44, y0 - 6), "answered in 0.3s", UIB(26), LIME, INK, anchor="r")
    if t >= T_LAZY:
        sc = pop_s((t - T_LAZY) / 0.25); f = UIX(int(28 * sc))
        pill(d, (m + 860 - 44, y0 - 6), "BRAIN: LAZY MODE", f, RED, (255, 255, 255), anchor="r")
CARDS.append(Card(0.35, 4.12, 860, 340, c1)); sfx(out_t(T_ANS), "pop", -16); sfx(out_t(T_LAZY), "pop", -14)

# C2 Jane Street + free skill
T_TOP, T_FREE, T_LAUNCH = wt(1, "top"), wt(1, "free"), wt(1, "launch")
def c2(im, d, m, t):
    serif_title(d, m + 440, m + 58, "Jane Street", 70)
    if t >= T_TOP - 0.1:
        d.text((m + 440, m + 178), "one of the world's top trading firms", font=UI(32), fill=GREY, anchor="mt")
    if t >= T_FREE:
        sc = pop_s((t - T_FREE) / 0.25); x = pill(d, (m + 190, m + 240), "FREE SKILL", UIX(int(34 * sc)), LIME, INK)
        if t >= T_LAUNCH: pill(d, (x + 18, m + 240), "launched on GitHub", UIB(32), INK, (255, 255, 255))
CARDS.append(Card(4.40, 8.80, 880, 330, c2)); sfx(out_t(T_FREE), "pop", -13); sfx(out_t(T_LAUNCH), "pop", -17)

# Socrates images (Wikimedia Commons): busts as round portraits, David's painting as a split
IMG = os.path.join(HERE, "images", "dl")
_av = {}
def bust(name, size):
    key = (name, size)
    if key not in _av:
        src, box = {"louvre": ("Socrates_Louvre.jpg", (230, 120, 1050, 940)),
                    "vatican": ("Socrates_Pio-Clementino_Inv314.jpg", (180, 60, 1100, 980))}[name]
        im = Image.open(os.path.join(IMG, src)).convert("RGB").crop(box).resize((size, size), Image.LANCZOS)
        mk = Image.new("L", (size, size), 0); ImageDraw.Draw(mk).ellipse((0, 0, size - 1, size - 1), fill=255)
        out = Image.new("RGBA", (size + 12, size + 12), (0, 0, 0, 0)); ImageDraw.Draw(out).ellipse((0, 0, size + 11, size + 11), fill=INK + (255,))
        out.paste(im, (6, 6), mk); _av[key] = out
    return _av[key]

# C3 title
T_SOC = wt(2, "Socratic")
def c3(im, d, m, t):
    b = bust("vatican", 210); im.alpha_composite(b, (m + 34, m + 34))
    serif_title(d, m + 590, m + 78, "Socratic Tutor", 64)
    d.text((m + 590, m + 196), "an AI skill by Jane Street", font=SERIF_I(34), fill=GREY, anchor="mt")
CARDS.append(Card(T_SOC - 0.1, 10.90, 900, 290, c3, fill=PAPER)); sfx(out_t(T_SOC - 0.1), "whoosh", -20)

# C4 Socrates' way
def c4(im, d, m, t):
    d.ellipse((m + 50, m + 55, m + 230, m + 235), fill=INK); d.text((m + 140, m + 145), "?", font=SERIF(130), fill=LIME, anchor="mm")
    d.text((m + 270, m + 70), "Socrates' way", font=SERIF(58), fill=INK)
    d.text((m + 272, m + 160), "teach by asking,", font=UI(36), fill=GREY)
    d.text((m + 272, m + 205), "not by telling", font=UIB(36), fill=INK)
# (Socrates' way is now the painting split below)

# C5 the method: no direct answer -> question, question -> student thinks
T_NO, T_Q1, T_Q2, T_Q3, T_YOS = wt(4, "kodukkama"), wt(4, "thirumba"), wt(4, "thirumba", 2), wt(4, "questions"), wt(4, "yosikka")
def c5(im, d, m, t):
    # answer box
    rr(d, (m + 40, m + 120, m + 270, m + 230), 24, (238, 238, 242)); d.text((m + 155, m + 175), "ANSWER", font=UIX(38), fill=INK, anchor="mm")
    d.text((m + 155, m + 260), "direct", font=UI(28), fill=GREY, anchor="mt")
    if t >= T_NO:
        k = ease((t - T_NO) / 0.2); d.line([(m + 50, m + 175), (m + 50 + 210 * k, m + 175)], fill=RED, width=10)
    d.text((m + 300, m + 175), "→", font=UIB(50), fill=GREY, anchor="mm")
    for i, (tq, (x, y)) in enumerate(zip((T_Q1, T_Q2, T_Q3), ((m + 390, m + 120), (m + 500, m + 190), (m + 400, m + 255)))):
        if t >= tq:
            sc = pop_s((t - tq) / 0.25); r = int(40 * sc)
            d.ellipse((x - r, y - r, x + r, y + r), fill=INK); d.text((x, y), "?", font=SERIF(int(54 * sc)), fill=LIME, anchor="mm")
    d.text((m + 600, m + 175), "→", font=UIB(50), fill=GREY, anchor="mm")
    g = ease((t - T_YOS) / 0.4) if t >= T_YOS else 0
    bulb(im, d, m + 745, m + 140, g)
    d.text((m + 745, m + 228), "you find", font=UIB(30), fill=INK if g else GREY, anchor="mt")
    d.text((m + 745, m + 264), "the answer", font=UIB(30), fill=INK if g else GREY, anchor="mt")
    d.text((m + 440, m + 30), "the Socratic method", font=SERIF_I(34), fill=GREY, anchor="mt")
CARDS.append(Card(12.62, 18.95, 880, 330, c5))
for tq in (T_Q1, T_Q2, T_Q3): sfx(out_t(tq), "pop", -16)
sfx(out_t(T_YOS), "pop", -14)

# C6 same thing, as a skill
def c6(im, d, m, t):
    im.alpha_composite(bust("louvre", 170), (m + 40, m + 40))
    d.text((m + 125, m + 226), "Socrates", font=SERIF_I(30), fill=GREY, anchor="mt")
    d.text((m + 290, m + 125), "=", font=SERIF(90), fill=INK, anchor="mm")
    serif_title(d, m + 590, m + 72, "Socratic Tutor", 54)
    d.text((m + 590, m + 172), "the same method,", font=UI(32), fill=GREY, anchor="mt")
    d.text((m + 590, m + 212), "inside your AI", font=UIB(32), fill=INK, anchor="mt")
CARDS.append(Card(19.66, 21.70, 900, 280, c6, fill=PAPER))

# C7 Claude: call the skill, ask "Teach me about LLM"
T_CALL, T_TEACH = wt(6, "skill-a"), wt(6, "Teach")
T_SEND = 23.60
def c7(im, d, m, t):
    d.text((m + 44, m + 34), "Claude", font=SERIF(40), fill=INK)
    d.ellipse((m + 190, m + 46, m + 210, m + 66), fill=CLAUDE)
    rr(d, (m + 40, m + 110, m + 840, m + 290), 26, (250, 250, 250), outline=(215, 215, 222), width=3)
    x = m + 66
    if t >= T_CALL:
        sc = pop_s((t - T_CALL) / 0.25); x = pill(d, (m + 62, m + 130), "/socratic-tutor", MONO(int(30 * sc)), (251, 232, 224), CLAUDE) + 14
    s = typed("Teach me about LLM", T_TEACH, t, 0.55)
    d.text((x if t >= T_CALL else m + 66, m + 136), s if s else ("" if t >= T_CALL else "Reply to Claude..."), font=UI(34), fill=INK if s else (160, 160, 170))
    if s and len(s) < 18 and int(t * 4) % 2 == 0: pass
    sx, sy = m + 784, m + 254
    d.ellipse((sx - 28, sy - 28, sx + 28, sy + 28), fill=CLAUDE if s else (220, 220, 225)); d.text((sx, sy - 2), "↑", font=UIX(34), fill="white", anchor="mm")
    if t >= T_TEACH + 0.2:
        k = ease((t - T_TEACH - 0.2) / 0.5); cx = int(1000 + (sx + 6 - 1000) * k); cy = sy + 8
        cursor(im, cx, cy, (t - T_SEND) / 0.4 if t >= T_SEND else 0)
CARDS.append(Card(21.83, 23.95, 880, 330, c7))
sfx(out_t(T_CALL), "pop", -15); sfx(out_t(T_TEACH), "typing", -18); sfx(out_t(T_SEND), "mouse_click", -12)

# C8 big topic -> sub-topics -> diagnostic questions -> my level
T_MULTI, T_DIFF, T_LEVEL = wt(7, "multiple"), wt(7, "different"), wt(7, "level")
SUBS = ["Tokens", "Training", "Attention", "Prompting"]
def c8(im, d, m, t):
    cx = m + 450
    pill(d, (cx, m + 36), "LLM", UIX(40), INK, (255, 255, 255), pad=(34, 12), anchor="c")
    k = ease((t - T_MULTI) / 0.5) if t >= T_MULTI else 0
    xs = [m + 120, m + 340, m + 560, m + 780]
    for i, (x, s) in enumerate(zip(xs, SUBS)):
        ki = ease((t - T_MULTI - i * 0.1) / 0.35) if t >= T_MULTI else 0
        if ki <= 0: continue
        y = m + 120 + int(60 * ki)
        d.line([(cx, m + 104), (cx + (x - cx) * ki, y)], fill=(190, 190, 200), width=4)
        pill(d, (x, y), s, UIB(28), (238, 238, 242), INK, pad=(16, 10), anchor="c")
        if t >= T_DIFF + i * 0.18:
            sc = pop_s((t - T_DIFF - i * 0.18) / 0.25)
            pill(d, (x, m + 262), f"Q{i + 1} ?", UIX(int(26 * sc)), LIME, INK, pad=(14, 8), anchor="c")
    if t >= T_LEVEL:
        sc = pop_s((t - T_LEVEL) / 0.25)
        pill(d, (cx, m + 330), "your level: 1 / 5", UIX(int(30 * sc)), INK, LIME, anchor="c")
CARDS.append(Card(24.85, 30.30, 900, 400, c8))
sfx(out_t(T_MULTI), "whoosh", -22)
for i in range(4): sfx(out_t(T_DIFF + i * 0.18), "pop", -19)
sfx(out_t(T_LEVEL), "pop", -14)

# C9 explained at my level
T_ETHA = wt(8, "etha")
def c9(im, d, m, t):
    im.alpha_composite(bust("louvre", 44), (m + 40, m + 24)); d.text((m + 104, m + 34), "Socratic Tutor", font=UIB(28), fill=GREY)
    s = typed("Think of tokens like Lego bricks.\nThe model snaps them together ...", out_t(30.99) and 31.10, t, 0.9)
    rr(d, (m + 40, m + 90, m + 800, m + 220), 28, (238, 238, 242)); d.multiline_text((m + 66, m + 110), s, font=UI(33), fill=INK, spacing=10)
    if t >= T_ETHA:
        sc = pop_s((t - T_ETHA) / 0.25); pill(d, (m + 44, m + 240), "explained at YOUR level", UIX(int(30 * sc)), LIME, INK)
CARDS.append(Card(30.99, 33.86, 860, 320, c9)); sfx(out_t(T_ETHA), "pop", -15)

# C10 scorecard: skill map levels 0-5, bars climb on "improve"
T_SCORE, T_IMP = wt(9, "scorecard"), wt(9, "improve")
L0 = [1, 0, 0, 1]; L1 = [4, 3, 2, 3]
def c10(im, d, m, t):
    k = ease((t - T_IMP) / 0.8) if t >= T_IMP else 0
    lv = [a + (b - a) * k for a, b in zip(L0, L1)]; ov = sum(lv) / 20
    d.text((m + 44, m + 34), "Topic: LLM", font=MONO(32), fill=INK)
    d.text((m + 856, m + 34), f"overall {int(round(ov * 100))}%", font=MONO(32), fill=GREEN if k else INK, anchor="ra")
    d.line([(m + 44, m + 88), (m + 856, m + 88)], fill=(210, 210, 216), width=3)
    for i, (s, v) in enumerate(zip(SUBS, lv)):
        y = m + 108 + i * 62
        d.text((m + 44, y), s, font=MONO(30), fill=INK)
        x0 = m + 300
        for j in range(10):
            f = v * 2 - j
            col = GREEN if f >= 1 else ((150, 210, 170) if f > 0 else (228, 228, 234))
            d.rectangle((x0 + j * 40, y + 4, x0 + j * 40 + 32, y + 36), fill=col)
        d.text((m + 856, y), f"{int(round(v))}/5", font=MONO(30), fill=INK, anchor="ra")
    if t >= T_IMP:
        sc = pop_s((t - T_IMP) / 0.25); pill(d, (m + 856, m + 352), "LEVEL UP", UIX(int(28 * sc)), LIME, INK, anchor="r")
    if t >= T_SCORE: d.text((m + 44, m + 360), "scorecard every level", font=UI(28), fill=GREY)
CARDS.append(Card(34.23, 38.66, 900, 420, c10)); sfx(out_t(T_SCORE), "pop", -16); sfx(out_t(T_IMP), "pop", -14)

# C11 CTA: comment "skill" -> GitHub repo in DM.  The one riser peaks on "skill".
T_KW, T_SENDDM = wt(10, "skill-nu"), wt(10, "send")
T_POST = T_KW + 0.45
def c11(im, d, m, t):
    d.text((m + 440, m + 30), "Comments", font=UIB(32), fill=INK, anchor="mt")
    d.line([(m + 40, m + 84), (m + 840, m + 84)], fill=(225, 225, 230), width=2)
    d.ellipse((m + 44, m + 120, m + 114, m + 190), fill=(225, 225, 230))
    rr(d, (m + 134, m + 118, m + 840, m + 192), 37, (255, 255, 255), outline=(215, 215, 222), width=3)
    s = typed("skill", T_KW - 0.15, t, 0.3)
    d.text((m + 164, m + 134), s if s else "Add a comment...", font=UIB(36) if s else UI(34), fill=INK if s else (160, 160, 170))
    d.text((m + 810, m + 155), "Post", font=UIB(32), fill=BLUE if s else (170, 200, 240), anchor="rm")
    if t >= T_KW: cursor(im, int(1000 + (m + 770 - 1000) * ease((t - T_KW) / 0.4)), m + 160, (t - T_POST) / 0.4 if t >= T_POST else 0)
    if t >= T_SENDDM:
        sc = pop_s((t - T_SENDDM) / 0.25)
        pill(d, (m + 440, m + 226), "GitHub repo  →  your DM", UIX(int(32 * sc)), LIME, INK, anchor="c")
CARDS.append(Card(38.92, 43.08, 880, 310, c11))
sfx(out_t(T_KW), "riser", -15); sfx(out_t(T_POST), "mouse_click", -12); sfx(out_t(T_SENDDM), "pop", -14)

# C12 follow
T_FOL = wt(11, "follow")
AVATAR = None
def c12(im, d, m, t):
    global AVATAR
    if AVATAR is None:
        AVATAR = Image.open(os.path.join(HERE, "images", "profile.jpg")).convert("RGB").resize((150, 150), Image.LANCZOS)
    cx, cy = m + 130, m + 160
    ring = Image.new("RGBA", (176, 176)); g = np.zeros((176, 176, 4), np.uint8)
    yy, xx = np.mgrid[0:176, 0:176]; a = np.clip((xx + (175 - yy)) / 350, 0, 1)
    c0, c1_, c2_ = np.array([254, 218, 117]), np.array([214, 41, 118]), np.array([150, 47, 191])
    col = np.where(a[..., None] < .5, c0 + (c1_ - c0) * (a[..., None] * 2), c1_ + (c2_ - c1_) * (a[..., None] * 2 - 1))
    g[..., :3] = col; g[..., 3] = (((xx - 88) ** 2 + (yy - 88) ** 2) <= 88 ** 2) * 255
    ring = Image.fromarray(g); ImageDraw.Draw(ring).ellipse((7, 7, 169, 169), fill=(255, 255, 255, 255))
    mk = Image.new("L", (150, 150), 0); ImageDraw.Draw(mk).ellipse((0, 0, 149, 149), fill=255)
    ring.paste(AVATAR, (13, 13), mk); im.alpha_composite(ring, (cx - 88, cy - 88))
    d.text((m + 250, m + 78), "breaking__digital", font=UIX(42), fill=INK)
    w, _ = tw(d, "breaking__digital", UIX(42)); check(d, m + 250 + w + 26, m + 104, 17)
    d.text((m + 250, m + 140), "Rahul Iniyan M", font=UIB(30), fill=INK)
    d.text((m + 250, m + 182), "AI • Digital Marketing", font=UI(30), fill=GREY)
    on = t >= T_FOL + 0.35
    rr(d, (m + 250, m + 240, m + 840, m + 312), 18, (239, 239, 242) if on else BLUE)
    d.text((m + 545, m + 276), "Following" if on else "Follow", font=UIB(34), fill=INK if on else (255, 255, 255), anchor="mm")
    if t >= T_FOL - 0.3:
        k = ease((t - T_FOL + 0.3) / 0.6); cursor(im, int(1000 + (m + 560 - 1000) * k), m + 282, (t - T_FOL - 0.35) / 0.4 if t >= T_FOL + 0.35 else 0)
CARDS.append(Card(43.61, SRC_END + 1, 880, 350, c12)); sfx(out_t(T_FOL + 0.35), "mouse_click", -12)

# hook flash + leaks
sfx(0.0, "camera_flash", -20)
for s_ in IMG_SPLITS: sfx(s_["oa"], "whoosh", -22)
for lt in LEAKS: sfx(lt, "whoosh", -19)

# ---------------------------------------------------------------- frame sources
GRADE = "eq=contrast=1.05:saturation=1.07:gamma=1.02,colorbalance=rs=-0.02:bs=0.02:rh=-0.01,vignette=angle=PI/5"
def src_reader(start):
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{start:.3f}", "-i", RAW, "-vf",
           f"fps={FPS},scale={W}:{H}:flags=lanczos,unsharp=5:5:0.4,{GRADE}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=W * H * 3 * 4)
    return p

def load_slot(s):
    w, h = map(int, subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                                    "-of", "csv=p=0", s["path"]], capture_output=True, text=True).stdout.strip().split(",")[:2])
    PH = 960 if s["mode"] == "split" else H
    dur = s["ob"] - s["oa"] + 0.2
    if w / h < 0.8:
        fc = f"scale={W}:{PH}:force_original_aspect_ratio=increase,crop={W}:{PH}"
    else:
        fw = 1700 if s["mode"] == "aroll" else 1240
        fc = (f"split[a][b];[a]scale={W}:{PH}:force_original_aspect_ratio=increase,crop={W}:{PH},boxblur=30,eq=brightness=-0.12[bg];"
              f"[b]scale={fw}:-2,crop={W}:ih[fg];[bg][fg]overlay=0:(H-h)/2")
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{s['cin']:.3f}", "-t", f"{dur:.3f}", "-i", s["path"], "-filter_complex",
           f"fps={FPS},{fc}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    n = len(raw) // (W * PH * 3)
    return [np.frombuffer(raw, np.uint8, W * PH * 3, i * W * PH * 3).reshape(PH, W, 3) for i in range(n)]

# ---------------------------------------------------------------- light-leak
_lk = {}
def leak(frame, amt, seed):
    if seed not in _lk:
        rng = np.random.default_rng(seed); sw, sh = 135, 240
        yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32); acc = np.zeros((sh, sw, 3), np.float32)
        for _ in range(4):
            cx, cy, r = rng.uniform(-20, sw + 20), rng.uniform(0, sh), rng.uniform(50, 120)
            c = np.array([rng.uniform(.9, 1), rng.uniform(.35, .65), rng.uniform(.1, .3)])
            acc += np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * r * r))[..., None] * c
        acc = np.clip(acc, 0, 1)
        _lk[seed] = np.asarray(Image.fromarray((acc * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)).astype(np.float32) / 255
    L = _lk[seed] * amt; f = frame.astype(np.float32) / 255
    return ((1 - (1 - f) * (1 - L)) * 255).astype(np.uint8)

ZOOM_OUT = 0.88
def framed(fr, z):
    if z >= 0.999: return fr
    im = Image.fromarray(fr)
    bg = im.resize((135, 240), Image.BILINEAR).filter(ImageFilter.GaussianBlur(6)).resize((W, H), Image.BICUBIC)
    bg = Image.eval(bg, lambda v: int(v * 0.6))
    sw, sh = int(round(W * z)), int(round(H * z))
    bg.paste(im.resize((sw, sh), Image.BICUBIC), ((W - sw) // 2, H - sh))
    return np.asarray(bg)

# ---------------------------------------------------------------- compose one output frame
def compose(o, src_frame, slot_frames):
    # framing: open full frame, ease OUT to ZOOM_OUT over 1.2 s, then hold for the whole reel.
    # Footage sits bottom-centred (headroom above the hair); a blurred, darkened copy fills the edges.
    z = 1 - (1 - ZOOM_OUT) * ease(o / 1.2)
    src_frame = framed(src_frame, z)
    fr = src_frame
    img = Image.fromarray(fr).convert("RGBA")
    for c in CARDS:
        r = c.render(o)
        if r: img.alpha_composite(r[0], r[1])
    fr = np.asarray(img.convert("RGB")).copy()
    # A-roll / split inserts with minimal transitions:
    #   from the speaker into a clip  -> 0.16 s dissolve + gentle 1.06 -> 1.00 scale settle (A-roll)
    #                                   or a 0.28 s sideways soft-edge wipe (half split)
    #   back to the speaker           -> 0.12 s dissolve
    #   clip straight into clip       -> hard cut on the word
    ins = None
    for s, frames in slot_frames:
        if s["oa"] <= o < s["ob"] and frames:
            k = min(int((o - s["oa"]) * FPS), len(frames) - 1); clip = frames[k]
            if s["mode"] == "aroll": ins = (s, clip)
            else:
                band = np.asarray(Image.fromarray(src_frame).crop((0, 230, W, 1190)))
                f2 = np.vstack([clip, band]).copy(); f2[956:964] = 255; ins = (s, f2)
    for sp in IMG_SPLITS:
        if sp["oa"] <= o < sp["ob"]:
            band = np.asarray(Image.fromarray(src_frame).crop((0, 230, W, 1190)))
            f2 = np.vstack([img_panel(sp, o), band]).copy(); f2[956:964] = 255
            ins = (dict(sp, mode="split"), f2)
    if ins:
        s, f2 = ins; t_in = o - s["oa"]; t_out = s["ob"] - o
        cin = not any(abs(e - s["oa"]) < 0.02 for e in INSERT_ENDS)
        cout = not any(abs(st - s["ob"]) < 0.02 for st in INSERT_STARTS)
        if s["mode"] == "aroll" and cin and t_in < 0.3:
            z = 1 + 0.06 * (1 - ease(t_in / 0.3)); cw, ch = W / z, H / z
            f2 = np.asarray(Image.fromarray(f2).resize((W, H), Image.BICUBIC, box=((W - cw) / 2, (H - ch) / 2, (W + cw) / 2, (H + ch) / 2)))
        alpha = 1.0
        if cout and t_out < 0.12: alpha = t_out / 0.12
        if cin and s["mode"] == "aroll" and t_in < 0.16: alpha = min(alpha, t_in / 0.16)
        if cin and s["mode"] != "aroll" and t_in < 0.28:
            edge = ease(t_in / 0.28) * (W + 160) - 80
            m = np.clip((edge - np.arange(W)) / 80 + 0.5, 0, 1)[None, :, None] * alpha
            fr = (f2 * m + fr * (1 - m)).astype(np.uint8)
        elif alpha < 1:
            fr = (f2 * alpha + fr * (1 - alpha)).astype(np.uint8)
        else:
            fr = f2
    # opening camera flash, half strength
    if o < 0.24:
        a = 0.5 * (1 - o / 0.24); fr = (fr * (1 - a) + 255 * a).astype(np.uint8)
    for i, lt in enumerate(LEAKS):
        d = o - lt
        if -0.35 < d < 0.45:
            amt = math.exp(-(d / 0.18) ** 2) * 0.9
            fr = leak(fr, amt, 11 + i)
    return fr

# ---------------------------------------------------------------- audio
def peaks():
    p = json.load(open(os.path.join(B, "sfx_gen", "peaks.json")))
    return p

def sfx_path(name):
    for ext in (".wav", ".mp3"):
        u = os.path.join(HERE, "sfx", name + ext)
        if os.path.exists(u): return u, None
    return os.path.join(B, "sfx_gen", name + ".wav"), peaks()[name]

def build_audio(path):
    keep, s = [], 0.0
    for a, b in CUTS: keep.append((s, a)); s = b
    keep.append((s, SRC_END))
    parts = []; fc = []
    for i, (a, b) in enumerate(keep):
        fc.append(f"[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d=0.01,afade=t=out:st={b - a - 0.012}:d=0.012[v{i}]")
    fc.append("".join(f"[v{i}]" for i in range(len(keep))) + f"concat=n={len(keep)}:v=0:a=1,highpass=f=70,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120[voice]")
    inputs = ["-i", RAW]; mix = ["[voice]"]
    for j, (t, name, g) in enumerate(SFX):
        p, pk = sfx_path(name)
        if pk is None:  # user's file: measure peak
            pk = 0.0
        inputs += ["-i", p]; k = j + 1
        d = max(0, int((t - pk) * 1000))
        fc.append(f"[{k}:a]aresample=48000,volume={g}dB,adelay={d}|{d}[s{j}]"); mix.append(f"[s{j}]")
    fc.append("".join(mix) + f"amix=inputs={len(mix)}:normalize=0:duration=first,atrim=0:{TOTAL_OUT}[mx]")
    tmp = os.path.join(B, "mix_pre.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fc), "-map", "[mx]", "-ar", "48000", tmp], check=True)
    st = subprocess.run(["ffmpeg", "-i", tmp, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                        capture_output=True, text=True).stderr
    js = json.loads(st[st.rfind("{"):st.rfind("}") + 1])
    ln = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:"
          f"measured_LRA={js['input_lra']}:measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", ln, "-ar", "48000", path], check=True)

# ---------------------------------------------------------------- render
def render():
    apath = os.path.join(B, "audio.wav"); build_audio(apath)
    nfr = int(round(TOTAL_OUT * FPS))
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-i", apath, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", OUT], stdin=subprocess.PIPE)
    rd = src_reader(0.0); src_i = 0; cur = None
    slot_frames = [(s, None) for s in SLOTS if s["on"]]
    for i in range(nfr):
        o = i / FPS; want = int(round(src_t(o) * FPS))
        while src_i <= want:
            buf = rd.stdout.read(W * H * 3)
            if len(buf) < W * H * 3: break
            cur = np.frombuffer(buf, np.uint8).reshape(H, W, 3); src_i += 1
        for j, (s, fr) in enumerate(slot_frames):
            if fr is None and o >= s["oa"] - 0.5: slot_frames[j] = (s, load_slot(s))
            elif fr is not None and o > s["ob"] + 0.5: slot_frames[j] = (s, [])
        enc.stdin.write(compose(o, cur, slot_frames).tobytes())
        if i % 100 == 0: print(f"frame {i}/{nfr}", flush=True)
    enc.stdin.close(); enc.wait(); rd.kill()
    mob = OUT.replace(".mp4", "_mobile.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", OUT, "-vf", "scale=720:1280", "-c:v", "libx264", "-crf", "23", "-preset", "fast",
                    "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", mob], check=True)
    print("done", OUT, f"{TOTAL_OUT:.2f}s")

def grab(o):
    s = min(src_t(o), 47.25)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{s:.3f}", "-i", RAW, "-vf", f"scale={W}:{H}:flags=lanczos,unsharp=5:5:0.4,{GRADE}",
                          "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(H, W, 3)

def preview(times=None):
    times = times or [0.1, 0.8, 2.3, 3.6, 5.5, 7.6, 8.4, 9.9, 11.9, 14.0, 16.0, 18.2, 20.5, 23.0, 27.5, 29.6, 32.8, 35.5, 38.0, 41.0, 42.6, 45.6]
    slot_frames = [(s, load_slot(s)) for s in SLOTS if s["on"]]
    ims = []
    for o in times:
        im = Image.fromarray(compose(o, grab(o), slot_frames)).resize((270, 480))
        ImageDraw.Draw(im).text((6, 4), f"{o:.1f}s", fill=(255, 255, 0), font=UIB(22)); ims.append(im)
    cols = 6; rows = math.ceil(len(ims) / cols); sheet = Image.new("RGB", (cols * 270, rows * 480))
    for k, im in enumerate(ims): sheet.paste(im, ((k % cols) * 270, (k // cols) * 480))
    sheet.save(os.path.join(HERE, "frames", "preview.jpg"), quality=85)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "preview"
    if cmd == "times":
        for k in ("T_Q T_ANS T_LAZY T_TOP T_FREE T_LAUNCH T_SOC T_NO T_Q1 T_Q2 T_Q3 T_YOS T_CALL T_TEACH T_MULTI T_DIFF T_LEVEL "
                  "T_ETHA T_SCORE T_IMP T_KW T_SENDDM T_FOL").split():
            print(f"{k:9s} src {globals()[k]:6.2f}  out {out_t(globals()[k]):6.2f}")
        for s in SLOTS: print(f"slot {s['file']:28s} out {s['oa']:5.2f}-{s['ob']:5.2f} ({s['ob'] - s['oa']:.2f}s) {'ON' if s['on'] else 'missing'}")
        print("leaks", [round(x, 2) for x in LEAKS], "total", round(TOTAL_OUT, 2))
    elif cmd == "preview": preview([float(x) for x in sys.argv[2:]] or None)
    elif cmd == "all": render()
