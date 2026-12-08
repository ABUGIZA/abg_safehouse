"""Build the sound effects of abg_safehouse (system Python: numpy + scipy, ffmpeg on PATH).

    python make_sounds.py <Kenney "Impact Sounds" Audio folder> <out dir (html/sounds)>

Impacts (clunks, thuds, clicks) are real recordings from Kenney's "Impact Sounds" pack (CC0, www.kenney.nl).
The continuous layers (sliding rumble, friction, motor, air hiss, beeps) are synthesized here and timed to the
animations: bed 2.5 s, door 3.0 s in three steps (sink back 0-0.75 s, hold, slide 1.2-3.0 s), panel 0.6 s.
"""
import os
import subprocess
import sys

import numpy as np
from scipy import signal

SR = 44100
SRC, OUT = sys.argv[1], sys.argv[2]
rng = np.random.default_rng(7)


def load(name, gain=1.0, pitch=1.0):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(SRC, name + ".ogg"), "-f", "f32le", "-ac", "1", "-ar", str(int(SR / pitch)), "-"],
                         capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.float32).astype(np.float64)
    m = np.abs(a).max()
    return a / m * gain if m > 0 else a


def silence(sec):
    return np.zeros(int(sec * SR))


def put(buf, snd, at):
    i = int(at * SR)
    n = min(len(snd), len(buf) - i)
    if n > 0:
        buf[i:i + n] += snd[:n]


def band(x, lo, hi, order=3):
    if lo and hi:
        sos = signal.butter(order, [lo, hi], "bandpass", fs=SR, output="sos")
    elif lo:
        sos = signal.butter(order, lo, "highpass", fs=SR, output="sos")
    else:
        sos = signal.butter(order, hi, "lowpass", fs=SR, output="sos")
    return signal.sosfilt(sos, x)


def noise(sec):
    return rng.standard_normal(int(sec * SR))


def env_move(sec, edge=0.18):
    """Loudness of something that eases in and out (speed of a smoothstep move)."""
    t = np.linspace(0, 1, int(sec * SR))
    e = np.sin(np.pi * t) ** 0.7
    return e * np.clip(t / edge, 0, 1) * np.clip((1 - t) / edge, 0, 1) ** 0.5


def lfo(sec, rate, depth):
    n = int(sec * SR)
    x = band(noise(sec), None, rate, 2)
    x = x / (np.abs(x).max() + 1e-9)
    return 1.0 - depth + depth * (x * 0.5 + 0.5)


def rumble(sec, lo=38, hi=170, grit=10.0):
    x = band(noise(sec), lo, hi)
    x /= np.abs(x).max()
    return x * lfo(sec, grit, 0.55)


def scrape(sec, lo=350, hi=2600, grit=45.0):
    x = band(noise(sec), lo, hi, 2)
    x /= np.abs(x).max()
    g = band(noise(sec), None, grit, 2)
    g = np.clip(g / (np.abs(g).max() + 1e-9) * 2.2, 0, 1) ** 1.5
    return x * (0.25 + 0.75 * g)


def motor(sec, f0, f1, harm=7):
    n = int(sec * SR)
    t = np.linspace(0, 1, n)
    speed = np.sin(np.pi * np.clip(t, 0, 1)) ** 0.5
    f = f0 + (f1 - f0) * speed + 2.0 * np.sin(2 * np.pi * 5.5 * t * sec)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = sum(np.sin(ph * k + k) / k ** 1.3 for k in range(1, harm + 1))
    x += 0.25 * band(noise(sec), 900, 3500, 2) * (0.5 + 0.5 * np.sin(ph * 0.5))
    return band(x / np.abs(x).max(), 60, 4200, 2)


def hiss(sec):
    x = band(noise(sec), 2500, 9000, 2)
    return x / np.abs(x).max() * np.exp(-np.linspace(0, 6, len(x)))


def tone(freq, sec, kind="sine"):
    t = np.arange(int(sec * SR)) / SR
    x = np.sin(2 * np.pi * freq * t)
    if kind == "soft":
        x = 0.8 * x + 0.2 * np.sin(2 * np.pi * freq * 2 * t)
    if kind == "buzz":
        x = np.tanh(3.0 * x) * 0.7 + 0.3 * np.sin(2 * np.pi * freq * 3.01 * t)
    a = min(len(t), int(0.004 * SR))
    r = min(len(t), int(0.03 * SR))
    e = np.ones(len(t))
    e[:a] = np.linspace(0, 1, a)
    e[-r:] = np.linspace(1, 0, r)
    return x * e


def reverb(x, sec=0.7, mix=0.2, bright=3500):
    ir = band(noise(sec), 120, bright, 2) * np.exp(-np.linspace(0, 7, int(sec * SR)))
    ir[: int(0.006 * SR)] = 0
    wet = signal.fftconvolve(x, ir)[: len(x) + len(ir)]
    wet /= np.abs(wet).max() + 1e-9
    out = np.zeros(len(wet))
    out[: len(x)] = x
    return out * (1 - mix) + wet * mix * np.abs(x).max()


def save(name, x, peak=0.85, tail=0.25):
    x = np.concatenate([x, silence(tail)])
    f = min(len(x), int(0.02 * SR))
    x[-f:] *= np.linspace(1, 0, f)
    x = x / (np.abs(x).max() + 1e-9) * peak
    st = np.stack([x, x], 1)
    pcm = (np.clip(st, -1, 1) * 32767).astype("<i2").tobytes()
    out = os.path.join(OUT, name + ".ogg")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "libvorbis", "-q:a", "5", out],
                   input=pcm, check=True)
    print("sound", name, "%.2fs" % (len(x) / SR), os.path.getsize(out))


def bed(seed, opening):
    global rng
    rng = np.random.default_rng(seed)
    d = 2.5
    b = silence(d + 0.6)
    put(b, load("impactWood_light_00%d" % (1 if opening else 3), 0.5), 0.0)                      # release latch
    put(b, load("impactWood_heavy_00%d" % (0 if opening else 2), 0.45, pitch=0.8), 0.04)         # weight shifts
    mv = env_move(d - 0.1)
    put(b, 0.75 * rumble(d - 0.1, 45, 190, 14) * mv, 0.06)                                       # heavy body rolling
    put(b, 0.33 * scrape(d - 0.1, 500, 3200, 38) * mv, 0.06)                                     # wood on wood floor
    put(b, 0.12 * motor(d - 0.1, 70, 96, 5) * mv, 0.06)                                          # hidden rail hum
    for k in range(9):                                                                           # castor ticks
        put(b, load("impactGeneric_light_00%d" % (k % 5), 0.1 + 0.05 * (k % 3), pitch=1.3), 0.3 + k * 0.24 + 0.02 * (k % 2))
    put(b, load("impactWood_heavy_00%d" % (3 if opening else 4), 0.9, pitch=0.75), d - 0.03)     # stop
    put(b, load("impactPlank_medium_00%d" % (1 if opening else 2), 0.4), d + 0.05)
    return reverb(b, 0.45, 0.12, 5000)


def door(opening):
    global rng
    rng = np.random.default_rng(21 if opening else 22)
    b = silence(3.9)
    if opening:
        for i, t in enumerate((0.0, 0.11, 0.2)):                                                 # bolts retract
            put(b, load("impactMetal_heavy_00%d" % i, 0.7 - 0.12 * i, pitch=0.85), t)
        put(b, 0.45 * hiss(0.7), 0.05)                                                           # seal releases
        mv = env_move(0.72, 0.25)
        put(b, 0.8 * rumble(0.72, 34, 150, 9) * mv, 0.06)                                        # slab sinks back
        put(b, 0.22 * motor(0.72, 55, 80, 6) * mv, 0.06)
        put(b, load("impactPlate_heavy_001", 0.75, pitch=0.7), 0.74)                             # seats in the track
        put(b, load("impactMetal_medium_002", 0.35), 1.12)                                       # drive engages
        mv = env_move(1.8, 0.14)
        put(b, 0.95 * rumble(1.8, 32, 160, 12) * mv, 1.2)                                        # heavy slab slides
        put(b, 0.30 * scrape(1.8, 250, 1800, 26) * mv, 1.2)                                      # concrete on steel
        put(b, 0.30 * motor(1.8, 62, 118, 7) * mv, 1.2)
        for k in range(8):
            put(b, load("impactMetal_light_00%d" % (k % 5), 0.12, pitch=0.9), 1.38 + k * 0.2)    # rollers over joints
        put(b, load("impactMetal_heavy_003", 1.0, pitch=0.7), 2.97)                              # end stop
        put(b, load("impactMining_002", 0.5, pitch=0.6), 2.99)
    else:
        put(b, load("impactMetal_medium_001", 0.4), 0.0)
        mv = env_move(1.8, 0.14)
        put(b, 0.95 * rumble(1.8, 32, 160, 12) * mv, 0.02)
        put(b, 0.30 * scrape(1.8, 250, 1800, 26) * mv, 0.02)
        put(b, 0.30 * motor(1.8, 118, 62, 7) * mv, 0.02)
        for k in range(8):
            put(b, load("impactMetal_light_00%d" % ((k + 2) % 5), 0.12, pitch=0.9), 0.2 + k * 0.2)
        put(b, load("impactPlate_heavy_003", 0.7, pitch=0.7), 1.8)                               # leaves the track
        mv = env_move(0.72, 0.25)
        put(b, 0.8 * rumble(0.72, 34, 150, 9) * mv, 2.25)                                        # slab pushes forward
        put(b, 0.22 * motor(0.72, 80, 55, 6) * mv, 2.25)
        put(b, load("impactMining_004", 0.95, pitch=0.6), 2.97)                                  # seals into the wall
        put(b, load("impactPlate_heavy_000", 0.6, pitch=0.65), 2.98)
        for i, t in enumerate((3.12, 3.24, 3.33)):                                               # bolts lock
            put(b, load("impactMetal_heavy_00%d" % (4 - i), 0.6, pitch=0.9), t)
        put(b, 0.25 * hiss(0.5), 3.1)
    return reverb(b, 0.9, 0.24, 3000)


def panel(opening):
    global rng
    rng = np.random.default_rng(31 if opening else 32)
    b = silence(0.95)
    put(b, load("impactMetal_light_00%d" % (0 if opening else 2), 0.6, pitch=1.2), 0.0)
    mv = env_move(0.52, 0.2)
    put(b, 0.5 * motor(0.52, 190, 330, 6) * mv, 0.05)
    put(b, 0.12 * scrape(0.52, 900, 5000, 60) * mv, 0.05)
    put(b, load("impactPlate_light_00%d" % (1 if opening else 3), 0.8, pitch=1.1), 0.58)
    if opening:
        put(b, 0.3 * tone(1480, 0.05, "soft"), 0.72)
        put(b, 0.3 * tone(1980, 0.07, "soft"), 0.79)
    return reverb(b, 0.5, 0.15, 5000)


def key(i):
    b = silence(0.16)
    put(b, load("impactPlate_light_00%d" % (i % 5), 0.8, pitch=1.5 + 0.08 * i)[: int(0.09 * SR)], 0.0)
    put(b, load("impactGeneric_light_00%d" % ((i + 1) % 5), 0.55, pitch=0.8)[: int(0.1 * SR)], 0.004)
    put(b, 0.12 * tone(2300 + 120 * i, 0.03, "soft"), 0.002)
    return reverb(b, 0.25, 0.08, 6000)


def lamp(on):
    b = silence(0.3)
    put(b, load("impactMetal_light_00%d" % (3 if on else 1), 0.7, pitch=1.9)[: int(0.06 * SR)], 0.0)
    put(b, load("impactGeneric_light_00%d" % (2 if on else 4), 0.8, pitch=1.4)[: int(0.09 * SR)], 0.045 if on else 0.03)
    if on:
        hum = tone(120, 0.18) * np.exp(-np.linspace(0, 5, int(0.18 * SR)))
        put(b, 0.08 * hum, 0.05)
    return reverb(b, 0.3, 0.08, 6000)


def deny():
    b = silence(0.75)
    put(b, 0.7 * tone(196, 0.16, "buzz"), 0.0)
    put(b, 0.7 * tone(165, 0.3, "buzz"), 0.22)
    return reverb(band(b, 90, 5000, 2), 0.5, 0.18, 4000)


def grant():
    b = silence(1.1)
    put(b, 0.5 * tone(880, 0.09, "soft"), 0.0)
    put(b, 0.5 * tone(1174.7, 0.09, "soft"), 0.11)
    put(b, 0.6 * tone(1760, 0.32, "soft") * np.exp(-np.linspace(0, 3, int(0.32 * SR))), 0.22)
    put(b, load("impactMetal_medium_004", 0.5, pitch=0.9), 0.5)
    return reverb(b, 0.6, 0.2, 5000)


def button():
    b = silence(0.4)
    put(b, load("impactMetal_medium_003", 0.8, pitch=1.2)[: int(0.2 * SR)], 0.0)
    put(b, load("impactPlate_medium_002", 0.5, pitch=0.9)[: int(0.25 * SR)], 0.05)
    put(b, 0.2 * tone(660, 0.08, "soft"), 0.12)
    return reverb(b, 0.6, 0.2, 4000)


os.makedirs(OUT, exist_ok=True)
save("bed_open", bed(11, True))
save("bed_close", bed(12, False))
save("door_open", door(True), tail=0.5)
save("door_close", door(False), tail=0.5)
save("panel_open", panel(True), peak=0.6)
save("panel_close", panel(False), peak=0.6)
for i in range(4):
    save("key%d" % i, key(i), peak=0.6, tail=0.1)
save("lamp_on", lamp(True), peak=0.55, tail=0.1)
save("lamp_off", lamp(False), peak=0.55, tail=0.1)
save("deny", deny(), peak=0.55)
save("grant", grant(), peak=0.55)
save("button", button(), peak=0.6)
print("SOUNDS_OK")
