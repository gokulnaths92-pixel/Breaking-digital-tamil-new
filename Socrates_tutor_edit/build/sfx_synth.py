"""Synthesised stand-ins for the user's own SFX (camera_flash, pop, mouse_click,
whoosh, riser, typing). Drop the real files into ../sfx/ with the same names
and the build uses those instead. Each file's peak offset is written to
peaks.json so the build aligns by peak, not start."""
import json, os, wave
import numpy as np

SR = 48000
OUT = os.path.join(os.path.dirname(__file__), "sfx_gen")
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)


def save(name, x):
    x = x / (np.abs(x).max() + 1e-9) * 0.8
    st = np.stack([x, x], 1)
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((st * 32767).astype(np.int16).tobytes())


def lp(x, a):  # one-pole low-pass, a in (0,1)
    y = np.empty_like(x); acc = 0.0
    for i, v in enumerate(x):
        acc += a * (v - acc); y[i] = acc
    return y


def env(n, att, rel):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(att, 1e-4)) * np.exp(-np.maximum(0, t - att) / rel)
    return e


# whoosh: band-swept noise, 0.6 s, peak at 0.3 s
n = int(0.6 * SR); t = np.arange(n) / SR
noise = rng.standard_normal(n)
sweep = 0.02 + 0.25 * np.sin(np.pi * t / 0.6) ** 2
y = np.empty(n); acc = 0.0
for i in range(n):
    acc += sweep[i] * (noise[i] - acc); y[i] = acc
y = y - lp(y, 0.01)
y *= np.sin(np.pi * t / 0.6) ** 2
save("whoosh", y)

# pop: short pitched blip
n = int(0.12 * SR); t = np.arange(n) / SR
f = 900 * np.exp(-t * 18) + 300
y = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.03)
save("pop", y)

# mouse click: two tiny ticks
n = int(0.08 * SR); y = np.zeros(n)
for off, g in ((0, 1.0), (int(0.035 * SR), 0.6)):
    m = int(0.006 * SR)
    y[off:off + m] += g * rng.standard_normal(m) * np.exp(-np.arange(m) / (0.0012 * SR))
y = y - lp(y, 0.05)
save("mouse_click", y)

# typing: 6 key ticks over 0.7 s
n = int(0.75 * SR); y = np.zeros(n)
for k in range(7):
    off = int((0.02 + k * 0.1 + rng.uniform(-0.015, 0.015)) * SR); m = int(0.012 * SR)
    y[off:off + m] += rng.uniform(0.6, 1) * rng.standard_normal(m) * np.exp(-np.arange(m) / (0.002 * SR))
y = y - lp(y, 0.08)
save("typing", y)

# camera flash: bright burst + whine
n = int(0.5 * SR); t = np.arange(n) / SR
y = rng.standard_normal(n) * env(n, 0.003, 0.05)
y = y - lp(y, 0.1)
y += 0.25 * np.sin(2 * np.pi * (3000 + 4000 * t) * t) * env(n, 0.01, 0.15)
save("camera_flash", y)

# riser: 2.6 s noise + rising tone, peak at the end
n = int(2.6 * SR); t = np.arange(n) / SR
e = (t / 2.6) ** 2.2
f = 180 + 900 * (t / 2.6) ** 2
tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.5
nz = rng.standard_normal(n); nz = nz - lp(nz, 0.02 + 0.2 * 0)
y = (tone + 0.35 * nz) * e
y[-int(0.03 * SR):] *= np.linspace(1, 0, int(0.03 * SR))
save("riser", y)

peaks = {}
for f in os.listdir(OUT):
    if f.endswith(".wav"):
        with wave.open(os.path.join(OUT, f)) as w:
            a = np.frombuffer(w.readframes(w.getnframes()), np.int16)[::2].astype(float)
        k = np.convolve(np.abs(a), np.ones(240) / 240, "same")
        peaks[f[:-4]] = round(float(np.argmax(k)) / SR, 3)
json.dump(peaks, open(os.path.join(OUT, "peaks.json"), "w"), indent=1)
print(peaks)
