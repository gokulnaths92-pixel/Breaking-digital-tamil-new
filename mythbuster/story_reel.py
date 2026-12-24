#!/usr/bin/env python3
"""Illustrated Tamil "why did elders say this?" reel (story explainer style).

    python3 mythbuster/story_reel.py mythbuster/stories/nail_cutting_night.json [--out output/x.mp4]
    python3 mythbuster/story_reel.py <story.json> --stills    # just a few preview frames

Voiceover: either your own recorded/generated audio files (story "audio_files" + per-line "audio"
[file_index, start_s, end_s]), or Sarvam AI text-to-speech for lines without "audio".
"""
import argparse
import json
import math
import os
import re
import subprocess
import wave

import numpy as np
from PIL import Image

import art
from make_video import SR, music_bed, tts, whoosh
import sfx as foley_fx
import fable_art
import atmosphere as atmo

ROOT = art.ROOT
W, H, FPS = art.W, art.H, 30
LINE_GAP, SCENE_PAD = 0.12, 0.35


def plain(s):
    return s.replace("{", "").replace("}", "")


def chunks(text, max_chars=17, max_words=3):
    """Split marked text into caption chunks. A {highlighted phrase} is kept in one chunk and
    starts a new chunk; quote marks are dropped from captions."""
    text = re.sub(r"\{([^}]*)\}([^\s{]+)", r"{\1\2}", text.replace('"', "").replace("“", "").replace("”", ""))
    groups = []  # list of (words, highlighted)
    for m in re.finditer(r"\{([^}]*)\}|([^{]+)", text):
        if m.group(1) is not None:
            groups.append((m.group(1).split(), True))
        else:
            ws = m.group(2).split()
            if ws and groups and all(not c.isalnum() and not ("\u0b80" <= c <= "\u0bff") for c in ws[0]):
                groups[-1][0][-1] += ws.pop(0)  # punctuation right after a highlight
            if ws:
                groups.append((ws, False))
    out, cur = [], []
    for words, hl in groups:
        if hl:
            if cur and (sum(len(w) for w, _ in cur) + sum(len(w) for w in words) > max_chars + 6):
                out.append(cur)
                cur = []
            elif cur and cur[-1][1]:
                out.append(cur)
                cur = []
            cur += [(w, True) for w in words]
            continue
        for w in words:
            n = sum(len(x) for x, _ in cur) + len(w)
            if cur and (n > max_chars or len(cur) >= max_words):
                out.append(cur)
                cur = []
            cur.append((w, False))
    if cur:
        out.append(cur)
    res = []
    for c in out:
        s, open_ = [], False
        for x, hl in c:
            if hl and not open_:
                s.append("{" + x)
                open_ = True
            elif hl:
                s.append(x)
            else:
                if open_:
                    s[-1] += "}"
                    open_ = False
                s.append(x)
        if open_:
            s[-1] += "}"
        res.append(" ".join(s))
    return res


def pop_sfx(dur=0.12):
    t = np.arange(int(SR * dur)) / SR
    f = 500 + 900 * t / dur
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 30) * 0.35).astype(np.float32)


PUNCH = {
    # presence EQ + tight compression + gain into a limiter + slightly faster delivery (pitch unchanged)
    "strong": "highpass=f=90,equalizer=f=280:t=q:w=1:g=-3,equalizer=f=3200:t=q:w=1.2:g=5,"
              "equalizer=f=7000:t=q:w=1:g=2,acompressor=threshold=0.08:ratio=6:attack=3:release=60:makeup=1,"
              "volume=15dB,alimiter=limit=0.95:attack=2:release=40:level=false,atempo=1.07",
    "mild": "highpass=f=80,equalizer=f=3200:t=q:w=1.2:g=3,acompressor=threshold=0.1:ratio=4:attack=5:"
            "release=80:makeup=1,volume=11dB,alimiter=limit=0.95:attack=2:release=40:level=false,atempo=1.03",
}


def punch(clip, level):
    """Run a voice clip through ffmpeg to make it punchier."""
    raw = (np.clip(clip, -1, 1) * 32767).astype(np.int16).tobytes()
    out = subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", "-",
                          "-af", PUNCH[level], "-f", "s16le", "-ar", str(SR), "-ac", "1", "-"],
                         input=raw, capture_output=True, check=True).stdout
    return np.frombuffer(out, np.int16).astype(np.float32) / 32768


def impact(d=1.2):
    """Deep cinematic hit + short noise burst for the opening word."""
    t = np.arange(int(SR * d)) / SR
    f = 38 + 70 * np.exp(-t * 18)
    boom = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 3.2)
    burst = foley_fx._lp(np.random.default_rng(1).standard_normal(len(t)), 2500) * np.exp(-t * 25) * 0.5
    return (boom + burst).astype(np.float32) * 0.7


def prop_foley(pr, visible):
    """Realistic sound for what a prop does on screen; UI elements keep the soft pop."""
    t0, typ = pr["_t"], pr["type"]
    if "sfx" in pr:  # explicit: [[name, delay, gain, *args], ...]
        out = []
        for e in pr["sfx"]:
            name, dl, g = e[0], e[1] if len(e) > 1 else 0, e[2] if len(e) > 2 else 1
            out.append((t0 + dl, getattr(foley_fx, name)(*e[3:]) * g))
        return out
    if typ in fable_art.PROPS or typ == "burst":
        return []
    if typ == "broom" and pr.get("sweep"):
        return [(t0, foley_fx.broom_sweeping(max(0.5, visible)))]
    if typ == "cross":
        return [(t0, foley_fx.marker_swish())]
    if typ == "crumbs":
        return [(t0, foley_fx.crumbs_scatter())]
    if typ == "jewels":
        out = [(t0, foley_fx.coins_drop() * 0.4)]
        if pr.get("drift"):
            out.append((t0, foley_fx.jewels_slide(max(0.5, visible)) * 0.35))
        return out
    if typ in ("scorpion", "centipede"):
        return [(t0, foley_fx.skitter(1.6 if typ == "centipede" else 1.2, seed=len(typ)))]
    if typ == "dust":
        return [(t0, foley_fx.dust_puff())]
    if typ == "plate":
        return [(t0, foley_fx.plate_set())]
    if typ == "bed":
        return [(t0, foley_fx.mat_unroll())]
    if typ == "lamp":
        return [(t0, foley_fx.flame_whoosh()), (t0, foley_fx.flame_bed(max(0.5, visible)))]
    if typ in ("spot", "ants", "sun", "brain"):
        return []
    if typ == "kolam" and pr.get("draw"):
        return [(t0, foley_fx.flour_trickle(pr["draw"]))]
    if typ == "kolam":
        return []
    if typ == "sticker":
        return [(t0, foley_fx.plastic_crinkle())]
    if typ == "sparrow":
        return [(t0 + 0.2, foley_fx.sparrows(max(0.6, visible - 0.3), seed=int(pr["x"])))]
    return [(t0, pop_sfx() * 0.8)]


def back_out(p):
    p = min(max(p, 0), 1)
    c = 1.9
    return 1 + (c + 1) * (p - 1) ** 3 + c * (p - 1) ** 2


def ease(p):
    p = min(max(p, 0), 1)
    return 1 - (1 - p) ** 3


def scaled(img, s, cache={}):
    if abs(s - 1) < 0.01:
        return img
    key = (id(img), round(s, 2))
    if key not in cache:
        cache[key] = img.resize((max(1, int(img.width * s)), max(1, int(img.height * s))), Image.BILINEAR)
    return cache[key]


def put(frame, img, cx, cy, s=1.0, alpha=1.0):
    if s <= 0.02 or alpha <= 0:
        return
    im = scaled(img, s)
    if alpha < 1:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
    frame.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


def make_prop(pr):
    t = pr["type"]
    if t == "clipper":
        return art.clipper(pr.get("size", 260), crossed=pr.get("crossed", False), card=pr.get("card", False))
    if t == "cross":
        p = art.Pen(pr.get("size", 260), pr.get("size", 260))
        art.cross(p, pr.get("size", 260))
        return p.img()
    if t == "question":
        return art.question(pr.get("size", 300))
    if t == "bubble":
        return art.bubble(pr["text"], pr.get("width", 560), pr.get("tail", "left"))
    if t == "chip":
        return art.chip(pr["icon"], pr.get("label"), pr.get("size", 170))
    if t == "knife":
        return art.knife(pr.get("size", 300))
    if t == "warning":
        return art.warning(pr.get("size", 150))
    if t == "plate":
        return art.plate(pr.get("size", 280))
    if t == "baby":
        return art.baby()
    if t == "nail_bits":
        return art.nail_bits(pr.get("size", 220))
    if t == "broom":
        img = art.broom(pr.get("size", 300), crossed=pr.get("crossed", False), card=pr.get("card", False))
        return img.rotate(pr.get("angle", 0), expand=True, resample=Image.BICUBIC) if pr.get("angle") else img
    if t in ("crumbs", "jewels", "scorpion", "centipede", "dust", "bed"):
        return getattr(art, t)(pr.get("size", 300))
    if t == "spot":
        return art.glow(pr.get("size", 300), color=(255, 226, 170), strength=0.55)
    if t == "lamp":
        return [art.lamp(pr.get("size", 300), f) for f in (0.9, 1.0, 1.1, 0.95)]
    if t in fable_art.PROPS:
        img = fable_art.PROPS[t](pr.get("size", 300), **pr.get("opts", {}))
        if pr.get("flip"):
            img = [i.transpose(Image.FLIP_LEFT_RIGHT) for i in img] if isinstance(img, list) else \
                img.transpose(Image.FLIP_LEFT_RIGHT)
        return img
    if t == "kolam":
        n = max(2, int(pr["draw"] * 10)) if pr.get("draw") else 1
        fr = art.kolam(pr.get("size", 420), steps=n, card=pr.get("card", False))
        fr = fr if isinstance(fr, list) else [fr]
        if pr.get("squash"):
            fr = [f.resize((f.width, int(f.height * pr["squash"])), Image.LANCZOS) for f in fr]
        return fr if len(fr) > 1 else fr[0]
    if t == "sticker":
        return art.sticker(pr.get("size", 320), crossed=pr.get("crossed", False))
    if t == "ants":
        return art.ants(pr.get("size", 360))
    if t == "sparrow":
        fr = [art.sparrow(pr.get("size", 200), k) for k in (0, 0, 0, 0.5, 1, 1, 0.5, 0, 0, 0, 0)]
        return [f.transpose(Image.FLIP_LEFT_RIGHT) for f in fr] if pr.get("flip") else fr
    if t == "sun":
        return art.sun(pr.get("size", 300))
    if t == "brain":
        return art.brain(pr.get("size", 300))
    raise ValueError("unknown prop " + t)


CHAR_DIR = os.path.join(ROOT, "assets", "characters")
CHAR_BASELINE = art.FLOOR + 52  # feet line, as in the reference reel


def make_char(c):
    who = c["who"]
    png = os.path.join(CHAR_DIR, who + ".png")
    if os.path.exists(png):  # characters cut from the reference reel (same look, same size)
        img = Image.open(png).convert("RGBA")
        if c.get("scale"):
            img = img.resize((int(img.width * c["scale"]), int(img.height * c["scale"])), Image.LANCZOS)
        return img.transpose(Image.FLIP_LEFT_RIGHT) if c.get("flip") else img
    if who == "patti":
        return art.patti(c.get("pose", "stand"))
    if who == "thatha":
        return art.thatha(c.get("pose", "stand"))
    if who == "boy":
        holding = (lambda s: art.clipper(s)) if c.get("holding") == "clipper" else None
        return art.boy(holding)
    raise ValueError("unknown character " + who)


SHADOW_AT = {"hen": 0.47, "cobra_lying": 0.2, "cobra_crawl": 0.2, "cobra_coiled": 0.46, "cobra_hood": 0.47,
             "bowl": 0.42, "nest": 0.3}


def rotated(img, ang, cache={}):
    key = (id(img), ang)
    if key not in cache:
        cache[key] = img.rotate(ang, expand=True, resample=Image.BICUBIC)
    return cache[key]


def bent(img, ang, cache={}):
    """Rotate a character about its feet (bottom centre)."""
    key = (id(img), ang)
    if key not in cache:
        pad = Image.new("RGBA", (img.width * 2, img.height * 2))
        pad.alpha_composite(img, (img.width // 2, 0))
        cache[key] = pad.rotate(ang, resample=Image.BICUBIC)
    return cache[key]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("story")
    ap.add_argument("--out")
    ap.add_argument("--stills", action="store_true", help="write preview PNGs instead of a video")
    args = ap.parse_args()
    story = json.load(open(args.story, encoding="utf-8"))
    name = os.path.splitext(os.path.basename(args.story))[0]
    out = args.out or os.path.join(ROOT, "output", name + ".mp4")
    cache = os.path.join(ROOT, "output", "tts_cache")
    os.makedirs(cache, exist_ok=True)
    voice = story.get("voice", {})
    sources = []
    speed = story.get("speed", 1.0)
    for f in story.get("audio_files", []):
        src = os.path.join(ROOT, f)
        if speed != 1.0:  # pitch-preserving time stretch
            fast = os.path.join(cache, "fast_%s_%s.wav" % (speed, f.replace("/", "_")))
            if not os.path.exists(fast):
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-filter:a", "atempo=%s" % speed,
                                "-ac", "1", "-ar", str(SR), fast], check=True)
            src = fast
        with wave.open(src) as w:
            pcm = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
            if w.getnchannels() == 2:
                pcm = pcm.reshape(-1, 2).mean(axis=1)
            if w.getframerate() != SR:  # simple linear resample
                n = int(len(pcm) * SR / w.getframerate())
                pcm = np.interp(np.linspace(0, len(pcm) - 1, n), np.arange(len(pcm)), pcm).astype(np.float32)
        sources.append(pcm)

    def line_audio(ln):
        if "audio" in ln:
            i, a, b = ln["audio"]
            a, b = a / speed, b / speed
            clip = sources[i][int(max(0, a - 0.04) * SR):int((b + 0.08) * SR)].copy()
            r = int(0.02 * SR)
            clip[:r] *= np.linspace(0, 1, r)
            clip[-r:] *= np.linspace(1, 0, r)
            if ln.get("punch"):
                clip = punch(clip, ln["punch"])
            return clip
        return tts(plain(ln["text"]), voice, cache)

    # ------------------------------------------------ timeline
    print("Voiceover...")
    t = 0.0
    voice_clips, sfx, foley = [], [], []
    scenes = []
    for si, sc in enumerate(story["scenes"]):
        start = t
        t += 0.15
        lines = []
        for ln in sc["lines"]:
            ln = {"text": ln} if isinstance(ln, str) else ln
            pcm = line_audio(ln)
            d = len(pcm) / SR
            voice_clips.append((t, pcm))
            caps = []
            if ln.get("caption", True):
                cs = chunks(ln["text"])
                weights = [len(plain(c)) + 2 for c in cs]
                acc = t
                for c, wgt in zip(cs, weights):
                    cd = d * wgt / sum(weights)
                    caps.append((acc, acc + cd, c))
                    acc += cd
            lines.append(dict(start=t, end=t + d, caps=caps))
            t += d + LINE_GAP
        t += SCENE_PAD
        scenes.append(dict(spec=sc, start=start, end=t, lines=lines))
        sfx.append((start, whoosh(0.35)))
        for pr in sc.get("props", []):
            at = pr.get("at", 0)
            if at >= 0:
                li, frac = int(at), at - int(at)
                L = lines[min(li, len(lines) - 1)]
                pr["_t"] = L["start"] + frac * (L["end"] - L["start"])
            else:
                pr["_t"] = start - 1
            pr["_t"] += pr.get("delay", 0)
            if "until" in pr:
                u = pr["until"]
                Lu = lines[min(int(u), len(lines) - 1)]
                pr["_until"] = Lu["start"] + (u - int(u)) * (Lu["end"] - Lu["start"])
            if at >= 0:
                visible = min(pr.get("_until", t), t) - pr["_t"]
                foley.extend(prop_foley(pr, visible))
        if si == 0 and story.get("opening_impact"):
            foley.append((max(0, scenes and 0 or start), impact()))
        amb = {"desert": foley_fx.night_wind, "desert_dark": foley_fx.night_wind, "mountain": foley_fx.night_wind,
               "river": foley_fx.water_lap}.get(sc["bg"])
        if amb:
            foley.append((start, amb(t - start)))
        elif sc["bg"] == "hut":
            foley.append((start, foley_fx.room_tone(t - start) + foley_fx.flame_bed(t - start) * 0.6))
        elif sc["bg"] == "doorstep":  # open air morning, very low
            foley.append((start, foley_fx.morning_air(t - start)))
        elif sc["bg"] != "outro":  # quiet room tone only (no crickets)
            foley.append((start, foley_fx.room_tone(t - start)))
        if sc.get("reason"):
            sfx.append((start + 0.1, pop_sfx(0.2)))
        print(f"  scene {si + 1}: {t - start:.1f}s")
    total = t + 0.4

    # ------------------------------------------------ audio mix
    ns = int(total * SR) + SR
    vo = np.zeros(ns, np.float32)
    for st, pcm in voice_clips:
        a = int(st * SR)
        vo[a:a + len(pcm)] += pcm
    fx = np.zeros(ns, np.float32)
    for st, pcm in sfx:
        a = int(st * SR)
        fx[a:a + len(pcm)] += pcm[:ns - a]
    fol = np.zeros(ns, np.float32)
    for st, pcm in foley:
        a = int(st * SR)
        fol[a:a + len(pcm)] += pcm[:ns - a]
    bed = foley_fx.story_bed(ns) * 2.2 if story.get("music") == "story" else music_bed(ns)
    env = np.convolve(np.abs(vo), np.ones(SR // 10) / (SR // 10), mode="same")
    duck = 1 - 0.6 * np.clip(env * 25, 0, 1)
    tt = np.arange(ns) / SR
    fade = np.clip(np.minimum(tt / 0.8, (total - tt) / 1.2), 0, 1)
    fol_duck = 1 - 0.35 * np.clip(env * 25, 0, 1)  # foley stays audible but sits under the voice
    mix = vo + fx * 0.5 + fol * fol_duck * 0.9 + bed * duck * fade * 0.55
    mix /= max(1.0, np.abs(mix).max() / 0.95)
    wav_path = os.path.join(cache, f"_{name}_mix.wav")
    with wave.open(wav_path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())

    # ------------------------------------------------ pre-render layers
    print("Drawing scenes...")
    film = story.get("film", False)
    ATM = atmo.Atmosphere() if film else None
    bgs = {}
    brand = art.brand_tag()
    outro = art.outro_card()
    glow = art.glow(420)
    dark_vig = art.vignette(0.8)
    cap_cache = {}
    for s in scenes:
        sc = s["spec"]
        if sc["bg"] not in bgs:
            bgs[sc["bg"]] = art.BACKGROUNDS[sc["bg"]]()
            if film and sc["bg"] != "outro":  # slight depth of field: background softer than characters
                bgs[sc["bg"]] = atmo.depth_blur(bgs[sc["bg"]], 1.4)
        s["bg"] = bgs[sc["bg"]]
        s["chars"] = [(c, make_char(c)) for c in sc.get("chars", [])]
        s["props"] = [(p, make_prop(p)) for p in sc.get("props", []) if p["type"] != "burst"]
        s["bursts"] = [atmo.Burst(p["kind"], p["x"], p["y"], p["_t"], n=p.get("n", 24), seed=k + 17 * len(scenes),
                                  floor=p.get("floor"), spread=p.get("spread"), scale=p.get("scale", 1.0))
                       for k, p in enumerate(sc.get("props", [])) if p["type"] == "burst"]
        s["topic"] = art.topic_pill(sc["topic"]) if sc.get("topic") else None
        if sc.get("reason"):
            s["stamp"] = art.reason_stamp(sc["reason"])
            s["badge"] = art.number_badge(sc["reason"])

    def render(ti):
        s = next((x for x in scenes if x["start"] <= ti < x["end"]), scenes[-1])
        sc = s["spec"]
        lt = ti - s["start"]
        frame = s["bg"].copy()
        # characters (gentle idle bob)
        for k, (c, img) in enumerate(s["chars"]):
            bob = math.sin(ti * 3 + k * 1.7) * 4
            if c.get("bend"):  # lean forward and back from the feet (drawing a kolam)
                ang = round(c["bend"] * (0.5 - 0.5 * math.cos(ti * c.get("bend_speed", 2.2))))
                rot = bent(img, ang)
                frame.alpha_composite(rot, (int(c["x"] - rot.width / 2), int(CHAR_BASELINE - rot.height / 2)))
                continue
            frame.alpha_composite(img, (int(c["x"] - img.width / 2), int(CHAR_BASELINE - img.height + bob)))
        if sc["bg"] in ("dark",):
            frame.alpha_composite(dark_vig)
        # props
        for p, img in s["props"]:
            if ti < p["_t"] or ti >= p.get("_until", 1e9):
                continue
            pt = ti - p["_t"]
            sc_ = back_out(pt / 0.35) if pt < 0.35 and p.get("pop", True) else 1.0
            if p["type"] == "lamp":
                fl = 0.75 + 0.1 * math.sin(ti * 13) + 0.05 * math.sin(ti * 31)
                put(frame, glow, p["x"] + 40, p["y"] - 80, alpha=min(1, pt * 2) * fl)
                img = img[int(ti * 8) % len(img)]
            elif isinstance(img, list):
                if p.get("draw"):  # drawn progressively, then stays complete
                    img = img[min(len(img) - 1, int(pt / p["draw"] * (len(img) - 1)))]
                    sc_ = 1.0
                else:
                    img = img[int(pt * p.get("fps", 8)) % len(img)]
            if p["type"] == "sun":
                sc_ *= 1 + 0.04 * math.sin(ti * 2.5)
            if p["type"] == "question":
                sc_ *= 1 + 0.05 * math.sin(ti * 6)
            x, y = p["x"], p["y"]
            lift = 0.0
            if p.get("move"):  # eased move [dx, dy, seconds]
                dx, dy, md = p["move"]
                if p.get("move_ease") == "bounce":
                    e = atmo.bounce(pt / md)
                else:
                    e = ease(pt / md) if p.get("ease", True) else min(1, pt / md)
                x += dx * e
                y += dy * e
                if p.get("arc"):  # thrown: parabola from gravity
                    q = min(1, pt / md)
                    y -= 4 * p["arc"] * q * (1 - q)
                if p.get("bob") and pt < md:  # little hops while walking
                    lift = abs(math.sin(pt * p["bob"])) * 16
            elif p.get("bob"):
                lift = abs(math.sin(pt * p["bob"])) * 6
            y -= lift
            if p.get("lunge"):  # [dx, dy, seconds]: one strike out and back
                ldx, ldy, ld = p["lunge"]
                q = min(1, pt / ld)
                k = math.sin(math.pi * q) ** 0.6 if q < 1 else 0
                x += ldx * k
                y += ldy * k
            if p.get("gravity"):  # [g, floor_y]: falls and settles
                g, fl = p["gravity"]
                y = min(fl, y + 0.5 * g * pt * pt)
            if p.get("rot_anim"):  # [a0, a1, seconds] with bounce (falling over)
                a0, a1, rd = p["rot_anim"]
                ang = int(round(a0 + (a1 - a0) * atmo.bounce(pt / rd)))
                img = rotated(img, ang)
            if p.get("sway"):  # [ax, ay, speed]: back-and-forth (e.g. crocodile lunging)
                ax, ay, sp = p["sway"]
                k = max(0.0, math.sin(pt * sp))
                x += ax * k
                y += ay * k
            if p.get("shake") and pt < p.get("shake_t", 1.4):
                x += math.sin(pt * 55) * p["shake"]
            if p.get("breathe"):
                sc_ *= 1 + 0.015 * math.sin(ti * 2.2)
            if p.get("drift"):  # slow movement after appearing (px per second)
                x += p["drift"][0] * pt
                y += p["drift"][1] * pt
            if p.get("sweep"):  # back-and-forth sweeping in bursts (same timing as the sound)
                ph = pt % foley_fx.SWEEP_CYCLE
                if ph < foley_fx.SWEEP_ON:
                    x += 28 * math.sin(pt * foley_fx.SWEEP_RATE)
            if p["type"] == "dust":
                sc_ *= 1 + 0.06 * math.sin(ti * 3)
            al = 1.0 - min(1.0, pt / p["fade_out"]) if p.get("fade_out") else 1.0
            if film and p["type"] in SHADOW_AT:
                base_img = img
                gy = p.get("ground", y + lift + base_img.height * SHADOW_AT[p["type"]] * sc_)
                draw_w = base_img.width * (0.55 if p["type"] != "cobra_hood" else 0.7) * sc_
                atmo.draw_shadow(frame, x, gy, draw_w, lift)
            put(frame, img, x, y, sc_, alpha=al)
        for b in s["bursts"]:
            b.draw(frame, ti)
        if film:
            ATM.draw(frame, sc["bg"], ti)
        if sc.get("outro"):
            p = ease(lt / 0.5)
            put(frame, outro, W / 2, 900 + (1 - p) * 120, s=0.9 + 0.1 * back_out(lt / 0.5), alpha=p)
        if sc.get("zoom"):  # slow camera push-in
            z0, z1 = sc["zoom"]
            dur = max(0.1, s["end"] - s["start"])
            z = z0 + (z1 - z0) * ease(lt / dur)
            if z > 1.001:
                cx, cy = sc.get("zoom_c", [W / 2, 1000])
                cw, ch = W / z, H / z
                x0 = min(max(0, cx - cw / 2), W - cw)
                y0 = min(max(0, cy - ch / 2), H - ch)
                frame = frame.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))
        # UI overlay
        frame.alpha_composite(brand, (34, 90))
        if s["topic"]:
            put(frame, s["topic"], W / 2, 250, s=back_out(lt / 0.3) if lt < 0.3 else 1)
        if sc.get("reason"):
            if lt < 1.3:
                p = back_out(lt / 0.4)
                put(frame, s["stamp"], W / 2, 760, s=p, alpha=min(1, (1.3 - lt) / 0.25))
            if lt > 0.9:
                put(frame, s["badge"], W - 100, 400, s=back_out((lt - 0.9) / 0.3) if lt < 1.2 else 1)
        # captions
        for L in s["lines"]:
            for a, b, text in L["caps"]:
                if a <= ti < b + (LINE_GAP if text == L["caps"][-1][2] else 0):
                    if text not in cap_cache:
                        cap_cache[text] = art.caption(text)
                    cs = back_out((ti - a) / 0.18) * 0.12 + 0.88 if ti - a < 0.18 else 1
                    put(frame, cap_cache[text], W / 2, 1440, s=cs)
        return ATM.post(frame, sc["bg"], int(ti * FPS)) if film else frame.convert("RGB")

    if args.stills:
        os.makedirs(os.path.join(ROOT, "output", "stills"), exist_ok=True)
        for k, s in enumerate(scenes):
            ti = s["end"] - SCENE_PAD - 0.3
            render(ti).save(os.path.join(ROOT, "output", "stills", f"{name}_{k + 1}.png"))
        print("stills written to output/stills/")
        return

    nframes = int(total * FPS)
    print(f"Encoding {nframes} frames ({total:.1f}s)...")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", wav_path, "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
        "-af", "alimiter=limit=0.89:level=false,loudnorm=I=-15:TP=-1.5:LRA=11", "-ar", "48000",
        "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out,
    ], stdin=subprocess.PIPE)
    for fi in range(nframes):
        ff.stdin.write(render(fi / FPS).tobytes())
    ff.stdin.close()
    ff.wait()
    print("Done:", out)


if __name__ == "__main__":
    main()
