#!/usr/bin/env python3
"""Build a vertical Tamil myth-buster (கட்டுக்கதை உடைப்பு) reel.

Voiceover: Sarvam AI text-to-speech (https://api.sarvam.ai/text-to-speech).
Visuals:   rendered frame by frame with Pillow, encoded with ffmpeg.

Usage:
    python3 mythbuster/make_video.py [--script mythbuster/myths.json] [--out output/mythbuster.mp4]

The API key is read from SARVAM_API_KEY (in this cloud environment the network
proxy adds it automatically, so any placeholder value works).
"""
import argparse
import base64
import hashlib
import io
import json
import math
import os
import subprocess
import sys
import urllib.request
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_DIR = os.path.join(ROOT, "assets", "fonts")
W, H, FPS, SR = 1080, 1920, 30, 24000

RED = (239, 50, 64)
GREEN = (34, 197, 94)
YELLOW = (255, 201, 40)
WHITE = (255, 255, 255)


def font(weight, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, f"NotoSansTamil-{weight}.ttf"), size,
                              layout_engine=ImageFont.Layout.RAQM)


# ---------------------------------------------------------------- Sarvam TTS
def tts(text, voice, cache_dir):
    key = hashlib.sha1(json.dumps([text, voice], ensure_ascii=False).encode()).hexdigest()[:16]
    path = os.path.join(cache_dir, key + ".wav")
    if not os.path.exists(path):
        body = {
            "text": text,
            "target_language_code": voice.get("language", "ta-IN"),
            "model": voice.get("model", "bulbul:v3"),
            "speaker": voice.get("speaker", "kavya"),
            "speech_sample_rate": SR,
        }
        if voice.get("pace"):
            body["pace"] = voice["pace"]
        req = urllib.request.Request(
            "https://api.sarvam.ai/text-to-speech",
            data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json",
                     "api-subscription-key": os.environ.get("SARVAM_API_KEY", "proxy-injected")},
        )
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                data = json.load(r)
        except urllib.error.HTTPError as e:
            sys.exit(f"Sarvam TTS failed ({e.code}): {e.read().decode()[:400]}")
        with open(path, "wb") as f:
            f.write(base64.b64decode(data["audios"][0]))
    with wave.open(path) as w:
        assert w.getframerate() == SR, w.getframerate()
        pcm = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
        if w.getnchannels() == 2:
            pcm = pcm.reshape(-1, 2).mean(axis=1)
    return pcm


# ---------------------------------------------------------------- sound fx
def whoosh(dur=0.45):
    n = int(SR * dur)
    t = np.linspace(0, 1, n)
    noise = np.random.default_rng(1).standard_normal(n)
    # crude band-pass sweep: moving-average smoothing of varying width
    out = np.zeros(n)
    k = (40 - 35 * t).astype(int)
    cs = np.concatenate([[0], np.cumsum(noise)])
    idx = np.arange(n)
    lo = np.clip(idx - k, 0, n)
    out = (cs[idx + 1] - cs[lo]) / (idx + 1 - lo)
    return (out * np.sin(np.pi * t) ** 2 * 0.5).astype(np.float32)


def thud(dur=0.35):
    t = np.arange(int(SR * dur)) / SR
    f = 120 * np.exp(-t * 8) + 45
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 10)
    return (s * 0.7).astype(np.float32)


def ding(dur=0.6):
    t = np.arange(int(SR * dur)) / SR
    s = sum(np.sin(2 * np.pi * f * t) * a for f, a in [(880, 1), (1320, .5), (1760, .25)])
    return (s * np.exp(-t * 6) * 0.25).astype(np.float32)


def music_bed(n):
    """Soft pulsing synth pad so the voice isn't over silence."""
    t = np.arange(n) / SR
    bpm = 100
    beat = (t * bpm / 60) % 1
    chords = [(110, 164.8, 220), (98, 146.8, 196), (87.3, 130.8, 174.6), (98, 146.8, 196)]
    bar = ((t * bpm / 60) // 4).astype(int) % 4
    pad = np.zeros(n)
    for i, ch in enumerate(chords):
        m = bar == i
        for f in ch:
            pad[m] += np.sin(2 * np.pi * f * t[m])
    pad *= 0.05
    kick = np.sin(2 * np.pi * (50 + 80 * np.exp(-beat * 30)) * beat / (bpm / 60)) * np.exp(-beat * 12)
    hat_noise = np.random.default_rng(2).standard_normal(n)
    hat = hat_noise * np.exp(-((beat + .5) % 1) * 40) * 0.03
    return (pad + kick * 0.12 + hat).astype(np.float32)


# ---------------------------------------------------------------- drawing
def wrap(draw, text, fnt, max_w):
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=fnt) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def fit_text(text, weight, max_w, max_h, start=78, min_size=44):
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    size = start
    while True:
        f = font(weight, size)
        lines = wrap(d, text, f, max_w)
        lh = int(size * 1.55)
        if len(lines) * lh <= max_h or size <= min_size:
            return f, lines, lh
        size -= 4


def background():
    y = np.linspace(0, 1, H)[:, None]
    x = np.linspace(0, 1, W)[None, :]
    top, bot = np.array([12, 14, 34]), np.array([40, 10, 48])
    img = top + (bot - top) * y[..., None]
    glow = np.exp(-(((x - .5) ** 2) / .08 + ((y - .45) ** 2) / .05))[..., None]
    img = img + glow * np.array([60, 30, 90])
    bg = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    d = ImageDraw.Draw(bg)
    for i in range(-H, W, 60):  # subtle diagonal stripes
        d.line([(i, 0), (i + H, H)], fill=(255, 255, 255, 6), width=2)
    return bg


def header(brand, title, subtitle, idx, total):
    img = Image.new("RGBA", (W, 420), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = font("ExtraBold", 40)
    tw = d.textlength(brand, font=f)
    d.rounded_rectangle([(W - tw) / 2 - 34, 120, (W + tw) / 2 + 34, 190], 35, fill=RED)
    d.text((W / 2, 155), brand, font=f, fill=WHITE, anchor="mm")
    d.text((W / 2, 250), title, font=font("ExtraBold", 64), fill=YELLOW, anchor="mm")
    d.text((W / 2, 320), subtitle, font=font("SemiBold", 40), fill=(220, 220, 235), anchor="mm")
    if idx is not None:  # progress dots
        gap = 56
        x0 = W / 2 - gap * (total - 1) / 2
        for i in range(total):
            c = YELLOW if i == idx else (GREEN if i < idx else (90, 90, 120))
            r = 13 if i == idx else 9
            d.ellipse([x0 + i * gap - r, 385 - r, x0 + i * gap + r, 385 + r], fill=c)
    return img


def x_icon(d, cx, cy, r, color):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)
    k = r * .45
    d.line([(cx - k, cy - k), (cx + k, cy + k)], fill=WHITE, width=int(r * .28))
    d.line([(cx - k, cy + k), (cx + k, cy - k)], fill=WHITE, width=int(r * .28))


def check_icon(d, cx, cy, r, color):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)
    d.line([(cx - r * .45, cy + r * .02), (cx - r * .1, cy + r * .38), (cx + r * .5, cy - r * .35)],
           fill=WHITE, width=int(r * .28), joint="curve")


def card(label, text, color, kind, height):
    cw = W - 120
    img = Image.new("RGBA", (cw + 40, height + 40), (0, 0, 0, 0))
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([20, 30, cw + 20, height + 30], 44, fill=(0, 0, 0, 140))
    img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(14)))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([20, 20, cw + 20, height + 20], 44, fill=(255, 255, 255, 245))
    d.rounded_rectangle([20, 20, cw + 20, 130], 44, fill=color)
    d.rectangle([20, 90, cw + 20, 130], fill=color)
    (x_icon if kind == "myth" else check_icon)(d, 90, 75, 34, (255, 255, 255, 60))
    (x_icon if kind == "myth" else check_icon)(d, 90, 75, 28, WHITE)
    d.ellipse([62, 47, 118, 103], outline=WHITE, width=4)
    (x_icon if kind == "myth" else check_icon)(d, 90, 75, 24, color)
    d.text((140, 75), label, font=font("ExtraBold", 50), fill=WHITE, anchor="lm")
    f, lines, lh = fit_text(text, "Bold", cw - 100, height - 170)
    y = 130 + (height - 130 - len(lines) * lh) / 2 + lh / 2 + 10
    for ln in lines:
        d.text((70, y), ln, font=f, fill=(25, 25, 40), anchor="lm")
        y += lh
    return img


def stamp(word):
    img = Image.new("RGBA", (620, 220), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([10, 10, 610, 210], 26, outline=RED, width=14)
    d.text((310, 112), word, font=font("ExtraBold", 120), fill=RED, anchor="mm")
    return img.rotate(-12, expand=True, resample=Image.BICUBIC)


def title_block(title, subtitle):
    img = Image.new("RGBA", (W, 700), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f, lines, lh = fit_text(title, "ExtraBold", W - 140, 420, start=110, min_size=60)
    y = 330 - len(lines) * lh / 2 + lh / 2
    for ln in lines:
        d.text((W / 2 + 5, y + 6), ln, font=f, fill=(0, 0, 0, 160), anchor="mm")
        d.text((W / 2, y), ln, font=f, fill=WHITE, anchor="mm")
        y += lh
    sf = font("Bold", 48)
    tw = d.textlength(subtitle, font=sf)
    d.rounded_rectangle([(W - tw) / 2 - 36, y + 10, (W + tw) / 2 + 36, y + 100], 45, fill=YELLOW)
    d.text((W / 2, y + 55), subtitle, font=sf, fill=(20, 20, 30), anchor="mm")
    return img


# ---------------------------------------------------------------- animation helpers
def ease_out(p):
    p = min(max(p, 0), 1)
    return 1 - (1 - p) ** 3


def back_out(p):
    p = min(max(p, 0), 1)
    c = 1.70158
    return 1 + (c + 1) * (p - 1) ** 3 + c * (p - 1) ** 2


def with_alpha(img, a):
    if a >= 1:
        return img
    r, g, b, al = img.split()
    al = al.point(lambda v: int(v * a))
    return Image.merge("RGBA", (r, g, b, al))


def place(frame, img, cx, cy, alpha=1.0, scale=1.0):
    if alpha <= 0:
        return
    if scale != 1.0:
        img = img.resize((max(1, int(img.width * scale)), max(1, int(img.height * scale))), Image.BILINEAR)
    img = with_alpha(img, alpha)
    frame.alpha_composite(img, (int(cx - img.width / 2), int(cy - img.height / 2)))


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", default=os.path.join(ROOT, "mythbuster", "myths.json"))
    ap.add_argument("--out", default=os.path.join(ROOT, "output", "mythbuster.mp4"))
    args = ap.parse_args()
    cfg = json.load(open(args.script, encoding="utf-8"))
    voice = cfg["voice"]
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    cache = os.path.join(ROOT, "output", "tts_cache")
    os.makedirs(cache, exist_ok=True)

    # ---- build timeline (seconds) + audio
    print("Generating Sarvam voiceover...")
    segs = []  # list of dicts with type and timing
    voice_track, fx = [], []
    t = 0.0

    def add_voice(pcm, start):
        voice_track.append((start, pcm))
        return len(pcm) / SR

    intro_pcm = tts(cfg["intro"]["narration"], voice, cache)
    d = add_voice(intro_pcm, 0.3)
    fx.append((0.0, whoosh()))
    segs.append(dict(kind="intro", start=0.0, end=0.3 + d + 0.5))
    t = segs[-1]["end"]

    n = len(cfg["myths"])
    for i, m in enumerate(cfg["myths"]):
        s = t
        fx.append((s, whoosh()))
        md = add_voice(tts(m["myth_narration"], voice, cache), s + 0.35)
        bust = s + 0.35 + md + 0.25
        fx.append((bust, thud()))
        fact_in = bust + 0.7
        fx.append((fact_in, ding()))
        fd = add_voice(tts(m["fact_narration"], voice, cache), fact_in + 0.25)
        end = fact_in + 0.25 + fd + 0.7
        segs.append(dict(kind="myth", i=i, start=s, bust=bust, fact_in=fact_in, end=end))
        t = end
        print(f"  myth {i + 1}/{n}: {end - s:.1f}s")

    od = add_voice(tts(cfg["outro"]["narration"], voice, cache), t + 0.3)
    fx.append((t, whoosh()))
    segs.append(dict(kind="outro", start=t, end=t + 0.3 + od + 1.2))
    total = segs[-1]["end"]

    ns = int(total * SR) + SR
    vo = np.zeros(ns, np.float32)
    for st, pcm in voice_track:
        a = int(st * SR)
        vo[a:a + len(pcm)] += pcm
    sfx = np.zeros(ns, np.float32)
    for st, pcm in fx:
        a = int(st * SR)
        sfx[a:a + len(pcm)] += pcm[:ns - a]
    bed = music_bed(ns)
    # duck music under the voice
    env = np.convolve(np.abs(vo), np.ones(SR // 10) / (SR // 10), mode="same")
    duck = 1 - 0.65 * np.clip(env * 25, 0, 1)
    fade = np.minimum(1, np.minimum(np.arange(ns) / SR / 1.0, (total - np.arange(ns) / SR) / 1.5).clip(0))
    mix = vo * 1.0 + sfx * 0.6 + bed * duck * fade
    mix /= max(1.0, np.abs(mix).max() / 0.95)
    wav_path = os.path.join(cache, "_mix.wav")
    with wave.open(wav_path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())

    # ---- pre-render static layers
    print("Rendering layers...")
    bg = background()
    hargs = (cfg["brand"], cfg.get("header_title", "கட்டுக்கதை உடைப்பு"), cfg.get("header_subtitle", "கட்டுக்கதையா? உண்மையா?"))
    headers = {None: header(*hargs, None, n), **{i: header(*hargs, i, n) for i in range(n)}}
    intro_img = title_block(cfg["intro"]["title"], cfg["intro"]["subtitle"])
    outro_img = title_block(cfg["outro"]["title"], cfg["outro"]["subtitle"])
    myth_cards = [card(f"கட்டுக்கதை #{i + 1}", m["myth"], RED, "myth", 470) for i, m in enumerate(cfg["myths"])]
    fact_cards = [card("உண்மை", m["fact"], GREEN, "fact", 560) for m in cfg["myths"]]
    stamp_img = stamp(cfg.get("stamp", "பொய்!"))

    # ---- render frames → ffmpeg
    nframes = int(total * FPS)
    print(f"Encoding {nframes} frames ({total:.1f}s)...")
    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", wav_path,
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", args.out,
    ], stdin=subprocess.PIPE)

    for fi in range(nframes):
        tt = fi / FPS
        seg = next(s for s in segs if s["start"] <= tt < s["end"] or s is segs[-1])
        lt = tt - seg["start"]
        frame = bg.copy()
        # timer bar at the bottom
        d = ImageDraw.Draw(frame)
        d.rectangle([0, H - 14, int(W * tt / total), H], fill=YELLOW)

        if seg["kind"] in ("intro", "outro"):
            frame.alpha_composite(headers[None])
            img = intro_img if seg["kind"] == "intro" else outro_img
            p = ease_out(lt / 0.6)
            pulse = 1 + 0.015 * math.sin(tt * 4)
            place(frame, img, W / 2, 1000 + (1 - p) * 200, alpha=p, scale=pulse)
        else:
            i = seg["i"]
            frame.alpha_composite(headers[i])
            # myth card slides in from right, then moves up when fact arrives
            p_in = ease_out(lt / 0.45)
            p_up = ease_out((tt - seg["fact_in"]) / 0.5)
            cy = 900 - 230 * p_up
            cx = W / 2 + (1 - p_in) * W
            mc = myth_cards[i]
            if tt >= seg["bust"]:
                mc = with_alpha(mc, 1 - 0.35 * ease_out((tt - seg["bust"]) / 0.4))
            place(frame, mc, cx, cy, scale=1 - 0.12 * p_up)
            # BUSTED stamp slams in
            if tt >= seg["bust"]:
                sp = (tt - seg["bust"]) / 0.25
                sc = 2.2 - 1.2 * back_out(sp) if sp < 1 else 1.0
                shake = 0 if sp > 1.6 else math.sin(tt * 90) * 8 * (1 - sp / 1.6)
                place(frame, stamp_img, W / 2 + 160 + shake, cy - 150 + 60 * p_up * 0,
                      alpha=min(1, sp * 2), scale=sc * (1 - 0.25 * p_up))
            # fact card rises from bottom
            if tt >= seg["fact_in"]:
                fp = ease_out((tt - seg["fact_in"]) / 0.5)
                place(frame, fact_cards[i], W / 2, 1300 + (1 - fp) * 700, alpha=fp)
            # fade out at segment end
            out_p = (seg["end"] - tt) / 0.25
            if out_p < 1:
                frame = Image.blend(bg, frame, max(out_p, 0))
        ff.stdin.write(frame.convert("RGB").tobytes())

    ff.stdin.close()
    ff.wait()
    print("Done:", args.out)


if __name__ == "__main__":
    main()
