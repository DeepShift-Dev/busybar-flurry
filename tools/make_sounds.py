#!/usr/bin/env python3
"""
Makes Flurry's sounds: src/sounds/shake1.snd, shake2.snd and shake3.snd, and src/lengths.ts (how long each lasts).

    python3 tools/make_sounds.py

A .snd file is plain samples with no header: 16-bit, little-endian, one channel, 44100 a second. The sounds are
computed here, nothing is recorded or imported: a soft swish of water and snow (noise, smoothed so it is dark and
breathy, swelling and fading) for each shake of the globe, one, two or three of them for the three strengths, and a
faint glassy tinkle of high notes as the snow lifts. Kept quiet on purpose: this is a desk toy.
"""

import math
import random
import struct
from pathlib import Path

RATE = 44100
OUT = Path(__file__).resolve().parent.parent / "src/sounds"
TABLE = Path(__file__).resolve().parent.parent / "src/lengths.ts"


# A swish swells over its first 80 % and fades out over the rest; SWELL shapes the swell (higher is softer at first).
SWELL = 1.6
SWELL_END = 0.8
# Smoothing makes white noise dark and breathy but quiet; this gain brings it back up before the final normalising.
NOISE_GAIN = 3.2
# Each strength's file length in seconds (written to src/lengths.ts for the app) and the gap between swishes.
LENGTHS = [0, 0.7, 1.1, 1.6]
SWISH_GAP = 0.36
PEAK = 0.6  # the loudest sample, as a share of full scale: quiet on purpose


def swish(seconds, volume, seed):
    """Noise through two smoothing passes (a gentle low-pass), under a swell-and-fade envelope."""
    rnd = random.Random(seed)
    n = int(RATE * seconds)
    top = math.sin(math.pi * 0.5) ** SWELL
    out, a, b = [], 0.0, 0.0
    for i in range(n):
        a += (rnd.uniform(-1, 1) - a) * 0.16
        b += (a - b) * 0.3
        u = i / n
        swell = math.sin(0.5 * math.pi * u / SWELL_END) ** SWELL if u < SWELL_END else top * (1 - (u - SWELL_END) / (1 - SWELL_END))
        out.append(b * swell * volume * NOISE_GAIN)
    return out


def tinkle(hz, seconds, volume):
    n = int(RATE * seconds)
    return [volume * math.exp(-7 * i / n) * min(1.0, i / 60) * (math.sin(2 * math.pi * hz * i / RATE) + 0.3 * math.sin(2 * math.pi * hz * 2.4 * i / RATE)) for i in range(n)]


def at(parts, length):
    out = [0.0] * int(RATE * length)
    for start, samples in parts:
        o = int(RATE * start)
        for i, v in enumerate(samples):
            if o + i < len(out):
                out[o + i] += v
    return out


def shake(count, seed):
    rnd = random.Random(seed)
    parts = []
    t = 0.0
    for k in range(count):
        length = 0.42 if k < count - 1 else 0.55
        parts.append((t, swish(length, 0.35 + 0.05 * count, seed * 10 + k)))
        t += SWISH_GAP
    for _ in range(2 + 2 * count):
        parts.append((rnd.uniform(0.05, t), tinkle(rnd.choice((2637, 2960, 3136, 3520, 3951)), 0.35, 0.035)))
    return at(parts, LENGTHS[count])


def save(name, samples):
    OUT.mkdir(parents=True, exist_ok=True)
    peak = max(1e-9, max(abs(v) for v in samples))
    scale = min(1.0, PEAK / peak)
    data = b"".join(struct.pack("<h", round(max(-1, min(1, v * scale)) * 32767)) for v in samples)
    (OUT / f"{name}.snd").write_bytes(data)
    print(f"  src/sounds/{name}.snd: {len(samples) / RATE:.2f} s")


# --- Candidates (Nov 29) -------------------------------------------------------------------------------------------
# Three other sets of shake sounds to choose from, written to sound-candidates/ (outside
# src, so the build does not pack them). Each set keeps the app's lengths and grows from 1 to 3 like the app's own.
#
#     python3 tools/make_sounds.py --candidates
#
#   a  glass bells: a soft shimmer of tiny bells, no noise at all; more bells and a higher reach for a harder shake.
#   b  water and glitter: the water rocking in the jar (a hollow, rounded slosh) under a fine dust of glitter.
#   c  crystal rattle: a muted rattle of small crystals, then a slow tail of sparkles dying away.

CANDIDATES = Path(__file__).resolve().parent.parent / "sound-candidates"
# Pentatonic notes high in the treble (C6 to E7): any of them sound well together.
BELLS = [1047, 1175, 1319, 1568, 1760, 2093, 2349, 2637]


def bell(hz, seconds, volume, attack=0.004):
    """A tiny bell: a few inharmonic partials, the high ones dying first, with a soft attack so it never clicks."""
    n = int(RATE * seconds)
    partials = ((1.0, 1.0, 1.0), (2.76, 0.32, 2.2), (5.40, 0.12, 4.0))
    a = max(1, int(RATE * attack))
    out = []
    for i in range(n):
        t = i / RATE
        v = 0.0
        for ratio, amp, fast in partials:
            v += amp * math.exp(-fast * 3.2 * t / seconds * 2) * math.sin(2 * math.pi * hz * ratio * t)
        out.append(volume * v * min(1.0, i / a))
    return out


def bandpass(samples, hz_of, q):
    """A resonant band-pass whose centre follows hz_of(i): water heard through glass."""
    out, x1, x2, y1, y2 = [], 0.0, 0.0, 0.0, 0.0
    for i, x in enumerate(samples):
        if i % 32 == 0:
            w = 2 * math.pi * hz_of(i) / RATE
            alpha = math.sin(w) / (2 * q)
            a0 = 1 + alpha
            b0, b2 = alpha / a0, -alpha / a0
            a1, a2 = -2 * math.cos(w) / a0, (1 - alpha) / a0
        y = b0 * x + b2 * x2 - a1 * y1 - a2 * y2
        x2, x1, y2, y1 = x1, x, y1, y
        out.append(y)
    return out


def bells_set(count, seed):
    rnd = random.Random(1000 + seed)
    length = LENGTHS[count]
    parts = []
    # A first shimmer at once, then more as the shake goes on; a harder shake reaches the top notes.
    reach = 5 + count
    rings = 4 + 4 * count
    for k in range(rings):
        start = 0.0 if k == 0 else rnd.uniform(0.0, length * 0.62) * (0.5 + 0.5 * k / rings)
        hz = rnd.choice(BELLS[:reach]) * rnd.uniform(0.997, 1.003)
        parts.append((start, bell(hz, min(0.9, length - start), rnd.uniform(0.5, 1.0))))
    return at(parts, length)


def water_set(count, seed):
    rnd = random.Random(2000 + seed)
    length = LENGTHS[count]
    n = int(RATE * length)
    noise = [rnd.uniform(-1, 1) for _ in range(n)]
    # The water rocks to and fro once per shake: the hollow tone glides up and back down.
    rock = 0.5 if count == 1 else (length - 0.45) / count

    def centre(i):
        t = i / RATE
        phase = (t / rock) % 1.0 if t < rock * count else 1.0
        return 380 + 520 * math.sin(math.pi * phase) ** 2

    slosh = bandpass(noise, centre, 5.0)
    out = []
    for i, v in enumerate(slosh):
        u = i / n
        env = min(1.0, u / 0.08) * (1 - u) ** 1.4
        out.append(v * env * 2.6)
    # Glitter: very short, very high grains, thickest while the water moves.
    for _ in range(int(40 * count)):
        start = rnd.uniform(0.02, length * 0.8)
        hz = rnd.uniform(6000, 9500)
        g = int(RATE * 0.012)
        o = int(RATE * start)
        vol = 0.05 * rnd.uniform(0.4, 1.0) * (1 - start / length)
        for i in range(g):
            if o + i < n:
                out[o + i] += vol * math.sin(math.pi * i / g) ** 2 * math.sin(2 * math.pi * hz * i / RATE)
    return out


def rattle_set(count, seed):
    rnd = random.Random(3000 + seed)
    length = LENGTHS[count]
    n = int(RATE * length)
    out = [0.0] * n
    # The rattle: a burst of tiny muted clicks per shake, each a short damped ring around 1.2 to 2.2 kHz.
    rattle_end = 0.22 + 0.16 * count
    clicks = 14 + 12 * count
    for _ in range(clicks):
        start = rnd.uniform(0, rattle_end) ** 1.3 / rattle_end ** 0.3
        hz = rnd.uniform(1200, 2200)
        m = int(RATE * 0.025)
        o = int(RATE * start)
        vol = rnd.uniform(0.3, 1.0) * (1 - 0.5 * start / rattle_end)
        for i in range(m):
            if o + i < n:
                out[o + i] += vol * math.exp(-i / (RATE * 0.004)) * math.sin(2 * math.pi * hz * i / RATE)
    # Muted: a gentle low-pass takes the edge off the clicks.
    a = 0.0
    for i in range(n):
        a += (out[i] - a) * 0.35
        out[i] = a
    # The tail: sparkles thinning out, slow and quiet, after the rattle.
    sparkles = 3 + 3 * count
    for k in range(sparkles):
        start = rattle_end * 0.6 + (length - rattle_end * 0.6 - 0.25) * (k / sparkles) ** 0.8 + rnd.uniform(0, 0.05)
        hz = rnd.choice(BELLS[3:]) * 1.5
        ring = bell(hz, min(0.5, length - start), 0.18 * (1 - 0.6 * k / sparkles), attack=0.006)
        o = int(RATE * start)
        for i, v in enumerate(ring):
            if o + i < n:
                out[o + i] += v
    return out


# Loudest 100 ms aimed at per strength (dBFS): bells sit in the soft range, the other two in the cue range.
CANDIDATE_SETS = {
    "a": (bells_set, (-19.0, -18.0, -17.0)),
    "b": (water_set, (-15.5, -14.5, -13.5)),
    "c": (rattle_set, (-15.5, -14.5, -13.5)),
}


def loudest(samples):
    w = 4410
    s = sum(v * v for v in samples[:w])
    best = s
    for i in range(w, len(samples)):
        s += samples[i] * samples[i] - samples[i - w] * samples[i - w]
        best = max(best, s)
    return math.sqrt(best / min(w, len(samples)))


def save_candidate(name, samples, target_db):
    CANDIDATES.mkdir(parents=True, exist_ok=True)
    # Fade the last 20 ms so nothing is cut off with a click, then set the level; peaks stay at -1 dBFS or lower.
    f = int(RATE * 0.02)
    for i in range(f):
        samples[-1 - i] *= i / f
    scale = 10 ** (target_db / 20) / max(1e-9, loudest(samples))
    peak = max(abs(v) for v in samples) * scale
    scale *= min(1.0, 10 ** (-1.2 / 20) / peak)
    data = b"".join(struct.pack("<h", round(max(-1, min(1, v * scale)) * 32767)) for v in samples)
    (CANDIDATES / f"{name}.snd").write_bytes(data)
    print(f"  sound-candidates/{name}.snd: {len(samples) / RATE:.2f} s")


def candidates():
    for letter, (make, targets) in CANDIDATE_SETS.items():
        for level in (1, 2, 3):
            save_candidate(f"shake{level}-{letter}", make(level, level), targets[level - 1])


def main():
    import sys

    if "--candidates" in sys.argv:
        candidates()
        return
    for level in (1, 2, 3):
        save(f"shake{level}", shake(level, level))
    write_lengths()


def write_lengths():
    ms = ", ".join(str(round(s * 1000)) for s in LENGTHS)
    TABLE.write_text(
        "// Written by tools/make_sounds.py: do not edit.\n\n"
        "/** How long each strength's shake sound lasts, in ms (index 1 gentle, 2 hard, 3 wild): its file's length. */\n"
        f"export const SHAKE_MS = [{ms}] as const;\n"
    )
    print(f"  {TABLE.name}")


if __name__ == "__main__":
    main()
