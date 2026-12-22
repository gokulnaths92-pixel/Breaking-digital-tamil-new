"""Procedural foley sound effects (no samples, no licensing issues). All return float32 mono at SR."""
import numpy as np
from scipy.signal import butter, sosfilt

SR = 24000
_rng = np.random.default_rng(7)


def _t(d):
    return np.arange(int(SR * d)) / SR


def _bp(x, lo, hi, order=4):
    hi = min(hi, SR / 2 - 200)
    return sosfilt(butter(order, [lo, hi], "bandpass", fs=SR, output="sos"), x)


def _lp(x, f, order=4):
    return sosfilt(butter(order, f, "lowpass", fs=SR, output="sos"), x)


def _hp(x, f, order=4):
    return sosfilt(butter(order, f, "highpass", fs=SR, output="sos"), x)


def _norm(x, peak):
    m = np.abs(x).max()
    return (x / m * peak).astype(np.float32) if m > 0 else x.astype(np.float32)


# ------------------------------------------------------------------ broom
def broom_stroke(d=0.42, seed=0):
    """One stroke of a grass broom on a cement floor: bristle hiss + crackle + faint scrape."""
    r = np.random.default_rng(seed)
    t = _t(d)
    env = np.minimum(1, t / 0.05) * np.exp(-np.maximum(0, t - 0.08) * 6.5)
    hiss = _bp(r.standard_normal(len(t)), 1800, 7500) * env
    crackle = np.zeros(len(t))
    idx = r.choice(len(t), size=int(160 * d), replace=False)
    crackle[idx] = r.uniform(-1, 1, len(idx))
    crackle = _bp(crackle, 2500, 9000, 2) * env * 3
    scrape = _bp(r.standard_normal(len(t)), 300, 900, 2) * env * 0.35
    return _norm(hiss + crackle + scrape, 0.55)


SWEEP_RATE = 7.0           # matches the animation: x += 28*sin(7*t)
SWEEP_ON, SWEEP_CYCLE = 1.8, 2.6  # sweep in bursts: 4 strokes, then a short rest


def sweep_active(t):
    return (t % SWEEP_CYCLE) < SWEEP_ON


def broom_sweeping(duration, seed=1):
    """Back-and-forth sweeping in bursts; one stroke per half period of the animation."""
    out = np.zeros(int(SR * duration) + SR, np.float32)
    period = np.pi / SWEEP_RATE
    k = 0
    while k * period < duration:
        t0 = k * period
        if sweep_active(t0) and sweep_active(t0 + period * .5):
            s = broom_stroke(0.40, seed + k) * (0.75 + 0.25 * ((k % 2) == 0)) * 0.6
            a = int(t0 * SR)
            out[a:a + len(s)] += s
        k += 1
    return out[:int(SR * duration)]


# ------------------------------------------------------------------ small objects
def crumbs_scatter(d=0.9, seed=3):
    """Murukku pieces dropping and skittering on the floor: crisp ticks that thin out."""
    r = np.random.default_rng(seed)
    out = np.zeros(int(SR * d))
    t = 0.0
    while t < d - 0.05:
        n = int(SR * 0.012)
        tick = r.standard_normal(n) * np.exp(-np.arange(n) / (SR * 0.002))
        a = int(t * SR)
        out[a:a + n] += tick * r.uniform(0.3, 1.0) * (1 - t / d)
        t += r.exponential(0.03 + t * 0.08)
    return _norm(_hp(out, 1500), 0.45)


def _metal_hit(f0, d, partials=(1, 2.76, 5.40, 8.93), decay=6.0, seed=0):
    r = np.random.default_rng(seed)
    t = _t(d)
    s = np.zeros(len(t))
    for i, p in enumerate(partials):
        s += np.sin(2 * np.pi * f0 * p * r.uniform(.995, 1.005) * t + r.uniform(0, 6)) \
            * np.exp(-t * decay * (1 + i * .7)) / (1 + i)
    click = r.standard_normal(len(t)) * np.exp(-t * 900) * 0.4
    return s + click


def coins_drop(seed=5):
    """A few coins and a gold earring hitting the floor, bouncing, settling + tiny jimikki bells."""
    r = np.random.default_rng(seed)
    out = np.zeros(int(SR * 1.6))
    for c in range(3):
        f0 = r.uniform(2400, 3600)
        t0, gap, amp = c * 0.07, 0.16, 1.0
        while amp > 0.12:
            h = _metal_hit(f0, 0.35, decay=9, seed=int(f0) + int(t0 * 1000)) * amp
            a = int(t0 * SR)
            out[a:a + len(h)] += h[:len(out) - a]
            t0 += gap
            gap *= 0.62
            amp *= 0.55
    for k in range(6):  # small bells on the earring
        h = _metal_hit(5200 + k * 140, 0.25, partials=(1, 2.1, 3.3), decay=14, seed=k) * 0.25
        a = int((0.05 + k * 0.045) * SR)
        out[a:a + len(h)] += h
    return _norm(out, 0.5)


def jewels_slide(duration):
    """Light metallic chatter while the jewels are pushed along the floor."""
    r = np.random.default_rng(11)
    out = np.zeros(int(SR * duration))
    t = 0.2
    while t < duration - 0.3:
        h = _metal_hit(r.uniform(2800, 4200), 0.2, decay=16, seed=int(t * 100)) * r.uniform(.1, .25)
        a = int(t * SR)
        out[a:a + len(h)] += h[:len(out) - a]
        t += r.uniform(0.25, 0.6)
    return out.astype(np.float32)


def plate_set(seed=2):
    """Steel plate placed on the floor."""
    h = _metal_hit(820, 0.9, partials=(1, 1.59, 2.14, 2.65, 3.9), decay=4.5, seed=seed)
    thud = np.sin(2 * np.pi * 110 * _t(0.9)) * np.exp(-_t(0.9) * 30) * 0.8
    return _norm(h + thud, 0.4)


def mat_unroll(d=0.7, seed=4):
    """Palm-leaf / cloth mat flopped on the floor."""
    r = np.random.default_rng(seed)
    t = _t(d)
    env = np.exp(-((t - 0.12) / 0.08) ** 2) + 0.4 * np.exp(-t * 6)
    s = _lp(r.standard_normal(len(t)), 1400) * env
    s += np.sin(2 * np.pi * 70 * t) * np.exp(-np.maximum(0, t - .1) * 25) * (t > .1) * 0.6
    return _norm(s, 0.4)


def dust_puff(d=1.6, seed=6):
    """Soft rising whoosh of dust."""
    r = np.random.default_rng(seed)
    t = _t(d)
    env = np.sin(np.pi * np.minimum(1, t / d)) ** 1.5
    s = _lp(r.standard_normal(len(t)), 900) * env + _bp(r.standard_normal(len(t)), 900, 3000) * env * 0.25
    return _norm(s, 0.35)


def skitter(d=1.4, seed=8):
    """Scorpion / centipede legs scratching on the floor: fast irregular dry clicks."""
    r = np.random.default_rng(seed)
    out = np.zeros(int(SR * d))
    t = 0.0
    while t < d - 0.02:
        n = int(SR * 0.004)
        a = int(t * SR)
        out[a:a + n] += r.standard_normal(n) * r.uniform(.3, 1)
        t += r.choice([0.012, 0.018, 0.025, 0.06, 0.12], p=[.3, .3, .2, .15, .05])
    env = np.minimum(1, np.arange(len(out)) / (SR * .1)) * np.minimum(1, (len(out) - np.arange(len(out))) / (SR * .2))
    return _norm(_bp(out, 2500, 8000) * env, 0.28)


def marker_swish(d=0.35, seed=9):
    """Quick marker stroke (for the red X)."""
    r = np.random.default_rng(seed)
    t = _t(d)
    env = np.sin(np.pi * t / d) ** 2
    s = _bp(r.standard_normal(len(t)), 1500, 6000) * env
    return _norm(s, 0.3)


def flame_whoosh(d=0.8, seed=10):
    """Oil lamp wick catching: soft whoomp."""
    r = np.random.default_rng(seed)
    t = _t(d)
    env = np.minimum(1, t / 0.06) * np.exp(-t * 5)
    s = _lp(r.standard_normal(len(t)), 700) * env + _bp(r.standard_normal(len(t)), 2000, 5000) * env * .15
    return _norm(s, 0.35)


def flame_bed(duration, seed=12):
    """Very quiet flame flutter with occasional crackle."""
    r = np.random.default_rng(seed)
    n = int(SR * duration)
    flutter = _lp(r.standard_normal(n), 250) * (0.6 + 0.4 * np.sin(np.arange(n) / SR * 2 * np.pi * 1.3))
    cr = np.zeros(n)
    idx = r.choice(n, size=max(1, int(duration * 4)), replace=False)
    cr[idx] = r.uniform(-1, 1, len(idx))
    cr = _bp(cr, 2000, 7000, 2) * 6
    return _norm(flutter * 0.6 + cr, 0.08)


def crickets(duration, seed=13):
    """Night ambience: a few crickets at different distances + low room tone."""
    r = np.random.default_rng(seed)
    n = int(SR * duration)
    out = np.zeros(n)
    t = np.arange(n) / SR
    for c in range(3):
        f = r.uniform(4200, 5200)
        amp = [0.05, 0.03, 0.018][c]
        period = r.uniform(0.45, 0.8)
        start = r.uniform(0, period)
        gate = np.zeros(n)
        tt = start
        while tt < duration:
            for p in range(r.integers(2, 4)):  # 2-3 pulses per chirp
                a = int((tt + p * 0.028) * SR)
                b = a + int(0.018 * SR)
                if b < n:
                    gate[a:b] = np.hanning(b - a)
            tt += period * r.uniform(.9, 1.1)
            if r.random() < 0.08:
                tt += r.uniform(0.5, 1.5)  # occasional rest
        out += np.sin(2 * np.pi * f * t) * gate * amp
    room = _lp(r.standard_normal(n), 300) * 0.01
    return (out + room).astype(np.float32)


def room_tone(duration, seed=14):
    r = np.random.default_rng(seed)
    return (_lp(r.standard_normal(int(SR * duration)), 400) * 0.006).astype(np.float32)


# ------------------------------------------------------------------ kolam at the doorstep
def flour_trickle(duration, seed=21):
    """Rice flour running between the fingers onto wet ground: very soft, grainy hiss in strokes."""
    r = np.random.default_rng(seed)
    n = int(SR * duration)
    t = np.arange(n) / SR
    grains = np.zeros(n)
    idx = r.choice(n, size=int(duration * 900), replace=False)
    grains[idx] = r.uniform(-1, 1, len(idx))
    grains = _bp(grains, 3000, 10000, 2) * 2.5 + _bp(r.standard_normal(n), 2500, 8000) * 0.5
    strokes = 0.55 + 0.45 * np.sin(2 * np.pi * 0.9 * t + r.uniform(0, 6)) ** 2  # hand moving along the lines
    env = np.minimum(1, t / 0.15) * np.minimum(1, (duration - t) / 0.3)
    return _norm(grains * strokes * env, 0.07)


def plastic_crinkle(d=0.6, seed=22):
    """Plastic sticker sheet being shown / handled."""
    r = np.random.default_rng(seed)
    out = np.zeros(int(SR * d))
    t = 0.0
    while t < d - 0.03:
        n = int(SR * r.uniform(0.003, 0.012))
        a = int(t * SR)
        out[a:a + n] += r.standard_normal(n) * r.uniform(.2, 1) * np.hanning(n)
        t += r.exponential(0.012)
    env = np.sin(np.pi * np.arange(len(out)) / len(out)) ** 0.7
    return _norm(_bp(out, 1800, 9000) * env, 0.3)


def sparrow_chirp(seed=0):
    """One house-sparrow 'chirrup': two quick down-sweeping syllables with harmonics."""
    r = np.random.default_rng(seed)
    out = []
    for k in range(2):
        d = r.uniform(0.05, 0.08)
        t = _t(d)
        f0 = r.uniform(4200, 5200) - 1800 * t / d + 600 * np.sin(np.pi * t / d)
        ph = 2 * np.pi * np.cumsum(f0) / SR
        env = np.sin(np.pi * t / d) ** 1.5
        s = (np.sin(ph) + 0.3 * np.sin(2 * ph)) * env
        out.append(s)
        out.append(np.zeros(int(SR * r.uniform(0.03, 0.06))))
    return _norm(np.concatenate(out), 0.22)


def sparrows(duration, seed=23, density=1.6):
    """A sparrow chirping now and then (while it is on screen)."""
    r = np.random.default_rng(seed)
    out = np.zeros(int(SR * duration) + SR)
    t = 0.1
    while t < duration - 0.3:
        c = sparrow_chirp(int(t * 100) + seed) * r.uniform(0.6, 1)
        a = int(t * SR)
        out[a:a + len(c)] += c
        t += r.exponential(1 / density) + 0.25
    return out[:int(SR * duration)].astype(np.float32)


def morning_air(duration, seed=24):
    """Open-air morning: faint breeze + a distant bird every few seconds (kept very low)."""
    r = np.random.default_rng(seed)
    n = int(SR * duration)
    breeze = _lp(r.standard_normal(n), 500) * (0.6 + 0.4 * np.sin(np.arange(n) / SR * 2 * np.pi * 0.15)) * 0.008
    birds = sparrows(duration, seed + 1, density=0.25) * 0.12
    return (breeze + birds).astype(np.float32)


# ------------------------------------------------------------------ fable: hen and cobra
def cluck(seed=0, n=2):
    """Hen 'buk-buk': short nasal syllables with formants."""
    r = np.random.default_rng(seed)
    out = []
    for k in range(n):
        d = r.uniform(0.07, 0.11)
        t = _t(d)
        f0 = r.uniform(380, 460) * (1 + 0.25 * np.exp(-t * 40))
        ph = 2 * np.pi * np.cumsum(f0) / SR
        src = np.sign(np.sin(ph)) * 0.5 + np.sin(ph * 2) * 0.3
        s = _bp(src, 600, 2600, 2) * np.sin(np.pi * t / d) ** 0.8
        out += [s, np.zeros(int(SR * r.uniform(0.06, 0.12)))]
    return _norm(np.concatenate(out), 0.3)


def hiss(d=1.0, seed=31):
    r = np.random.default_rng(seed)
    t = _t(d)
    env = np.minimum(1, t / 0.12) * np.minimum(1, (d - t) / 0.35)
    return _norm(_bp(r.standard_normal(len(t)), 3500, 10000) * env, 0.18)


def slither(d=2.0, seed=32):
    r = np.random.default_rng(seed)
    t = _t(d)
    env = (0.6 + 0.4 * np.sin(2 * np.pi * 1.4 * t) ** 2) * np.minimum(1, t / .2) * np.minimum(1, (d - t) / .3)
    s = _bp(r.standard_normal(len(t)), 700, 3500) * env
    return _norm(s, 0.08)


def footsteps(d=2.0, rate=4.0, seed=33):
    """Light bird feet on dirt."""
    r = np.random.default_rng(seed)
    out = np.zeros(int(SR * d))
    t = 0.05
    while t < d - 0.05:
        n = int(SR * 0.03)
        a = int(t * SR)
        out[a:a + n] += _lp(r.standard_normal(n), 1800) * np.exp(-np.arange(n) / (SR * .006)) * r.uniform(.6, 1)
        t += 1 / rate * r.uniform(.85, 1.15)
    return _norm(out, 0.12)


def wing_flap(d=0.6, seed=34):
    r = np.random.default_rng(seed)
    out = np.zeros(int(SR * d))
    for k in range(int(d / 0.09)):
        n = int(SR * 0.07)
        a = int(k * 0.09 * SR)
        out[a:a + n] += _lp(r.standard_normal(n), 1200) * np.hanning(n)
    return _norm(out, 0.25)


def splash(d=1.4, seed=35):
    r = np.random.default_rng(seed)
    t = _t(d)
    env = np.minimum(1, t / 0.02) * np.exp(-t * 3.2)
    s = _bp(r.standard_normal(len(t)), 300, 6000) * env
    bubbles = np.zeros(len(t))
    for k in range(25):
        a = int(r.uniform(0.1, d - 0.2) * SR)
        n = int(SR * 0.03)
        f = r.uniform(500, 1400)
        bubbles[a:a + n] += np.sin(2 * np.pi * f * (1 + np.arange(n) / n) * np.arange(n) / SR) * np.hanning(n) * .3
    return _norm(s + bubbles, 0.45)


def growl(d=1.0, seed=36):
    r = np.random.default_rng(seed)
    t = _t(d)
    f = 70 + 15 * np.sin(2 * np.pi * 7 * t)
    s = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * (0.6 + 0.4 * r.standard_normal(len(t)) * .3)
    env = np.sin(np.pi * t / d) ** .7
    return _norm(_lp(s, 600) * env, 0.35)


def thud(seed=37):
    t = _t(0.5)
    s = np.sin(2 * np.pi * (60 + 60 * np.exp(-t * 30)) * t) * np.exp(-t * 14)
    s += _lp(np.random.default_rng(seed).standard_normal(len(t)), 800) * np.exp(-t * 40) * 0.5
    return _norm(s, 0.5)


def throw_whoosh(d=0.45, seed=38):
    r = np.random.default_rng(seed)
    t = _t(d)
    env = np.sin(np.pi * t / d) ** 2
    return _norm(_bp(r.standard_normal(len(t)), 600, 3000) * env, 0.25)


def bite(seed=39):
    """Fast lunge whoosh + snap."""
    r = np.random.default_rng(seed)
    w = throw_whoosh(0.25, seed) * 1.2
    t = _t(0.25)
    snap = _bp(r.standard_normal(len(t)), 1500, 7000) * np.exp(-t * 60)
    out = np.zeros(int(SR * 0.6))
    out[:len(w)] += w
    a = int(0.2 * SR)
    out[a:a + len(snap)] += snap
    return _norm(out, 0.5)


def leaf_rustle(d=0.6, seed=40):
    r = np.random.default_rng(seed)
    out = np.zeros(int(SR * d))
    t = 0.0
    while t < d - 0.02:
        n = int(SR * r.uniform(0.005, 0.02))
        a = int(t * SR)
        out[a:a + n] += r.standard_normal(n) * np.hanning(n) * r.uniform(.2, 1)
        t += r.exponential(0.015)
    return _norm(_bp(out, 1500, 7000), 0.15)


def night_wind(duration, seed=41):
    r = np.random.default_rng(seed)
    n = int(SR * duration)
    tt = np.arange(n) / SR
    g = 0.5 + 0.5 * np.sin(2 * np.pi * 0.09 * tt + 1) * np.sin(2 * np.pi * 0.05 * tt)
    return (_bp(r.standard_normal(n), 200, 900) * (0.4 + 0.6 * g) * 0.012).astype(np.float32)


def water_lap(duration, seed=42):
    r = np.random.default_rng(seed)
    n = int(SR * duration)
    tt = np.arange(n) / SR
    g = 0.5 + 0.5 * np.sin(2 * np.pi * 0.35 * tt) ** 2
    return (_bp(r.standard_normal(n), 300, 2500) * g * 0.016).astype(np.float32)


def story_bed(n, seed=43):
    """Gentle storybook bed: slow minor pad + sparse music-box notes (no drums)."""
    t = np.arange(n) / SR
    chords = [(110.0, 130.8, 164.8), (87.3, 110.0, 130.8), (130.8, 164.8, 196.0), (98.0, 123.5, 146.8)]  # Am F C G
    bar = (t // 4.0).astype(int) % 4
    pad = np.zeros(n)
    for i, ch in enumerate(chords):
        m = bar == i
        for f in ch:
            pad[m] += np.sin(2 * np.pi * f * t[m]) + 0.3 * np.sin(2 * np.pi * 2 * f * t[m])
    xf = np.minimum(1, np.minimum((t % 4.0) / 0.6, (4.0 - t % 4.0) / 0.6))
    pad *= (0.55 + 0.45 * xf) * 0.025
    mel = [440, 523.3, 659.3, 523.3, 349.2, 440, 523.3, 440, 523.3, 659.3, 784, 659.3, 392, 493.9, 587.3, 493.9]
    box = np.zeros(n)
    nl = int(SR * 1.6)
    tn = np.arange(nl) / SR
    for k in range(int(t[-1] / 1.0) + 1):
        f = mel[k % len(mel)]
        a = int(k * 1.0 * SR)
        note = (np.sin(2 * np.pi * f * tn) + 0.25 * np.sin(2 * np.pi * 3 * f * tn)) * np.exp(-tn * 3.5)
        box[a:a + nl] += note[:max(0, n - a)]
    return (pad + box * 0.018).astype(np.float32)


def jaw_clack(seed=44):
    """Crocodile jaws snapping shut: hard click + low thump."""
    r = np.random.default_rng(seed)
    t = _t(0.25)
    click = _bp(r.standard_normal(len(t)), 900, 5000) * np.exp(-t * 90)
    thump = np.sin(2 * np.pi * 120 * t) * np.exp(-t * 35) * 0.7
    return _norm(click + thump, 0.4)
