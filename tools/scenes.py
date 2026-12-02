"""
Flurry's scenes: the glass and its wooden base, and the six scenes standing in the snow, drawn pixel by pixel.

A scene is a sky (stars, a moon) and solid pixels written as small pictures of letters. Each solid pixel says
whether it blocks falling snow and whether snow settles on it; the "cover", the snow lying on the scene at rest, is
then found from the picture itself (Scene.cover). Used by make_art.py; nothing here writes files.
"""

import math
import random

W, H = 72, 16
GROUND = 12  # the first row of the ground's snow; things stand on row 11
FLOOR = 13  # the last row inside the glass
LIFE = 50  # frames of the idle loop: every twinkle and flicker repeats in this many frames

# ---------------------------------------------------------------- colours

BLACK = (0, 0, 0)
COVER = (222, 230, 246)  # fresh snow lying on something
SNOW_BODY = (138, 152, 186)  # the ground's snow under the loose top layer
SNOW_DEEP = (110, 124, 160)
FLAKE = (240, 244, 255)
FAR_FLAKE = (118, 130, 166)
RIM = (46, 60, 86)
GLINT = (200, 220, 255)
WOOD = (92, 56, 30)
WOOD_DARK = (60, 36, 19)
BRASS = (160, 126, 60)
BRASS_DARK = (112, 86, 40)


def sky_colour(y):
    """Night inside the glass: darkest at the top."""
    f = y / FLOOR
    return (round(6 + 10 * f), round(9 + 14 * f), round(24 + 26 * f))


# ---------------------------------------------------------------- the glass and the base


def inside(x, y):
    """Whether a pixel is inside the glass (rows 0..13, between the rim, under the rounded top corners)."""
    if y < 0 or y > FLOOR or x < 1 or x > W - 2:
        return False
    if y == 0 and (x < 3 or x > W - 4):
        return False
    if y == 1 and (x < 2 or x > W - 3):
        return False
    return True


def frame_pixels():
    """The glass's rim, its glints and the wooden base: (x, y) to (colour, alpha), the same on every frame."""
    out = {}
    for y in range(0, FLOOR + 1):
        for x in range(W):
            if inside(x, y):
                continue
            rim = (y == 0 and x in (2, W - 3)) or (y == 1 and x in (1, W - 2)) or (y >= 2 and x in (0, W - 1))
            out[(x, y)] = (RIM if rim else BLACK, 255)
    for x, y, a in ((3, 1, 70), (2, 2, 80), (2, 3, 60), (2, 4, 30), (W - 4, 2, 40), (W - 3, 3, 30)):
        out[(x, y)] = (GLINT, a)
    for x in range(W):
        plate = 31 <= x <= 40
        out[(x, 14)] = (BRASS if plate else WOOD, 255)
        out[(x, 15)] = (BRASS_DARK if plate else WOOD_DARK, 255)
    for x in (0, W - 1):
        out[(x, 15)] = (BLACK, 255)
    return out


FRAME = frame_pixels()

# ---------------------------------------------------------------- scenes


class Scene:
    """A scene: sky, things standing in the snow (solid pixels), the cover of snow on them, and what moves at rest."""

    def __init__(self, sid, name, seed):
        self.id = sid
        self.name = name
        self.rnd = random.Random(seed)
        # (x, y) -> [colour, blocks falling snow, takes snow, letter]
        self.solid = {}
        self.stars = []  # (x, y, brightness 0..1, twinkles)
        self.moon = None
        self.glow = []  # (x, y, colour, alpha): soft light that does not move
        self.lights = []  # (x, y, colour, phase): lights that twinkle slowly
        self.flicker = []  # (x, y, colour): a warm window that flickers a little
        self.smoke = None  # (x, y) of a chimney's top
        self.flutter = None  # (frames, [(x, y, colour)] at each of two moments)
        self.shimmer = []  # (x, y): the moon's light on ice
        self.switch = []  # (x, y, lit colour, dark colour, off from, off to): a window switched off for part of the loop

    def put(self, x, y, colour, blocks=True, snow=True, letter="?"):
        if inside(x, y):
            self.solid[(x, y)] = [colour, blocks, snow, letter]

    def art(self, rows, x, bottom, pal):
        """Paints a picture written as rows of letters, its lowest row at `bottom`. '.' leaves what is there.
        pal: letter -> (colour, blocks, takes snow)."""
        top = bottom - len(rows) + 1
        for j, row in enumerate(rows):
            for i, letter in enumerate(row):
                if letter == ".":
                    continue
                colour, blocks, snow = pal[letter]
                self.put(x + i, top + j, colour, blocks, snow, letter)

    def ground(self, mounds=()):
        for x in range(W):
            self.put(x, GROUND, SNOW_BODY, letter="S")
            self.put(x, FLOOR, SNOW_DEEP, snow=False, letter="s")
        for x0, x1 in mounds:
            for x in range(x0, x1 + 1):
                self.put(x, GROUND - 1, SNOW_BODY, letter="S")

    def pine(self, cx, hws, base=GROUND - 1, trunk=1, dark=(18, 62, 42), mid=(30, 92, 58)):
        top = base - trunk - len(hws) + 1
        for i, hw in enumerate(hws):
            for dx in range(-hw, hw + 1):
                edge = abs(dx) == hw
                self.put(cx + dx, top + i, dark if edge or dx > 0 else mid, letter="G")
        for t in range(trunk):
            self.put(cx, base - t, (62, 40, 24), snow=False, letter="T")

    def add_stars(self, count, rows=(0, 6)):
        tries = 0
        while len(self.stars) < count and tries < 500:
            tries += 1
            x, y = self.rnd.randint(4, W - 5), self.rnd.randint(*rows)
            if (x, y) in self.solid or not inside(x, y):
                continue
            if self.moon and abs(x - self.moon[0] - 1.5) < 4 and abs(y - self.moon[1] - 1.5) < 4:
                continue
            if any(abs(x - sx) + abs(y - sy) < 6 for sx, sy, _, _ in self.stars):
                continue
            self.stars.append((x, y, self.rnd.uniform(0.35, 0.8), self.rnd.random() < 0.6))

    # -- what the app needs: cover pixels and the surface flakes land on

    def cover(self):
        """The pixels that wear snow at rest: every pixel that takes snow with nothing blocking right above it."""
        if not hasattr(self, "_cover"):
            out = []
            for (x, y), (_, _, snow, _) in self.solid.items():
                if not snow:
                    continue
                above = self.solid.get((x, y - 1))
                if above is None or not above[1]:
                    out.append((x, y))
            self._cover = sorted(out)
        return self._cover

    def patterns(self):
        """The five ways the snow can lie at rest: even, drifted to the left, drifted to the right, heaped in the
        middle, and banked against the walls.

        A drift piles up to two pixels deep on the ground towards its side and leaves the far side scoured: half
        the snow gone from the roofs and branches there, and some from the ground. A heap lies thick in the middle
        (a second layer on the roofs and branches there, deep on the ground) and thin towards the glass. A bank
        piles against everything standing in the snow while the wind has swept the high roofs and branches half
        bare. Every shake ends on one of these, so the globe looks a little different after each. Sets of
        (x, y), the same every run."""
        if not hasattr(self, "_patterns"):
            even = set(self.cover())
            self._patterns = [
                even,
                self._drifted(even, left=True),
                self._drifted(even, left=False),
                self._heaped(even),
                self._banked(even),
            ]
        return self._patterns

    def _deposit(self, out, x, depth):
        """Piles up to `depth` pixels of snow on the ground at column x, each on something, stopping under anything."""
        y = GROUND - 1
        while depth > 0 and y >= GROUND - 2:
            if (x, y) in self.solid or (x, y) in out:
                if (x, y) in self.solid:
                    return
                y -= 1
                continue
            if not inside(x, y) or not ((x, y + 1) in out or (x, y + 1) in self.solid):
                return
            out.add((x, y))
            depth -= 1
            y -= 1

    def _heaped(self, even):
        rnd = random.Random(f"{self.id}-heap")
        out = set(even)
        mid = (W - 1) / 2
        for x in range(1, W - 1):
            d = abs(x - mid)
            depth = 2 if d < 9 + rnd.randint(-2, 2) else 1 if d < 21 + rnd.randint(-3, 3) else 0
            if d > 28 and (x, GROUND) in out and rnd.random() < 0.35:
                out.discard((x, GROUND))
            self._deposit(out, x, depth)
        for x, y in sorted(even):
            d = abs(x - mid)
            if y >= GROUND - 1:
                continue
            if d > 26 and rnd.random() < 0.5:
                out.discard((x, y))
            elif d < 14 and inside(x, y - 1) and (x, y - 1) not in self.solid and rnd.random() < 0.8:
                out.add((x, y - 1))  # a cap of snow on the roof or branch
        return out

    def _banked(self, even):
        rnd = random.Random(f"{self.id}-bank")
        out = set(even)
        # Columns where something other than snow stands on the ground: walls, trunks, legs, posts.
        walls = [x for x in range(W) if any((x, y) in self.solid and self.solid[(x, y)][3] not in "Ss" for y in (GROUND - 1, GROUND - 2))]
        for x in range(1, W - 1):
            if x in walls:
                continue
            gap = min((abs(x - w) for w in walls), default=99)
            depth = 2 if gap <= 2 else 1 if gap <= 4 + rnd.randint(0, 1) else 0
            if gap > 9 and (x, GROUND) in out and rnd.random() < 0.3:
                out.discard((x, GROUND))
            self._deposit(out, x, depth)
        for x, y in sorted(even):
            if y < GROUND - 3 and rnd.random() < 0.4:
                out.discard((x, y))  # blown off the high roofs and branches, down onto the banks
        return out

    def _drifted(self, even, left):
        rnd = random.Random(f"{self.id}-{'left' if left else 'right'}")
        out = set(even)
        for x in range(1, W - 1):
            # Distance from the side the snow drifts to, 0 at the glass.
            d = (x - 1) if left else (W - 2 - x)
            depth = 2 if d < 6 else 1 if d < 20 + rnd.randint(-3, 3) else 0
            far = d > 44
            if far:
                if (x, GROUND) in out and rnd.random() < 0.35:
                    out.discard((x, GROUND))
                continue
            y = GROUND - 1
            while depth > 0 and y >= GROUND - 2:
                below_ok = (x, y + 1) in out or (x, y + 1) in self.solid
                if (x, y) in self.solid:
                    y -= 1
                    continue
                if not inside(x, y) or not below_ok:
                    break
                out.add((x, y))
                depth -= 1
                y -= 1
        for x, y in list(out):
            d = (x - 1) if left else (W - 2 - x)
            if d > 44 and y < GROUND - 1 and (x, y) in even and rnd.random() < 0.5:
                out.discard((x, y))
        return out

    def surface(self, x):
        """The row a flake falling down column x comes to rest on: the top blocking pixel, or the ground."""
        for y in range(0, FLOOR + 1):
            s = self.solid.get((x, y))
            if s is not None and s[1]:
                return y
        return GROUND


def scene_cabin():
    s = Scene("cabin", "Pine Cabin", 11)
    s.ground(mounds=[(3, 6), (44, 46), (66, 69)])
    s.moon = (56, 1)
    roof = (96, 46, 38)
    pal = {
        "R": (roof, True, True),
        "C": ((88, 82, 86), True, True),
        "B": ((112, 66, 36), True, False),
        "b": ((82, 46, 24), True, False),
        "W": ((255, 186, 88), True, False),
        "D": ((58, 34, 20), True, False),
    }
    cabin = [
        "...........C.....",
        "........R..C.....",
        "......RRRRRC.....",
        "....RRRRRRRRR....",
        "..RRRRRRRRRRRRR..",
        "RRRRRRRRRRRRRRRRR",
        ".BBBBBBBBBBBBBBB.",
        ".BWWBBBBDDBBBWWB.",
        ".BWWBBBBDDBBBWWB.",
        ".bbbbbbbDDbbbbbb.",
    ]
    s.art(cabin, 25, GROUND - 1, pal)
    s.flicker = [(25 + x, GROUND - 1 - 9 + y, (255, 186, 88)) for y, row in enumerate(cabin) for x, c in enumerate(row) if c == "W"]
    s.smoke = (25 + 11, GROUND - 1 - 9 - 1)
    s.pine(9, [0, 1, 1, 2, 1, 2, 3, 2, 3, 4], trunk=1)
    s.pine(18, [0, 1, 1, 2, 1, 2, 3], trunk=1)
    s.pine(50, [0, 1, 1, 2, 1, 2, 3, 2, 3], trunk=1)
    s.pine(63, [0, 1, 1, 2, 1, 2, 3, 2, 3, 4], trunk=1)
    s.add_stars(7)
    return s


def scene_snowman():
    s = Scene("snowman", "Snowman", 22)
    s.ground(mounds=[(24, 27), (40, 41)])
    pal = {
        "K": ((36, 36, 46), True, True),
        "W": ((214, 222, 238), True, False),
        "k": ((30, 30, 36), True, False),
        "N": ((236, 124, 40), True, False),
        "r": ((170, 44, 50), True, False),
    }
    snowman = [
        "...KKK...",
        "...KKK...",
        "..KKKKK..",
        "...WWW...",
        "..WkWkW..",
        "..WWWNN..",
        "..rrrrr..",
        "..WWWWW..",
        ".WWWkWWW.",
        ".WWWWWWW.",
        "..WWWWW..",
    ]
    s.art(snowman, 29, GROUND - 1, pal)
    # The scarf's end lifts a little now and then.
    s.flutter = (LIFE, [[(36, GROUND - 1 - 3, (170, 44, 50)), (36, GROUND - 1 - 2, (150, 38, 44))],
                        [(37, GROUND - 1 - 4, (170, 44, 50)), (36, GROUND - 1 - 3, (150, 38, 44))]])
    lamp = [
        ".PPP.",
        "PLLLP",
        ".LLL.",
        "..P..",
        "..P..",
        "..P..",
        "..P..",
        "..P..",
        "..P..",
        ".PPP.",
    ]
    post = (56, 60, 72)
    s.art(lamp, 46, GROUND - 1, {"P": (post, True, True), "L": ((255, 214, 130), True, False)})
    for dx in range(-3, 4):
        for dy in range(-2, 4):
            x, y = 48 + dx, GROUND - 1 - 8 + dy
            d = math.hypot(dx, dy * 1.2)
            if (x, y) not in s.solid and 1.2 < d < 3.6:
                s.glow.append((x, y, (255, 200, 110), round(48 * (1 - d / 3.6) + 6)))
    bench = [
        "BBBBBBBBB",
        ".b.....b.",
        "BBBBBBBBB",
        ".b.....b.",
    ]
    s.art(bench, 56, GROUND - 1, {"B": ((104, 72, 46), True, True), "b": ((70, 48, 30), True, False)})
    s.pine(8, [0, 1, 1, 2, 1, 2, 3, 2, 3], trunk=1)
    s.pine(16, [0, 1, 1, 2, 2], trunk=1)
    s.pine(68, [0, 1, 1, 2], trunk=1)
    s.add_stars(9)
    return s


def scene_pond():
    s = Scene("pond", "Frozen Pond", 33)
    s.moon = (38, 1)
    bank = (96, 108, 138)
    fir = (22, 48, 52)
    for x in range(W):
        s.put(x, 8, bank, letter="f")
    x = 2
    rnd = random.Random(5)
    while x < W - 2:
        h = rnd.choice((3, 4, 4, 5, 5, 6))
        for i in range(h):
            hw = (i + 1) // 2
            for dx in range(-hw, hw + 1):
                s.put(x + dx, 8 - h + i, fir if dx <= 0 else (16, 38, 42), letter="F")
        x += rnd.randint(4, 7)
    ice = (64, 94, 124)
    ice_light = (92, 126, 158)
    for y in (9, 10, 11):
        for x in range(W):
            light = (x * 7 + y * 13) % 23 in (0, 1, 2) and y != 9
            s.put(x, y, ice_light if light else ice, blocks=False, snow=False, letter="I")
    s.ground(mounds=[(2, 9), (60, 69)])
    for x in range(1, W - 1):
        if x < 3 or x > 68:
            s.put(x, 11, SNOW_BODY, letter="S")
    reeds = [(5, 5), (7, 4), (8, 6), (64, 4), (66, 5), (67, 3)]
    for x, h in reeds:
        for i in range(h):
            y = GROUND - 2 - i
            top = i >= h - 2
            s.put(x, y, (84, 54, 34) if top else (122, 108, 62), snow=top and i == h - 1, letter="e")
    jetty = ["JJJJJJJJJJJJ", ".j....j....j"]
    s.art(jetty, 46, 11, {"J": ((104, 72, 46), True, True), "j": ((70, 48, 30), True, False)})
    s.shimmer = [(x, y) for y in (9, 10, 11) for x in (38, 39, 40, 41) if (x, y) not in s.solid or s.solid[(x, y)][3] == "I"]
    s.add_stars(9, rows=(0, 4))
    return s


def scene_tree():
    s = Scene("tree", "Lantern Tree", 44)
    s.ground(mounds=[(6, 10), (58, 62)])
    s.moon = (8, 1)
    pal = {
        "b": ((84, 62, 50), True, True),
        "T": ((76, 54, 42), True, True),
        "o": ((84, 62, 50), True, True),
    }
    tree = [
        "...b.......b........b......",
        "....b..o...b...b...b....o..",
        "..o..b.....b..b...b...bb...",
        "......bb...bo.b..bbb.b.....",
        "...o....bb.bbbb.b...bbbo...",
        "..........bbbTbb..bbb......",
        "........obbb.TTbbb...o.....",
        ".............TT............",
        ".............TT............",
        ".............TTT...........",
        "............TTTTT..........",
    ]
    x0 = 23
    s.art(tree, x0, GROUND - 1, pal)
    top = GROUND - 1 - len(tree) + 1
    warm = [(255, 196, 110), (255, 170, 90), (255, 214, 150), (240, 150, 120)]
    k = 0
    for j, row in enumerate(tree):
        for i, c in enumerate(row):
            if c == "o":
                s.lights.append((x0 + i, top + j, warm[k % len(warm)], (k * 0.37) % 1.0))
                k += 1
    # A swing on the right-hand bough.
    for y in range(GROUND - 1 - 6, GROUND - 1 - 1):
        s.put(41, y, (150, 140, 118), blocks=False, snow=False, letter="y")
        s.put(44, y, (150, 140, 118), blocks=False, snow=False, letter="y")
    for x in range(40, 46):
        s.put(x, GROUND - 1 - 1, (110, 76, 46), letter="J")
    s.pine(64, [0, 1, 1, 2, 1, 2], trunk=1)
    s.pine(15, [0, 1, 1, 2], trunk=1)
    s.add_stars(6, rows=(0, 3))
    return s


def scene_ginger():
    s = Scene("ginger", "Gingerbread House", 55)
    s.ground(mounds=[(20, 23), (48, 50)])
    s.moon = (62, 1)
    pal = {
        "R": ((86, 48, 32), True, True),
        "c": ((206, 108, 146), True, False),
        "m": ((108, 186, 158), True, False),
        "I": ((232, 226, 214), True, False),
        "B": ((156, 94, 46), True, False),
        "W": ((255, 190, 96), True, False),
        "D": ((108, 60, 30), True, False),
        "i": ((232, 226, 214), True, False),
    }
    house = [
        ".........R.........",
        ".......RRcRR.......",
        ".....RRRRRRmRR.....",
        "...RRcRRRRRRRRcRR..",
        ".RRRRRRRRmRRRRRRRR.",
        "IiIiIiIiIiIiIiIiIiI",
        ".BBBBBBBBBBBBBBBBB.",
        ".BWWWBBBBDDBBBWWWB.",
        ".BWWWBBBiDDiBBWWWB.",
        ".BBBBBBBBDDBBBBBBB.",
    ]
    hx = 26
    s.art(house, hx, GROUND - 1, pal)
    top = GROUND - 1 - len(house) + 1
    s.flicker = [(hx + x, top + y, (255, 190, 96)) for y, row in enumerate(house) for x, c in enumerate(row) if c == "W"]
    cane = [".rw.", "w..r", "r...", "w...", "r..."]
    cane_pal = {"r": ((196, 52, 62), True, True), "w": ((226, 226, 230), True, True)}
    for cx in (6, 12, 52, 58):
        s.art(cane, cx, GROUND - 1, cane_pal)
    for gx, colour in ((17, (70, 150, 90)), (47, (196, 100, 130)), (64, (110, 160, 200))):
        s.art([".g.", "ggg"], gx, GROUND - 1, {"g": (colour, True, True)})
    s.add_stars(8, rows=(0, 4))
    return s


def scene_city():
    s = Scene("city", "City Skyline", 66)
    s.ground(mounds=[(1, 3), (68, 70)])
    s.moon = (63, 1)
    rnd = random.Random(66)
    warm = [(255, 200, 110), (255, 184, 92), (250, 214, 150)]
    cool = (176, 200, 236)
    windows = []

    def building(left, width, height, wall, depth, windows_kind, top="flat"):
        """A building standing on the street: its wall, its top (flat, a setback tower or a spire) and its windows,
        lit dimmer the further away it stands (depth 1 near, smaller further back)."""
        base = GROUND - height
        for y in range(base, GROUND):
            for x in range(left, left + width):
                s.put(x, y, wall, letter="H")
        edge = tuple(round(v * 0.72) for v in wall)  # the shaded right edge gives each block its own outline
        for y in range(base, GROUND):
            s.put(left + width - 1, y, edge, letter="H")
        if top == "setback":
            for y in range(base - 3, base):
                for x in range(left + 2, left + width - 2):
                    s.put(x, y, wall if x < left + width - 3 else edge, letter="H")
        elif top == "spire":
            mid = left + width // 2
            for i, half in enumerate((0, 0, 1, 1)):
                for dx in range(-half, half + 1):
                    s.put(mid + dx, base - 4 + i, edge if dx > 0 else wall, letter="H")
        for y in range(base + 1, GROUND - 1):
            for x in range(left + 1, left + width - 2):
                dx, dy = x - left - 1, y - base - 1
                if windows_kind == "grid":
                    on = dx % 2 == 0 and dy % 2 == 0
                elif windows_kind == "bands":  # long rows of windows, every third row
                    on = dy % 3 == 0
                elif windows_kind == "strips":  # tall strips of glass, every third column
                    on = dx % 3 == 0 and dy % 4 != 3
                else:  # sparse: a lit room here and there
                    on = dx % 2 == 0 and dy % 2 == 0 and rnd.random() < 0.45
                if not on or rnd.random() < 0.12:
                    continue
                lit = rnd.choice(warm) if rnd.random() < 0.8 else cool
                lit = tuple(round(v * depth) for v in lit)
                s.put(x, y, lit, snow=False, letter="w")
                windows.append((x, y, lit, tuple(round(v * 0.6) for v in wall)))

    # Far: tall dark towers, dim windows. Middle: a lower row. Near: bright, each its own colour and windows.
    for left, width, height, top in ((4, 8, 11, "flat"), (17, 6, 9, "spire"), (27, 9, 10, "flat"), (41, 7, 11, "setback"), (52, 7, 8, "flat")):
        building(left, width, height, (24, 28, 44), 0.4, "sparse", top)
    for left, width, height in ((10, 7, 8), (30, 8, 7), (46, 9, 6)):
        building(left, width, height, (38, 42, 62), 0.65, "grid")
    near = [
        (1, 7, 5, (82, 50, 44), "grid", "flat"),  # brick
        (8, 6, 7, (60, 66, 88), "strips", "flat"),  # blue glass
        (15, 7, 4, (92, 82, 66), "bands", "flat"),  # sandstone
        (23, 8, 6, (48, 60, 62), "grid", "flat"),  # slate green
        (33, 6, 9, (66, 64, 80), "strips", "flat"),  # the tall one, with the antenna
        (40, 7, 5, (86, 54, 46), "bands", "flat"),  # brick
        (48, 6, 7, (58, 62, 82), "grid", "flat"),
        (55, 6, 4, (92, 82, 66), "sparse", "flat"),
        (62, 7, 6, (74, 70, 86), "bands", "flat"),
    ]
    for left, width, height, wall, kind, top in near:
        building(left, width, height, wall, 1.0, kind, top)
    # An antenna with a red light on the tall one, and a water tank on a low roof.
    for y in range(GROUND - 9 - 3, GROUND - 9):
        s.put(35, y, (90, 90, 104), snow=False, letter="A")
    s.lights.append((35, GROUND - 12, (255, 70, 60), 0.0))
    s.art(["TTT", "TTT", "t.t"], 17, GROUND - 5, {"T": ((96, 70, 50), True, True), "t": ((70, 52, 38), True, False)})
    # Some windows go dark for a while and light again; others glow, a few with a slight flicker.
    rnd.shuffle(windows)
    for k, (x, y, lit, dark) in enumerate(windows):
        if k % 4 == 0:
            start = rnd.randrange(0, LIFE)
            s.switch.append((x, y, lit, dark, start, start + rnd.randint(12, 26)))
        elif k % 4 == 1:
            s.flicker.append((x, y, lit))
    s.add_stars(7, rows=(0, 1))
    return s


SCENES = [scene_cabin, scene_snowman, scene_pond, scene_tree, scene_ginger, scene_city]
