"""
Flurry's snow: painting a frame of a scene, and the simulation behind every shake and settle.

Each flake is given its landing frame first and its speed follows, so the last flake lands a few frames before a
section ends and the cover of snow is whole again (see make_art.py for the sections). Deterministic: every random
choice comes from a random.Random seeded by the caller.
"""

import math
import random

from PIL import Image

from scenes import COVER, FAR_FLAKE, FLAKE, FLOOR, FRAME, GROUND, LIFE, H, W, inside, sky_colour

# ---------------------------------------------------------------- painting a frame


def blend(buf, x, y, colour, a):
    """Lays a colour over pixel (x, y) of an RGBA buffer, a in 0..1: "over", so it also works on a see-through
    pixel (a scene drawn with a clear sky, laid over a sky of its own). On an opaque pixel it is a plain mix."""
    if a <= 0 or not (0 <= x < W and 0 <= y < H):
        return
    i = (y * W + x) * 4
    a = min(1.0, a)
    under = buf[i + 3] / 255 * (1 - a)
    out = a + under
    for k in range(3):
        buf[i + k] = round((colour[k] * a + buf[i + k] * under) / out)
    buf[i + 3] = round(255 * out)


# A flake's height is kept to thirds of a pixel: still a glide, and a slow flake changes the picture only when it
# moves a third, which keeps the files small.
STEPS_PER_PIXEL = 3
# The twinkles and flickers of the rest loop move on every this many frames (LIFE is a multiple of it).
LIFE_STEP = 5


def splat(buf, fx, fy, colour, a, mask=None):
    """A flake between two pixels, its light shared between them: one pixel wide and crisp, gliding as it falls."""
    fy = round(fy * STEPS_PER_PIXEL) / STEPS_PER_PIXEL
    x, y0 = round(fx), math.floor(fy)
    wy = fy - y0
    for y, w in ((y0, 1 - wy), (y0 + 1, wy)):
        if w > 0.04 and inside(x, y) and (mask is None or (x, y) not in mask):
            blend(buf, x, y, colour, a * min(1.0, w * 1.25))


class Painter:
    """Paints a scene's frames: the sky and its life for each frame of the idle loop, the scene with any cover."""

    def __init__(self, scene, clear_sky=False):
        """clear_sky: the sky is left see-through, for a sky layer of its own under the scene (night or day)."""
        self.s = scene
        self.blocking = {p for p, v in scene.solid.items() if v[1]}
        self.skies = [bytearray(W * H * 4) if clear_sky else self.sky(f) for f in range(LIFE)]

    def sky(self, f):
        s = self.s
        buf = bytearray(W * H * 4)
        for y in range(H):
            for x in range(W):
                c = sky_colour(min(y, FLOOR))
                i = (y * W + x) * 4
                buf[i : i + 4] = bytes((c[0], c[1], c[2], 255))
        for x, y, b, tw in s.stars:
            if tw:
                b *= 0.65 + 0.35 * math.sin(2 * math.pi * (f / LIFE + x * 0.13))
            blend(buf, x, y, (220, 226, 255), b)
        if s.moon:
            mx, my = s.moon
            disc = [".MM.", "MMMM", "MMMM", ".MM."]
            for j, row in enumerate(disc):
                for i, c in enumerate(row):
                    if c == "M":
                        shade = 0.85 if (i + j) >= 4 else 1.0
                        blend(buf, mx + i, my + j, tuple(round(v * shade) for v in (236, 230, 196)), 1)
            for dx, dy in ((-1, 1), (-1, 2), (4, 1), (4, 2), (1, -1), (2, -1), (1, 4), (2, 4)):
                blend(buf, mx + dx, my + dy, (236, 230, 196), 0.12)
        return buf

    def day_sky(self):
        """The same sky by day: a winter blue, lighter towards the snow, and a pale sun where the moon stands at night.
        Dark enough that a white flake still shows against it; the far flakes are close to it and almost vanish."""
        s = self.s
        buf = bytearray(W * H * 4)
        for y in range(H):
            f = min(y, FLOOR) / FLOOR
            c = (round(52 + 50 * f), round(88 + 52 * f), round(140 + 44 * f))
            for x in range(W):
                i = (y * W + x) * 4
                buf[i : i + 4] = bytes((*c, 255))
        if s.moon:
            mx, my = s.moon
            for dx in range(-2, 6):
                for dy in range(-2, 6):
                    d = math.hypot(dx - 1.5, dy - 1.5)
                    if d > 2.1:
                        blend(buf, mx + dx, my + dy, (255, 236, 190), 0.22 * max(0.0, 1 - (d - 2.1) / 2.2))
            disc = [".SS.", "SSSS", "SSSS", ".SS."]
            for j, row in enumerate(disc):
                for i, c in enumerate(row):
                    if c == "S":
                        blend(buf, mx + i, my + j, (255, 246, 206) if (i + j) < 4 else (250, 232, 176), 1)
        return buf

    def picture(self, buf):
        return Image.frombytes("RGBA", (W, H), bytes(buf))

    def paint(self, f, covered, dx=0, dy=0, far=(), near=()):
        """One frame: life phase f % LIFE; `covered` the pixels wearing snow (a set);
        (dx, dy) the jolt; far and near: flakes as (x, y, alpha)."""
        s = self.s
        phase = f % LIFE // LIFE_STEP * LIFE_STEP
        buf = bytearray(self.skies[phase])
        for fx, fy, a in far:
            splat(buf, fx, fy, FAR_FLAKE, a, self.blocking)
        for (x, y), (colour, _, _, _) in s.solid.items():
            buf[(y * W + x) * 4 : (y * W + x) * 4 + 4] = bytes((*colour, 255))
        for x, y in covered:
            i = (y * W + x) * 4
            buf[i : i + 4] = bytes((*COVER, 255))
        self.life(buf, phase)
        if dx or dy:
            src = bytes(buf)
            for y in range(0, FLOOR + 1):
                for x in range(1, W - 1):
                    sx = min(W - 2, max(1, x - dx))
                    sy = min(FLOOR, max(0, y - dy))
                    i, j = (y * W + x) * 4, (sy * W + sx) * 4
                    buf[i : i + 4] = src[j : j + 4]
        for fx, fy, a in near:
            splat(buf, fx, fy, FLAKE, a)
        for (x, y), (colour, a) in FRAME.items():
            blend(buf, x, y, colour, a / 255)
        return Image.frombytes("RGBA", (W, H), bytes(buf))

    def life(self, buf, phase):
        s = self.s
        t = phase / LIFE
        for x, y, colour, a in s.glow:
            blend(buf, x, y, colour, a / 255)
        for x, y, colour in s.flicker:
            k = 0.86 + 0.08 * math.sin(2 * math.pi * (t * 2 + x * 0.3)) + 0.06 * math.sin(2 * math.pi * (t * 3 + y))
            blend(buf, x, y, tuple(round(v * k) for v in colour), 1)
        for x, y, colour, ph in s.lights:
            k = 0.55 + 0.45 * (0.5 + 0.5 * math.sin(2 * math.pi * (t + ph)))
            blend(buf, x, y, tuple(round(v * k) for v in colour), 1)
        if s.smoke:
            sx, sy = s.smoke
            for puff in (0.0, 0.5):
                u = (t + puff) % 1.0
                y = sy - u * 4
                x = sx + 0.6 * math.sin(u * 5)
                if y >= 0:
                    splat(buf, x, y, (120, 124, 140), 0.45 * (1 - u))
        if s.flutter:
            frames, moments = s.flutter
            which = 1 if (phase % frames) in range(18, 26) or (phase % frames) in range(36, 40) else 0
            for x, y, colour in moments[which]:
                blend(buf, x, y, colour, 1)
        for x, y, lit, dark, start, end in s.switch:
            off = start <= phase < end or start <= phase + LIFE < end
            blend(buf, x, y, dark if off else lit, 1)
        for x, y in s.shimmer:
            k = 0.5 + 0.5 * math.sin(2 * math.pi * (t * 2 + x * 0.9 + y * 1.7))
            if (x + y) % 2 == 0:
                blend(buf, x, y, (200, 204, 176), 0.25 + 0.35 * k)


# ---------------------------------------------------------------- the snow


class Flake:
    """One flake's way: lifted at frame t0 from (x0, y0), up to (xp, yp) by t0 + tb, down to (xt, yt) at frame tl."""

    def __init__(self, x0, y0, xp, yp, t0, tb, xt, yt, tl, rnd, target=None, far=False, melts=False, origin=None):
        self.x0, self.y0, self.xp, self.yp = x0, y0, xp, yp
        self.t0, self.tb, self.xt, self.yt, self.tl = t0, tb, xt, yt, tl
        self.target, self.far, self.melts, self.origin = target, far, melts, origin
        fall = max(1, tl - t0 - tb)
        # Light (slow) flakes flutter more than heavy ones.
        self.amp = rnd.uniform(0.4, 1.0) * min(3.0, 0.6 + fall / 90)
        self.freq = rnd.uniform(0.05, 0.11)
        self.phase = rnd.uniform(0, 2 * math.pi)
        self.bright = rnd.uniform(0.75, 1.0) if not far else rnd.uniform(0.5, 0.8)

    def at(self, f, slosh):
        """Where the flake is at frame f, and how bright: None before it lifts and after it has landed."""
        t = f - self.t0
        if t < 0:
            return None
        fall = self.tl - self.t0 - self.tb
        if t < self.tb:
            u = t / self.tb
            e = 1 - (1 - u) ** 2
            x = self.x0 + (self.xp - self.x0) * e
            y = self.y0 + (self.yp - self.y0) * e
            s = 0.0
        else:
            tf = t - self.tb
            if tf >= fall:
                if self.melts and tf < fall + 5:
                    return (self.xt, self.yt, self.bright * (1 - (tf - fall) / 5))
                return None
            s = tf / fall
            a = 0.18
            g = s * s / (2 * a * (1 - a / 2)) if s < a else (s - a / 2) / (1 - a / 2)
            y = self.yp + (self.yt - self.yp) * g
            h = s * s * (3 - 2 * s)
            x = self.xp + (self.xt - self.xp) * h + self.amp * (1 - s) ** 1.5 * math.sin(self.phase + self.freq * tf * 2 * math.pi)
        x += slosh(f) * (1 - s)
        x = min(W - 2.0, max(1.0, x))
        y = max(0.0, y)
        return (x, y, self.bright)


# How each strength shakes: share of the cover lifted, extra flakes from the ground, far flakes, how high they burst
# (rows), how far sideways, the slosh (px), the jolt (dx per frame, then dy for the wild one), and frames in all.
# How each strength shakes: share of the snow lifted (hard and wild lift it all in the first frame, so they can
# follow any pattern), extra flakes from the ground, far flakes, how high they burst (rows), how far sideways, the
# slosh (px), the jolt (dx per frame, then dy for the wild one), and frames in all.
STRENGTH = {
    1: dict(lift=0.5, extra=10, far=8, peak=(4, 9), side=5, slosh=1.6, frames=200,
            jolt=[1, 1, 0, -1, -1, 0, 1, 1, 0, -1, 0, 0]),
    2: dict(lift=1.0, extra=22, far=12, peak=(1.5, 7.5), side=10, slosh=3.2, frames=300,
            jolt=[2, 1, -1, -2, -2, 0, 2, 2, 0, -1, -2, -1, 1, 1, 0, -1, 0, 1, 0]),
    3: dict(lift=1.0, extra=40, far=20, peak=(0.5, 6.5), side=18, slosh=5.5, frames=350,
            jolt=[2, 2, 0, -2, -2, -1, 1, 2, 2, 0, -2, -2, -1, 1, 2, 1, 0, -1, -2, -1, 0, 1, 1, 0, -1, 0],
            jolt_y=[0, -1, -1, 0, 0, 0, 1, 0, 0, -1, 0, 0, 0, 0, 1, 0]),
}
GENTLE_FRAMES = 200  # an arrival


def landing_times(rnd, n, first, last):
    """n landing frames between first and last, more of them in the middle: the snow thins out gradually."""
    return sorted(round(first + (last - first) * (rnd.random() ** 0.8 * 0.5 + rnd.random() * 0.5)) for _ in range(n))


def assign(rnd, origins, targets, spread):
    """Pairs origins with targets, roughly by position plus some mixing, so snow lands near-ish where it rose.
    Returns the pairs, the origins left over (their flakes melt into the ground) and the targets left over (flakes
    come for them from the ground or the air)."""
    o, t = list(origins), list(targets)
    rnd.shuffle(o)
    rnd.shuffle(t)
    n = min(len(o), len(t))
    o_used = sorted(o[:n], key=lambda p: p[0] + rnd.uniform(-spread, spread))
    t_used = sorted(t[:n], key=lambda p: p[0] + rnd.uniform(-spread, spread))
    return list(zip(o_used, t_used)), o[n:], t[n:]


def launch(kind, st, rnd, origin, start_shown):
    """Where a flake starts and how it rises: (x0, y0, xp, yp, t0, tb). origin: a pixel of snow it leaves, or None
    for a flake already in the air (or kicked up from the ground)."""
    if origin is not None:
        ox, oy = origin
        # A shake. Snow that shows as a pixel until it leaves may wait a few frames; snow drawn as a flake from the
        # first frame (a hard or wild shake) must start at once, or it would be missing from that frame.
        t0 = rnd.randint(0, 5) if start_shown else 0
        return ox, oy, ox + rnd.uniform(-st["side"], st["side"]), min(oy - 1, rnd.uniform(*st["peak"])), t0, rnd.randint(7, 16)
    x0 = rnd.uniform(2, W - 3)
    if kind == "arrive":
        y0 = rnd.uniform(-2, 9)
        return x0, y0, x0, y0, 0, 1
    y0 = GROUND - 0.5 if kind == "shake" else rnd.uniform(2, 11)
    t0 = rnd.randint(0, 6) if kind == "shake" else 0
    return x0, y0, x0 + rnd.uniform(-st["side"], st["side"]), min(y0, rnd.uniform(*st["peak"])), t0, rnd.randint(7, 16)


def plan(scene, kind, strength, seed, start, end):
    """The flakes, the jolt and the length of one section.

    kind: shake (from rest), boost (a shake from snow in the air), arrive.
    start: the snow lying on the scene as the section begins, as a set of pixels (empty when it is in the air, or
    when a hard or wild shake lifts it all in its first frame); end: the pattern it settles into."""
    rnd = random.Random(seed)
    st = STRENGTH[strength]
    jolted = kind in ("shake", "boost")
    frames = st["frames"] if jolted else GENTLE_FRAMES
    first, last = round(frames * 0.22), frames - 6
    start, end = set(start), set(end)

    # What leaves the scene: a share of it, and whatever the end pattern does not have.
    lifted = {p for p in start if rnd.random() < st["lift"]}
    lifted |= start - end
    # Snow piled on a lifted pixel goes with it, so nothing is left hanging.
    for x, y in sorted(lifted, key=lambda p: -p[1]):
        for up in (1, 2):
            if (x, y - up) in start:
                lifted.add((x, y - up))
    targets = end - (start - lifted)

    if start:
        origins = lifted
    elif kind == "shake":
        origins = set(scene.patterns()[0])  # a hard or wild shake: the snow is flakes from the first frame
    else:
        origins = set()
    pairs, spare_origins, spare_targets = assign(rnd, origins, targets, 12 if strength < 3 else 22)
    flakes = []
    for origin, target in pairs + [(None, t) for t in spare_targets]:
        x0, y0, xp, yp, t0, tb = launch(kind, st, rnd, origin, bool(start))
        tl = max(landing_times(rnd, 1, first, last)[0], t0 + tb + 8)
        flakes.append(Flake(x0, y0, min(W - 3.0, max(2.0, xp)), yp, t0, tb, target[0], target[1], tl, rnd, target=target, origin=origin))

    # Snow with nowhere to settle, and extra snow from the ground or the air: it melts into the ground as it lands.
    extra = st["extra"] if jolted else 14 if kind == "arrive" else 6
    for origin in [*spare_origins, *([None] * extra)]:
        x0, y0, xp, yp, t0, tb = launch(kind, st, rnd, origin, bool(start))
        xt = rnd.uniform(2, W - 3)
        tl = max(landing_times(rnd, 1, first, last)[0], t0 + tb + 8)
        flakes.append(Flake(x0, y0, min(W - 3.0, max(2.0, xp)), min(yp, y0), t0, tb, xt, scene.surface(round(xt)) - 0.6, tl, rnd, melts=True, origin=origin))

    # Faint flakes far behind the scene.
    far = st["far"] if jolted else 8 if kind == "arrive" else 3
    for _ in range(far):
        x = rnd.uniform(2, W - 3)
        t0, tb = (0, 1) if kind == "arrive" else (rnd.randint(0, 8), rnd.randint(8, 18))
        y0 = rnd.uniform(-2, 8) if kind == "arrive" else rnd.uniform(7, 11)
        yp = y0 if kind == "arrive" else min(y0, rnd.uniform(0, 6))
        tl = max(landing_times(rnd, 1, first, last)[0], t0 + tb + 8)
        flakes.append(Flake(x, y0, x, yp, t0, tb, x + rnd.uniform(-8, 8), rnd.uniform(9, 11), tl, rnd, far=True, melts=True))

    # Within a column, the lower target lands first.
    by_col = {}
    for fl in flakes:
        if fl.target:
            by_col.setdefault(fl.target[0], []).append(fl)
    for col in by_col.values():
        times = sorted(f.tl for f in col)
        for fl, tl in zip(sorted(col, key=lambda f: -f.target[1]), times):
            fl.tl = max(tl, fl.t0 + fl.tb + 8)

    slosh_amp = st["slosh"] if jolted else 0.8
    period = rnd.uniform(52, 70)
    decay = frames * rnd.uniform(0.22, 0.3)
    sign = rnd.choice((-1, 1))

    def slosh(f):
        return sign * slosh_amp * math.exp(-f / decay) * math.sin(2 * math.pi * f / period)

    return dict(
        flakes=flakes,
        frames=frames,
        jolt=st["jolt"] if jolted else [],
        jolt_y=st.get("jolt_y", []) if jolted else [],
        start=start,
        end=end,
        slosh=slosh,
    )


# How long each picture is held, in frames of 25 a second. The jolt and the burst need every frame; once the snow
# drifts down, a new picture every second or third frame looks the same, and a repeated frame costs a few bytes.
FULL_RATE_FRAMES = 30
HOLD_LATE_FROM = 0.45  # share of a section after which pictures are held three frames instead of two


def held(f, frames):
    """The frame whose picture frame f shows."""
    if f < FULL_RATE_FRAMES:
        return f
    step = 2 if f < frames * HOLD_LATE_FROM else 3
    return f - (f - FULL_RATE_FRAMES) % step


def render(painter, p):
    """The frames of a planned section. Its last frame is the scene at rest in the end pattern: that pattern's idle
    loop starts on the same picture."""
    out = []
    shown = {}
    # A pixel of the start pattern shows until its flake leaves; a target shows from the frame its flake lands.
    leaves = {fl.origin: fl.t0 for fl in p["flakes"] if fl.origin in p["start"]}
    lands = {fl.target: fl.tl for fl in p["flakes"] if fl.target is not None}
    for frame in range(p["frames"]):
        f = held(frame, p["frames"])
        if f in shown:
            out.append(shown[f])
            continue
        covered = {px for px in p["start"] if leaves.get(px, 10**9) > f}
        covered |= {px for px, tl in lands.items() if tl <= f}
        far, near = [], []
        for fl in p["flakes"]:
            where = fl.at(f, p["slosh"])
            if where is not None:
                (far if fl.far else near).append(where)
        dx = p["jolt"][f] if f < len(p["jolt"]) else 0
        dy = p["jolt_y"][f] if f < len(p["jolt_y"]) else 0
        shown[f] = painter.paint(f, covered, dx, dy, far, near)
        out.append(shown[f])
    out[-1] = painter.paint(p["frames"] - 1, p["end"])
    return out


def overlay_frames(flakes, frames, blocking, loop=None):
    """See-through frames with flakes only (for drift and soft snowfall); far ones hidden behind the scene."""
    out = []
    zero = lambda f: 0.0
    for f in range(frames):
        buf = bytearray(W * H * 4)
        for fl in flakes:
            if loop:
                t_shift = (f - fl.start) % loop
                where = fl.at(t_shift + fl.t0, zero)
            else:
                where = fl.at(f, zero)
            if where is None:
                continue
            x, y, a = where
            # On a see-through frame a flake is drawn at full colour with its light as alpha.
            px, y0 = round(x), math.floor(y)
            wy = y - y0
            for py, w in ((y0, 1 - wy), (y0 + 1, wy)):
                w = min(1.0, w * 1.25)
                if w <= 0.05 or not inside(px, py) or (fl.far and (px, py) in blocking):
                    continue
                i = (py * W + px) * 4
                colour = FAR_FLAKE if fl.far else FLAKE
                alpha = min(255, buf[i + 3] + round(255 * a * w))
                buf[i : i + 4] = bytes((*colour, alpha))
        out.append(Image.frombytes("RGBA", (W, H), bytes(buf)))
    return out


def drift_flakes(scene, rnd):
    """One flake, sometimes two, drifting down from the top to whatever is below it."""
    out = []
    n = 2 if rnd.random() < 0.3 else 1
    for k in range(n):
        x = rnd.uniform(4, W - 5)
        xt = x + rnd.uniform(-4, 4)
        yt = scene.surface(round(min(W - 2, max(1, xt)))) - 0.6
        far = k == 1 and rnd.random() < 0.6
        if far:
            yt = rnd.uniform(9, 11)
        t0 = k * rnd.randint(20, 60)
        tl = t0 + rnd.randint(150, 230)
        fl = Flake(x, -1.0, x, -1.0, t0, 1, xt, yt, tl, rnd, far=far, melts=True)
        fl.amp = rnd.uniform(1.0, 2.2)
        out.append(fl)
    return out


def fall_flakes(scene, rnd, loop, count):
    out = []
    for k in range(count):
        x = rnd.uniform(3, W - 4)
        xt = x + rnd.uniform(-5, 5)
        far = rnd.random() < 0.35
        yt = rnd.uniform(9, 11) if far else scene.surface(round(min(W - 2, max(1, xt)))) - 0.6
        life = rnd.randint(140, 260)
        fl = Flake(x, -1.0, x, -1.0, 0, 1, xt, yt, life, rnd, far=far, melts=True)
        fl.amp = rnd.uniform(0.8, 2.0)
        fl.start = round(k * loop / count + rnd.uniform(0, loop / count * 0.8))
        out.append(fl)
    return out


