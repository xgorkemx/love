"""Original sound effects, ambience and a music loop for the PC client,
synthesised from scratch (no samples, no third-party audio): written as
16-bit mono WAV files to pc/assets/audio/.

    python3 tools/pc/build_sounds.py
"""
import os
import wave

import numpy as np

SR = 22050
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "pc", "assets", "audio")
rng = np.random.default_rng(7)


def t(sec):
    return np.arange(int(SR * sec)) / SR


def env(n, a=0.005, d=0.2, curve=4.0):
    x = np.arange(n) / SR
    e = np.minimum(1.0, x / max(a, 1e-4)) * np.exp(-np.maximum(0, x - a) * curve / max(d, 1e-4))
    return e


def lowpass(x, k):
    # one-pole low-pass, k in (0, 1): smaller = darker
    y = np.empty_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc += k * (v - acc)
        y[i] = acc
    return y


def pluck(freq, sec, bright=0.5):
    """A plucked string (Karplus-Strong): a lute-like note."""
    n = int(SR * sec)
    period = max(2, int(SR / freq))
    buf = rng.uniform(-1, 1, period)
    out = np.empty(n)
    for i in range(n):
        v = buf[i % period]
        out[i] = v
        buf[i % period] = 0.5 * (v + buf[(i + 1) % period]) * (0.994 + 0.005 * bright)
    return out * env(n, 0.002, sec * 0.6, 2.5)


def chime(freq, sec):
    x = t(sec)
    s = (np.sin(2 * np.pi * freq * x) + 0.4 * np.sin(2 * np.pi * freq * 2.76 * x)
         + 0.2 * np.sin(2 * np.pi * freq * 5.4 * x))
    return s * env(len(x), 0.003, sec * 0.5, 3.0)


def mix(*parts):
    n = max(len(p) for _, p in parts)
    out = np.zeros(n)
    for off, p in parts:
        o = int(off * SR)
        end = min(n, o + len(p))
        if o < n:
            out[o:end] += p[: end - o]
    return out


def write(name, x, peak=0.85, fade_loop=False):
    x = x / (np.max(np.abs(x)) + 1e-9) * peak
    if fade_loop:  # seamless loop: crossfade the tail into the head
        f = int(SR * 1.0)
        head = x[:f].copy()
        x = x[f:].copy()
        ramp = np.linspace(0, 1, f)
        x[-f:] = x[-f:] * (1 - ramp) + head * ramp
    data = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    os.makedirs(OUT, exist_ok=True)
    with wave.open(os.path.join(OUT, name), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    print("wrote", name, round(len(data) / SR, 2), "s")


# ---------------------------------------------------------------- effects
write("ui_click.wav", chime(1800, 0.06) * 0.6 + rng.uniform(-1, 1, int(SR * 0.06)) * env(int(SR * 0.06), 0.001, 0.01) * 0.3, 0.5)

hit_n = int(SR * 0.22)
hit = lowpass(rng.uniform(-1, 1, hit_n), 0.25) * env(hit_n, 0.001, 0.08, 4)
hit += np.sin(2 * np.pi * 90 * t(0.22) * (1 - t(0.22))) * env(hit_n, 0.001, 0.12, 4) * 0.8
write("hit.wav", hit, 0.8)

sw_n = int(SR * 0.28)
sweep = rng.uniform(-1, 1, sw_n)
k = np.linspace(0.05, 0.6, sw_n)
sw = np.empty(sw_n)
acc = 0.0
for i in range(sw_n):
    acc += k[i] * (sweep[i] - acc)
    sw[i] = acc
write("swing.wav", sw * np.sin(np.linspace(0, np.pi, sw_n)) ** 2, 0.55)

write("coin.wav", mix((0, chime(2093, 0.25)), (0.06, chime(2637, 0.35))), 0.55)
write("levelup.wav", mix(*[(i * 0.11, chime(f, 1.2)) for i, f in enumerate([523, 659, 784, 1047, 1319])]), 0.8)
write("quest_accept.wav", mix((0, pluck(392, 0.9)), (0.12, pluck(587, 1.1))), 0.75)
write("quest_done.wav", mix((0, pluck(523, 1.0)), (0.1, pluck(659, 1.0)), (0.2, pluck(784, 1.2)), (0.32, chime(1047, 1.4))), 0.8)

cast_n = int(SR * 0.7)
cast = np.sin(2 * np.pi * (300 + 500 * t(0.7)) * t(0.7)) * env(cast_n, 0.05, 0.4, 3)
cast += lowpass(rng.uniform(-1, 1, cast_n), 0.2) * env(cast_n, 0.1, 0.4, 3) * 0.6
write("cast.wav", cast, 0.6)

# ---------------------------------------------------------------- ambience
wn = int(SR * 21)
wind = lowpass(rng.uniform(-1, 1, wn), 0.03)
gust = 0.55 + 0.45 * np.sin(2 * np.pi * t(21) / 7.0) * np.sin(2 * np.pi * t(21) / 3.0 + 1.0)
write("ambient_wind.wav", wind * gust, 0.45, fade_loop=True)

# ---------------------------------------------------------------- music
# a slow caravan tune: D minor pentatonic plucks over a drone and a soft drum
bpm = 84
beat = 60.0 / bpm
bars = 16
total = bars * 4 * beat + 1.0
scale = [146.83, 174.61, 196.0, 220.0, 261.63, 293.66, 349.23, 392.0, 440.0]
melody_rng = np.random.default_rng(11)
parts = []
drone = 0.18 * (np.sin(2 * np.pi * 73.42 * t(total)) + 0.5 * np.sin(2 * np.pi * 110.0 * t(total)))
parts.append((0, drone * (0.8 + 0.2 * np.sin(2 * np.pi * t(total) / 9))))
idx = 4
for b in range(bars * 4):
    if b % 4 == 0:
        dn = int(SR * 0.4)
        drum = np.sin(2 * np.pi * 70 * t(0.4) * (1 - 0.6 * t(0.4))) * env(dn, 0.002, 0.15, 5)
        parts.append((b * beat, drum * 0.9))
    if b % 2 == 1:
        parts.append((b * beat, lowpass(rng.uniform(-1, 1, int(SR * 0.08)), 0.5) * env(int(SR * 0.08), 0.001, 0.03) * 0.25))
    for half in (0, 1):
        if melody_rng.random() < (0.75 if half == 0 else 0.35):
            idx = int(np.clip(idx + melody_rng.integers(-2, 3), 0, len(scale) - 1))
            parts.append((b * beat + half * beat / 2, pluck(scale[idx] * 2, 1.6, 0.6) * 0.5))
write("music_caravan.wav", mix(*parts), 0.7, fade_loop=True)

# ---------------------------------------------------------------- alchemy
# (appended last so the random draws of every sound above stay the same)
def hum(f0, f1, sec):
    x = t(sec)
    f = np.linspace(f0, f1, len(x))
    ph = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(ph) + 0.3 * np.sin(2 * ph) + 0.15 * np.sin(3.01 * ph))


n = int(SR * 0.5)
write("alch_open.wav", mix((0, lowpass(rng.uniform(-1, 1, n), 0.08) * np.sin(np.linspace(0, np.pi, n)) ** 2 * 0.8),
                           (0.12, chime(1175, 0.5) * 0.5), (0.2, chime(1568, 0.6) * 0.35)), 0.5)
n = int(SR * 0.2)
write("alch_close.wav", mix((0, lowpass(rng.uniform(-1, 1, n), 0.1) * env(n, 0.003, 0.08) * 0.7), (0.03, chime(880, 0.25) * 0.4)), 0.45)
n = int(SR * 0.12)
write("alch_place.wav", mix((0, lowpass(rng.uniform(-1, 1, n), 0.35) * env(n, 0.001, 0.03, 6.0)), (0.01, chime(2349, 0.18) * 0.5),
                            (0.0, hum(180, 120, 0.12) * env(n, 0.001, 0.05) * 0.6)), 0.55)
x = t(2.0)
start = hum(110, 330, 2.0) * np.minimum(1, x / 1.5) * 0.5 + lowpass(rng.uniform(-1, 1, len(x)), 0.05) * np.minimum(1, x / 2.0) * 0.6
start *= np.minimum(1, (2.0 - x) / 0.08)
write("alch_start.wav", start, 0.5)
write("alch_success.wav", mix(*([(i * 0.07, chime(f, 1.0)) for i, f in enumerate([784, 988, 1175, 1568])]
                               + [(0.3, chime(2093, 1.2) * 0.6)])), 0.7)
n = int(SR * 0.9)
crack = rng.uniform(-1, 1, n) * env(n, 0.001, 0.12, 5.0)
write("alch_fail.wav", mix((0, hum(140, 55, 0.9) * env(n, 0.005, 0.5, 3.0)), (0.0, lowpass(crack, 0.5) * 0.9),
                           (0.05, chime(311, 0.6) * 0.35)), 0.75)
write("alch_rare.wav", mix(*([(i * 0.09, chime(f, 1.6)) for i, f in enumerate([523, 659, 784, 1047, 1319, 1568, 2093])]
                            + [(0.0, hum(220, 440, 1.2) * env(int(SR * 1.2), 0.2, 0.8, 2.0) * 0.4)])), 0.8)


# ---------------------------------------------------------------- variations
# Extra takes of the most repeated effects (hits, swings, coins, casts), so
# the same sample does not play twice in a row (Sound.play picks a take).
# Own random generator: the files above stay byte-for-byte the same.
vr = np.random.default_rng(1207)


def hit_take(sec, thump, bright):
    n = int(SR * sec)
    x = lowpass(vr.uniform(-1, 1, n), bright) * env(n, 0.001, sec * 0.36, 4)
    return x + np.sin(2 * np.pi * thump * t(sec) * (1 - t(sec))) * env(n, 0.001, sec * 0.55, 4) * 0.8


def swing_take(sec, k0, k1):
    n = int(SR * sec)
    src = vr.uniform(-1, 1, n)
    k = np.linspace(k0, k1, n)
    out = np.empty(n)
    acc = 0.0
    for i in range(n):
        acc += k[i] * (src[i] - acc)
        out[i] = acc
    return out * np.sin(np.linspace(0, np.pi, n)) ** 2


def cast_take(sec, f0, f1):
    n = int(SR * sec)
    x = np.sin(2 * np.pi * (f0 + (f1 - f0) * t(sec)) * t(sec)) * env(n, 0.05, sec * 0.55, 3)
    return x + lowpass(vr.uniform(-1, 1, n), 0.2) * env(n, 0.1, sec * 0.55, 3) * 0.6


write("hit_2.wav", hit_take(0.2, 75, 0.2), 0.8)
write("hit_3.wav", hit_take(0.25, 110, 0.32), 0.8)
write("swing_2.wav", swing_take(0.24, 0.07, 0.7), 0.55)
write("swing_3.wav", swing_take(0.32, 0.04, 0.5), 0.55)
write("coin_2.wav", mix((0, chime(1976, 0.25)), (0.05, chime(2489, 0.35))), 0.55)
write("coin_3.wav", mix((0, chime(2217, 0.22)), (0.07, chime(2794, 0.32))), 0.55)
write("cast_2.wav", cast_take(0.65, 260, 720), 0.6)
write("cast_3.wav", cast_take(0.75, 340, 860), 0.6)


# ---------------------------------------------------------------- region ambience
# Each loops seamlessly; the game crossfades them by where the player stands.

def band(x, lo, hi):
    """A rough band-pass: the difference of two one-pole low-passes."""
    return lowpass(x, hi) - lowpass(x, lo)


def chirp(f0, f1, sec, vib=0.0, vib_hz=30.0):
    x = t(sec)
    f = f0 + (f1 - f0) * x / sec + vib * np.sin(2 * np.pi * vib_hz * x)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.sin(np.pi * x / sec) ** 2


def gusts(sec, period_a, period_b, depth=0.45):
    return (1 - depth) + depth * (0.5 + 0.5 * np.sin(2 * np.pi * t(sec) / period_a) * np.sin(2 * np.pi * t(sec) / period_b + 1.3))


# the dunes: a dry, hissing sand wind in long gusts
sec = 24
n = int(SR * sec)
hiss = rng.uniform(-1, 1, n)
hiss = hiss - lowpass(hiss, 0.25)                       # only the high, sandy part
body = lowpass(rng.uniform(-1, 1, n), 0.04)
desert = (hiss * 0.35 + body * 1.6) * gusts(sec, 8.0, 3.0, 0.65)
write("ambient_desert.wav", desert, 0.45, fade_loop=True)

# the meadows: a soft breeze and songbirds (trills, two-note whistles, warbles)
sec = 30
n = int(SR * sec)
breeze = lowpass(rng.uniform(-1, 1, n), 0.02) * gusts(sec, 9.0, 4.0, 0.5) * 1.6
parts = [(0, breeze)]
k = 0.4
while k < sec - 2.0:
    kind = rng.integers(0, 3)
    base = rng.uniform(2400, 4200)
    if kind == 0:                                       # a trill
        for i in range(int(rng.integers(5, 11))):
            parts.append((k + i * 0.07, chirp(base, base * 1.15, 0.05) * 0.22))
    elif kind == 1:                                     # a whistle, two notes
        parts.append((k, chirp(base * 0.8, base * 0.82, 0.18) * 0.2))
        parts.append((k + 0.24, chirp(base * 0.62, base * 0.6, 0.24) * 0.2))
    else:                                               # a warble
        parts.append((k, chirp(base, base * 0.7, 0.4, vib=300, vib_hz=22) * 0.16))
    k += rng.uniform(0.6, 2.6)
write("ambient_meadow.wav", mix(*parts), 0.4, fade_loop=True)

# the river: babbling water (moving bands of noise) and little bubbles
sec = 20
n = int(SR * sec)
water = np.zeros(n)
for lo, hi, rate in ((0.04, 0.12, 0.7), (0.1, 0.3, 1.3), (0.2, 0.5, 2.1)):
    w = band(rng.uniform(-1, 1, n), lo, hi)
    mod = 0.55 + 0.45 * np.abs(np.sin(2 * np.pi * t(sec) * rate + rng.uniform(0, 6)) * np.sin(2 * np.pi * t(sec) * rate * 0.37))
    water += w * mod
parts = [(0, water)]
for i in range(140):
    f0 = rng.uniform(300, 900)
    parts.append((rng.uniform(0, sec - 0.2), chirp(f0, f0 * rng.uniform(1.3, 1.9), rng.uniform(0.03, 0.07)) * rng.uniform(0.05, 0.14)))
write("ambient_river.wav", mix(*parts), 0.5, fade_loop=True)

# the pine heights: a deep wind in the needles, a far cuckoo, a woodpecker
sec = 28
n = int(SR * sec)
pines = band(rng.uniform(-1, 1, n), 0.01, 0.06) * gusts(sec, 11.0, 5.0, 0.6) * 2.2
parts = [(0, pines)]
for k in (4.0, 15.5):
    for i in range(2):
        parts.append((k + i * 1.1, chirp(700, 690, 0.22) * 0.12))
        parts.append((k + i * 1.1 + 0.3, chirp(560, 550, 0.32) * 0.12))
for k in (9.0, 22.0):
    for i in range(14):
        tap = band(rng.uniform(-1, 1, int(SR * 0.02)), 0.2, 0.6) * env(int(SR * 0.02), 0.0005, 0.01, 4.0)
        parts.append((k + i * 0.055, tap * 0.5))
write("ambient_forest.wav", mix(*parts), 0.45, fade_loop=True)

# the night: crickets (pulsed high tones) over a faint wind
sec = 16
n = int(SR * sec)
night = [(0, lowpass(rng.uniform(-1, 1, n), 0.015) * 0.8)]
for c in range(5):
    f = rng.uniform(3800, 5200)
    period = rng.uniform(0.45, 0.9)
    k = rng.uniform(0, period)
    while k < sec - 0.2:
        for p in range(int(rng.integers(2, 5))):
            night.append((k + p * 0.035, chirp(f, f, 0.025) * 0.12 * (0.4 + 0.6 * (c % 2))))
        k += period
write("ambient_night.wav", mix(*night), 0.35, fade_loop=True)
