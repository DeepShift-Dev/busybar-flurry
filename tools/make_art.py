#!/usr/bin/env python3
"""
Draws Flurry's art: every .anim under src/animations, and src/art.ts, the table the app reads them by.

    BUSY_FIRMWARE_SCRIPTS=<busybar-firmware>/scripts python3 tools/make_art.py [--sheets <folder>] [--only <scene>]

The scenes are in scenes.py, the snow simulation in snow.py; this file writes. Everything is drawn pixel by pixel: the five scenes are small pictures written as letters, and the snow is a
simulation of every flake. The frames are packed with the BUSY Bar firmware's own encoder (scripts/seq2anim.py of
github.com/busy-app/busybar-firmware), found in the folder BUSY_FIRMWARE_SCRIPTS names.

What a scene file holds
-----------------------
One .anim per scene, 25 frames a second, every frame the whole front display (the glass, the scene, the snow, the
wooden base) with the sky left see-through: the sky is a layer of its own under it (<scene>_sky, below), so night and
day can change at any moment, even in the middle of a shake. Its sections:

    idle0..idle4    the scene at rest, in each of five patterns of snow (even, drifted left, drifted right, heaped
                    in the middle, banked against the walls); a short loop with a twinkle or a flicker
    arrive          the scene with its snow still in the air, settling (a new scene, or the app starting)
    s1<v><k>        a gentle shake, version v (a, b), from pattern k: it lifts half the snow, so it must start
                    from the pattern showing
    s2<v>, s3<v>    a hard or wild shake: it lifts all the snow in its first frame, so it can follow any pattern
    b<L><v>         a shake of strength L from snow already in the air: a press while the globe still swirls

Every section is played once and ends on a frame exactly like the first frame of its end pattern's rest loop, so the
app follows it with that loop under a fresh element id without a visible step. Each section settles into another
pattern than the one it started from (SECTIONS lists them), so the snow lies a little differently after every shake.
Once the snow only drifts, each picture is held two or three frames (snow.py, held()): a repeated frame costs a few
bytes, and the eye cannot tell.

How a shake is made
-------------------
The snow lying on the scene is a set of "cover" pixels: the top pixel of every roof, branch, hat and of the ground,
found from the picture itself. A shake jolts the scene sideways and lifts some or all of those pixels as flakes.
Each flake bursts upward, sloshes with the water, and falls at its own speed to a pixel of the end pattern (not the
one it came from), which turns white as it lands. Every flake is given its landing frame first and its speed follows,
so the last flake lands a few frames before the section ends and the end pattern is complete. Extra flakes come from the
ground and melt into it as they land; faint far flakes fall behind the scene.

Under it, the sky:

    <scene>_sky     night (the stars twinkling and the moon, a loop), day (a winter blue and a pale sun where the
                    moon stands), dusk (day fading to night in a second) and dawn (the other way). A fade ends on the
                    first frame of the sky it fades to, so the app follows it with that loop.

Between the scenes, the move (one file by night, one by day, shared by all the scenes):

    move_night, move_day   n<i> and p<i>: from scene i to the next or the previous one. The view zooms out from the
                    globe until it stands on a long table in a row of globes, slides along to the next globe, and
                    zooms in to it, about 2.5 seconds. It starts on the globe at rest and ends on a frame exactly
                    like the first frame of the next scene's "arrive" over its sky, so the app follows it with both.

Two more files per scene, see-through, played over it:

    <scene>_drift   sections d0..d7: one flake (sometimes two) drifting down, for the quiet between shakes
    <scene>_fall    a seamless loop of soft snowfall, for "Between shakes: Snowing"

--sheets writes pictures to look at: every scene at rest and moments of a wild shake, and a GIF of one shake.
--only draws one scene's files and leaves src/art.ts as it is.
"""

import json
import os
import random
import sys
import types
from pathlib import Path

from PIL import Image

from scenes import FRAME, LIFE, SCENES, H, W
from snow import Painter, drift_flakes, fall_flakes, overlay_frames, plan, render

HERE = Path(__file__).resolve().parent
APP = HERE.parent
ENCODER = Path(os.environ.get("BUSY_FIRMWARE_SCRIPTS", ""))
OUT = APP / "src/animations"
TABLE = APP / "src/art.ts"

FPS = 25
FALL_LOOP = 400  # frames of the soft snowfall's loop
FALL_FLAKES = 22
DRIFTS = 8  # drifting-flake sections per scene
PATTERNS = 5  # the snow at rest: 0 even, 1 drifted left, 2 drifted right, 3 heaped in the middle, 4 banked against the walls
SEED_STEP = {"arrive": 1, "shake": 100, "boost": 150}
FADE = 25  # frames of dusk and dawn: one second
# Copies of a fade's last frame after it: a play-once section that has ended may show nothing until the loop that
# follows starts, a dark flash under the see-through sky (seen on firmware 1.5.1).
FADE_HOLD = 25
SETTLE_S = 30  # how long check_written waits before reading the sizes back
# The move between scenes: frames zooming out, sliding along the table, zooming in (62 frames, about 2.5 s).
MOVE_OUT, MOVE_SLIDE, MOVE_IN = 18, 24, 20
MOVE_FRAMES = MOVE_OUT + MOVE_SLIDE + MOVE_IN
PITCH = 96  # from one globe to the next on the table, in the globe's own pixels (72 wide, so 24 between)
ZOOM = 2.0  # at the table, the view is this many times as wide as a globe
LIFT = 12  # rows of wall above a globe at the table; the table's top below it shows 4 rows

# Every section the scene's file holds: (name, kind, strength, from, to). from is the pattern it starts from, -1 when
# any (the snow is in the air, or a hard or wild shake lifts it all in its first frame); to is the pattern it settles
# into. The app picks among those that fit, preferring one that ends on another pattern than the one showing.
SECTIONS = (
    [("arrive", "arrive", 1, -1, 0)]
    + [(f"s1{v}{k}", "shake", 1, k, (k + 1 + i) % PATTERNS) for k in range(PATTERNS) for i, v in enumerate("ab")]
    + [("s2a", "shake", 2, -1, 1), ("s2b", "shake", 2, -1, 3), ("s2c", "shake", 2, -1, 4)]
    + [("s3a", "shake", 3, -1, 2), ("s3b", "shake", 3, -1, 0), ("s3c", "shake", 3, -1, 3)]
    + [("b1a", "boost", 1, -1, 2), ("b1b", "boost", 1, -1, 4), ("b2a", "boost", 2, -1, 0), ("b2b", "boost", 2, -1, 3)]
    + [("b3a", "boost", 3, -1, 1), ("b3b", "boost", 3, -1, 4)]
)

# ---------------------------------------------------------------- writing

WRITTEN = {}


def encoder():
    """The firmware's converter, handed pictures instead of files (it wants colorlog for its command line only)."""
    if not ENCODER.name:
        raise SystemExit("Set BUSY_FIRMWARE_SCRIPTS to the scripts folder of the BUSY Bar firmware (it holds seq2anim.py).")
    sys.modules.setdefault("colorlog", types.ModuleType("colorlog"))
    sys.path.insert(0, str(ENCODER))
    try:
        import seq2anim
    except ImportError as e:
        raise SystemExit(f"The firmware's encoder was not found in {ENCODER} ({e}). Set BUSY_FIRMWARE_SCRIPTS.")

    class Direct:
        @staticmethod
        def open(picture):
            return picture

    seq2anim.Image = Direct
    return seq2anim.BSBAnimConverter()


def save_anim(convert, name, frames, sections=(), opaque=False):
    """Packs frames into src/animations/<name>.anim. Opaque pictures (a scene) need no alpha: rgb888 is smaller."""
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.anim"
    meta = {"fps": FPS, "color_mode": "rgb888" if opaque else "argb8888", "sections": [{"name": n, "start": a, "end": b} for n, a, b in sections]}
    # Written whole under another name, then renamed into place: a file sync (this folder may be in iCloud Drive) once
    # emptied two files seconds after they were written in place, and the bar refused them (Nov 30).
    part = path.with_name(f"{name}.anim.part")
    with open(part, "wb") as out:
        convert._do_convert(meta, frames, out)
        out.flush()
        os.fsync(out.fileno())
    os.replace(part, path)
    size = path.stat().st_size
    WRITTEN[path] = size
    print(f"  {path.relative_to(APP)}: {len(frames)} frames, {size / 1024:.0f} KiB")
    return size


def check_written():
    """Reads every file's size back at the end, and again half a minute later: twice, a file was found empty seconds
    after it was written (the second time, Nov 29, two scene files that then reached the bar empty)."""
    import time

    time.sleep(SETTLE_S)
    bad = [p for p, size in WRITTEN.items() if not p.exists() or p.stat().st_size != size]
    for p in bad:
        print(f"  NOT AS WRITTEN: {p.relative_to(APP)} (run the tool again)")
    if bad:
        raise SystemExit(1)


def on_black(im, scale=8):
    bg = Image.new("RGBA", im.size, (0, 0, 0, 255))
    bg.alpha_composite(im)
    return bg.resize((im.width * scale, im.height * scale), Image.NEAREST)


def sheet(pictures, path, scale=8):
    out = Image.new("RGBA", ((W + 2) * scale, len(pictures) * (H + 2) * scale), (40, 40, 40, 255))
    for i, im in enumerate(pictures):
        out.paste(on_black(im, scale), (scale, i * (H + 2) * scale + scale))
    out.save(path)


class Sections:
    """Frames of one file and the sections that name parts of it."""

    def __init__(self):
        self.frames, self.sections = [], []

    def add(self, name, pictures):
        self.sections.append((name, len(self.frames), len(self.frames) + len(pictures) - 1))
        self.frames.extend(pictures)
        return pictures

    def lengths(self):
        return {name: b - a + 1 for name, a, b in self.sections}


def scene_file(scene, painter, seed):
    """The scene's own file: a rest loop for each pattern, then every section of SECTIONS."""
    patterns = scene.patterns()
    out = Sections()
    for k in range(PATTERNS):
        out.add(f"idle{k}", [painter.paint(f, patterns[k]) for f in range(LIFE)])
    for n, (name, kind, strength, start, end) in enumerate(SECTIONS):
        p = plan(scene, kind, strength, seed + SEED_STEP[kind] + 10 * strength + n, patterns[start] if start >= 0 else set(), patterns[end])
        out.add(name, render(painter, p))
    return out


def fade(a, b, frames):
    """Frames from picture a to picture b, easing in and out; the last is b itself."""
    out = []
    for f in range(1, frames + 1):
        u = f / frames
        out.append(Image.blend(a, b, u * u * (3 - 2 * u)))
    return out


def sky_file(painter):
    """The sky under the scene: night and day loops, and the fades between them."""
    nights = [painter.picture(painter.sky(f)) for f in range(LIFE)]
    day = painter.picture(painter.day_sky())
    out = Sections()
    out.add("night", nights)
    out.add("day", [day, day])
    out.add("dusk", fade(day, nights[0], FADE) + [nights[0]] * FADE_HOLD)
    out.add("dawn", fade(nights[0], day, FADE) + [day] * FADE_HOLD)
    return out


# ---------------------------------------------------------------- the move between scenes

ROOMS = {
    # wall top and bottom, the table's top edge, its front, and the shade a globe casts on it
    "night": ((34, 10, 16), (48, 16, 22), (70, 50, 34), (46, 32, 22), (30, 22, 16)),
    "day": ((150, 62, 58), (168, 78, 70), (150, 108, 68), (118, 82, 50), (96, 66, 40)),
}
# The living room behind the table: one fireplace, wider than a globe, with the fire showing beside the globe in the
# middle, a mantel above with a garland of lights and four stockings. It is a layer of its own
# that stays put while the globes slide past in front, so every move shows the same room behind the table.
# In the room's own pixels at the table: x 0 to 144 is the view when a globe is in the middle (that globe from 36 to
# 108), y from the top of the glass (the table's top at y = H). Drawn in blocks of two: the table view is half size.
HEARTH = {
    "night": {"stone": (64, 50, 46), "stone2": (48, 36, 34), "mantel": (96, 62, 36), "mantel2": (66, 42, 24), "inside": (16, 9, 8),
              "stripe": (40, 12, 18), "green": (30, 72, 38), "green2": (20, 50, 28), "red": (196, 32, 36), "cuff": (205, 205, 205),
              "lights": ((255, 90, 80), (255, 210, 90), (110, 170, 255)), "glow": (110, 46, 20)},
    "day": {"stone": (178, 162, 150), "stone2": (148, 132, 122), "mantel": (132, 88, 52), "mantel2": (100, 64, 36), "inside": (38, 26, 22),
            "stripe": (138, 52, 50), "green": (40, 110, 56), "green2": (28, 82, 40), "red": (214, 40, 44), "cuff": (250, 250, 250),
            "lights": ((240, 80, 70), (240, 190, 60), (90, 150, 240)), "glow": (160, 76, 38)},
}
FIRE = ((255, 210, 90), (255, 140, 40), (220, 70, 30))  # flame tip, body, base
BACK_X0, BACK_X1 = -8, 152  # the room's width: the view at the table and a little more

OUTSIDE = {p for p, (colour, _) in FRAME.items() if colour == (0, 0, 0)}  # black around the glass: the room shows there


def ease(u):
    return u * u * (3 - 2 * u)


def on_table(picture):
    """A globe's picture with the black around its glass made see-through, to stand in the room."""
    im = picture.copy()
    px = im.load()
    for x, y in OUTSIDE:
        px[x, y] = (0, 0, 0, 0)
    return im


def hearth(when, phase):
    """The living room, one picture from BACK_X0 to BACK_X1 and from the room's top to the floor under the table;
    phase (0-2) moves the flames and the lights."""
    wall_top, wall_low = ROOMS[when][:2]
    c = HEARTH[when]
    y0, y1 = -LIFT - 2, H + 6
    im = Image.new("RGBA", (BACK_X1 - BACK_X0, y1 - y0))
    px = im.load()
    for y in range(y0, y1):
        f = min(1, (y - y0) / (H - y0))
        colour = tuple(round(a + (b - a) * f) for a, b in zip(wall_top, wall_low))
        for x in range(BACK_X0, BACK_X1):
            px[x - BACK_X0, y - y0] = (*colour, 255)

    def put(x, y, colour):
        for dx in (0, 1):
            for dy in (0, 1):
                X, Y = x + dx - BACK_X0, y + dy - y0
                if 0 <= X < im.width and 0 <= Y < im.height:
                    px[X, Y] = (*colour, 255)

    def block(x, y, bw, bh, colour):
        for X in range(x, x + bw, 2):
            for Y in range(y, y + bh, 2):
                put(X, Y, colour)

    for x in range(BACK_X0, BACK_X1, 12):  # wallpaper stripes
        block(x, y0, 2, H - y0, c["stripe"])
    # the fireplace: a stone surround from 14 to 130, the dark opening from 24 to 120, a fire across it
    block(14, -4, 116, H + 4, c["stone"])
    for y in range(-4, H, 4):
        for x in range(14 + (2 if (y // 4) % 2 else 0), 130, 8):
            put(x, y, c["stone2"])
    block(24, 2, 96, H - 2, c["inside"])
    block(24, 2, 96, 2, c["glow"])
    for x in range(26, 118, 2):
        put(x, H - 2, c["mantel2"])  # the logs
        seed = (x // 2 * 2654435761 + phase * 40503) % 4294967296
        tall = 2 + (seed >> 13) % 4 * 2 + (2 if (seed >> 7) % 3 == 0 else 0)  # uneven tongues, new ones each phase
        for y in range(H - 2 - tall, H - 2, 2):
            part = 0 if y < H - tall else (1 if y < H - 6 else 2)
            put(x, y, FIRE[part])
    # the mantel, wider than the fireplace, a garland along it with lights
    block(8, -8, 128, 2, c["mantel"])
    block(10, -6, 124, 2, c["mantel2"])
    for k, x in enumerate(range(8, 136, 2)):
        put(x, -10, c["green"] if k % 3 else c["green2"])
        if k % 4 == 1:
            put(x, -12, c["lights"][(k // 4 + phase) % 3])
    # four stockings hanging from the mantel: a white cuff, a red leg, the toe turned out
    for sx, toe in ((18, 2), (28, -2), (112, 2), (122, -2)):
        block(sx, -4, 4, 2, c["cuff"])
        block(sx, -2, 4, 6, c["red"])
        put(sx + toe, 2, c["red"])
    return im


def room(when, globes):
    """The table with globes standing on it, in front of a see-through wall: globes is [(left, picture)]. Returns the
    picture and its origin."""
    edge, front, shade = ROOMS[when][2:]
    x0 = min(left for left, _ in globes) - PITCH
    x1 = max(left for left, _ in globes) + W + PITCH
    y0, y1 = -LIFT - 2, H + 6
    im = Image.new("RGBA", (x1 - x0, y1 - y0))
    px = im.load()
    for y in range(H, y1):
        for x in range(x0, x1):
            px[x - x0, y - y0] = (*(edge if y == H else front), 255)
    for left, picture in globes:
        for x in range(left + 1, left + W - 1):
            px[x - x0, H - y0] = (*shade, 255)
        im.alpha_composite(on_table(picture), (left - x0, -y0))
    return im, x0, y0


def view(world, x0, y0, back, u, centre):
    """The display at zoom u (0 the globe fills it, 1 the table) centred on the world column `centre`: the room behind,
    the same wherever the table has slid, and the table with its globes in front."""
    grow = ZOOM**u
    w, h = W * grow, H * grow
    top = -LIFT * (grow - 1) / (ZOOM - 1)
    left = centre - w / 2
    box = (left - x0, top - y0, left - x0 + w, top - y0 + h)
    middle = W * ZOOM / 2  # the room's column at the middle of the view
    room_box = (middle - w / 2 - BACK_X0, top - y0, middle + w / 2 - BACK_X0, top - y0 + h)
    shown = back.resize((W, H), Image.BOX, box=room_box).convert("RGBA")
    shown.alpha_composite(world.resize((W, H), Image.BOX, box=box).convert("RGBA"))
    return shown


def move(when, pictures, i, step):
    """From scene i to scene i + step (1 or -1): zoom out, slide, zoom in. pictures[k] = (at rest, arriving)."""
    n = len(pictures)
    b = (i + step) % n
    globes = [(0, pictures[i][0]), (step * PITCH, pictures[b][1]), (-step * PITCH, pictures[(i - step) % n][0]), (2 * step * PITCH, pictures[(b + step) % n][0])]
    world, x0, y0 = room(when, globes)
    backs = [hearth(when, phase) for phase in range(3)]  # the fire flickers: three pictures, one after another
    at = lambda f: backs[(f // 3) % 3]
    start, end = W / 2, step * PITCH + W / 2
    frames = [pictures[i][0]]
    frames += [view(world, x0, y0, at(f), ease(f / (MOVE_OUT - 1)), start) for f in range(1, MOVE_OUT)]
    frames += [view(world, x0, y0, at(MOVE_OUT + f), 1.0, start + (end - start) * ease(f / MOVE_SLIDE)) for f in range(1, MOVE_SLIDE + 1)]
    frames += [view(world, x0, y0, at(MOVE_OUT + MOVE_SLIDE + f), 1 - ease(f / MOVE_IN), end) for f in range(1, MOVE_IN)]
    frames.append(pictures[b][1])
    return [im.convert("RGB").convert("RGBA") for im in frames]


def move_files(convert, scenes):
    """move_night and move_day: scenes is [(rest, arrive, night sky, day sky)] in the wheel's order."""
    total = 0
    files = {}
    for when in ("night", "day"):
        pictures = [(Image.alpha_composite(sky[when], rest), Image.alpha_composite(sky[when], arrive)) for rest, arrive, sky in scenes]
        out = Sections()
        for i in range(len(scenes)):
            out.add(f"n{i}", move(when, pictures, i, 1))
            out.add(f"p{i}", move(when, pictures, i, -1))
        total += save_anim(convert, f"move_{when}", out.frames, out.sections, opaque=True)
        files[when] = out
    return total, files


def drift_file(scene, painter, rnd):
    out = Sections()
    for k in range(DRIFTS):
        flakes = drift_flakes(scene, rnd)
        length = max(fl.tl + 6 for fl in flakes)
        out.add(f"d{k}", overlay_frames(flakes, length, painter.blocking))
    return out


def main():
    args = sys.argv[1:]
    sheets = Path(args[args.index("--sheets") + 1]) if "--sheets" in args else None
    only = args[args.index("--only") + 1] if "--only" in args else None
    convert = encoder()
    total = 0
    table = []
    stills = []
    for make in SCENES:
        scene = make()
        if only and scene.id != only:
            continue
        print(f"{scene.name}: {len(scene.cover())} cover pixels")
        painter = Painter(scene, clear_sky=True)
        seed = sum(map(ord, scene.id)) * 1000
        own = scene_file(scene, painter, seed)
        total += save_anim(convert, scene.id, own.frames, own.sections)
        sky = sky_file(painter)
        total += save_anim(convert, f"{scene.id}_sky", sky.frames, sky.sections, opaque=True)
        rnd = random.Random(seed + 7)
        drifts = drift_file(scene, painter, rnd)
        total += save_anim(convert, f"{scene.id}_drift", drifts.frames, drifts.sections)
        fall = overlay_frames(fall_flakes(scene, rnd, FALL_LOOP, FALL_FLAKES), FALL_LOOP, painter.blocking, loop=FALL_LOOP)
        total += save_anim(convert, f"{scene.id}_fall", fall)
        table.append((scene, own.lengths(), list(drifts.lengths().values())))
        spans = {name: a for name, a, _ in own.sections}
        skies = {name: sky.frames[a] for name, a, _ in sky.sections}
        stills.append((own.frames[spans["idle0"]], own.frames[spans["arrive"]], {"night": skies["night"], "day": skies["day"]}))
        if sheets:
            write_sheets(sheets, scene, own, sky)
    if not only:
        size, moves = move_files(convert, stills)
        total += size
        if sheets:
            write_move_sheets(sheets, moves)
    print(f"all animations: {total / 1024:.0f} KiB")
    check_written()
    if not only:
        write_table(table)


def write_sheets(folder, scene, own, sky):
    """Pictures to look at without a BUSY Bar: the scene at rest by night and by day and moments of a wild shake; a
    GIF of a gentle one."""
    folder.mkdir(parents=True, exist_ok=True)
    spans = {name: (a, b) for name, a, b in own.sections}
    skies = {name: sky.frames[a] for name, a, b in sky.sections}
    under = lambda im, when: Image.alpha_composite(skies[when], im)
    a, b = spans["s3a"]
    wild = own.frames[a : b + 1]
    rest = [own.frames[spans[f"idle{k}"][0]] for k in range(PATTERNS)]
    moments = [under(im, "night") for im in rest] + [under(rest[0], "day")] + [under(wild[i], "day") for i in (2, 10, 30, 70, 130, 200, 290) if i < len(wild)]
    sheet(moments, folder / f"{scene.id}.png")
    a, b = spans["s1a0"]
    gif = [on_black(under(im, "night"), 6) for im in own.frames[a : b + 1 : 2]]
    gif[0].save(folder / f"{scene.id}_shake.gif", save_all=True, append_images=gif[1:], duration=80, loop=0)


def write_move_sheets(folder, moves):
    """A GIF of each move from the first scene, and a strip of moments, to look at without a BUSY Bar."""
    for when, out in moves.items():
        a, b = {name: (s, e) for name, s, e in out.sections}["n0"]
        frames = out.frames[a : b + 1]
        gif = [on_black(im, 6) for im in frames]
        gif[0].save(folder / f"move_{when}.gif", save_all=True, append_images=gif[1:], duration=40, loop=0)
        sheet([frames[k] for k in (0, 6, 12, 17, 24, 30, 36, 41, 48, 54, 61)], folder / f"move_{when}.png")


def write_table(table):
    lines = [
        "// Written by tools/make_art.py: do not edit. The scenes, and the sections of each scene's file.",
        "",
        "/** The snow at rest: 0 even, 1 drifted left, 2 drifted right, 3 heaped in the middle, 4 banked against the walls.\n * Each has its rest loop, idle0..idle4. */",
        f"export const PATTERNS = {PATTERNS};",
        "/** Frames of each rest loop. */",
        f"export const IDLE_FRAMES = {LIFE};",
        "",
        "export type SectionKind = \"arrive\" | \"shake\" | \"boost\";",
        "",
        "/** Frames of dusk and of dawn in each scene's sky file. */",
        f"export const SKY_FADE_FRAMES = {FADE};",
        "/** Frames of each move between scenes (sections n<i> and p<i> of move_night and move_day). */",
        f"export const MOVE_FRAMES = {MOVE_FRAMES};",
        "",
        "/** A section played once: what it is, the pattern it starts from (-1: any) and the one it settles into. Its\n * length is in the scene's frames. */",
        "export interface SectionArt {",
        "  readonly name: string;",
        "  readonly kind: SectionKind;",
        "  readonly strength: number;",
        "  readonly from: number;",
        "  readonly to: number;",
        "}",
        "",
        "export const SECTIONS: readonly SectionArt[] = [",
    ]
    for name, kind, strength, start, end in SECTIONS:
        lines.append(f"  {{ name: {json.dumps(name)}, kind: {json.dumps(kind)}, strength: {strength}, from: {start}, to: {end} }},")
    lines += [
        "];",
        "",
        "export interface SceneArt {",
        "  readonly id: string;",
        "  readonly name: string;",
        "  /** Frames of each section of SECTIONS, by name (the same in every scene). */",
        "  readonly frames: Readonly<Record<string, number>>;",
        "  /** Frames of each section (d0, d1, ...) of the scene's drift file. */",
        "  readonly drifts: readonly number[];",
        "}",
        "",
        "export const SCENES: readonly SceneArt[] = [",
    ]
    for scene, frames, drifts in table:
        fr = ", ".join(f"{k}: {v}" for k, v in frames.items() if not k.startswith("idle"))
        lines.append(f"  {{ id: {json.dumps(scene.id)}, name: {json.dumps(scene.name)}, frames: {{ {fr} }}, drifts: [{', '.join(map(str, drifts))}] }},")
    lines += ["];", ""]
    TABLE.write_text("\n".join(lines))
    print(f"  {TABLE.relative_to(APP)}")


if __name__ == "__main__":
    main()
