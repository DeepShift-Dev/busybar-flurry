#!/usr/bin/env python3
"""
Draws Flurry's two app icons into src/appmeta: a snow globe on its wooden base, a pine in the snow inside.

    python3 tools/make_icon.py [--preview <file.png>]

BUSY's rules for the menu icons:
- front, 8x8: the object itself on a transparent background, every pixel fully opaque or fully clear; a filled
  silhouette with no outline; real material colours (glass, snow, pine, wood), each in three strongly contrasting
  tones lit from the top right; the glass and the base symmetric.
- back, 11x11: the same object with fewer details, in one colour, #888888, no shading, using the full 11x11; the
  globe and the base apart by a row, the pine cut out of the glass.

Written here rather than by `busy-emulator icon`, which saves the back icon white. --preview writes the icons
enlarged eight times, the earlier ones beside them when they are in the folder, on black. Needs Pillow.
"""

import sys
from pathlib import Path

from PIL import Image

APP = Path(__file__).resolve().parent.parent
APPMETA = APP / "src/appmeta"

CLEAR = (0, 0, 0, 0)
GREY = 0x88

# Each material in three tones: highlight, base, shadow. Light comes from the top right.
TONES = {
    "L": (176, 214, 252),  # glass
    "M": (92, 142, 214),
    "D": (42, 74, 148),
    "W": (255, 255, 255),  # snow
    "w": (204, 214, 236),
    "s": (132, 148, 188),
    "G": (124, 212, 112),  # the pine
    "g": (50, 150, 72),
    "d": (22, 86, 42),
    "l": (206, 136, 74),  # wood: the base and the pine's trunk
    "B": (150, 90, 44),
    "b": (88, 50, 24),
}

FRONT = (
    "..MMLL..",
    ".MMgGML.",
    ".MdggGL.",
    ".DMbBMM.",
    ".swwwWW.",
    "..swWW..",
    ".bBBBBl.",
    "bbBBBBll",
)

BACK = (
    "...#####...",
    "..###.###..",
    ".###...###.",
    ".##.....##.",
    ".####.####.",
    "..#######..",
    "...#####...",
    "...........",
    "..#######..",
    ".#########.",
    "###########",
)


def front():
    im = Image.new("RGBA", (8, 8), CLEAR)
    for y, row in enumerate(FRONT):
        for x, mark in enumerate(row):
            if mark != ".":
                im.putpixel((x, y), (*TONES[mark], 255))
    return im


def back():
    im = Image.new("LA", (11, 11), (0, 0))
    for y, row in enumerate(BACK):
        for x, mark in enumerate(row):
            if mark == "#":
                im.putpixel((x, y), (GREY, 255))
    return im


def check(f, b):
    """The rules a picture can be checked against: sizes, no half-clear pixel, symmetric silhouettes."""
    assert f.size == (8, 8) and b.size == (11, 11)
    assert all(a in (0, 255) for a in f.getchannel("A").tobytes()), "front: a half-clear pixel"
    assert all(a in (0, 255) for a in b.getchannel("A").tobytes()), "back: a half-clear pixel"
    assert all(row == row[::-1] for row in BACK), "back: not symmetric"
    shape = ["".join("." if c == "." else "#" for c in row) for row in FRONT]
    assert all(row == row[::-1] for row in shape), "front: silhouette not symmetric"


def preview(path, old_front, old_back, new_front, new_back, scale=8):
    """Old (top row) and new (bottom row), front and back, enlarged on black."""
    pad = 2 * scale
    cell = 11 * scale
    out = Image.new("RGBA", (pad + 2 * (cell + pad), pad + 2 * (cell + pad)), (0, 0, 0, 255))
    for r, (fr, bk) in enumerate(((old_front, old_back), (new_front, new_back))):
        for c, im in enumerate((fr, bk)):
            if im is None:
                continue
            big = im.convert("RGBA").resize((im.width * scale, im.height * scale), Image.NEAREST)
            out.alpha_composite(big, (pad + c * (cell + pad), pad + r * (cell + pad)))
    out.save(path)


def main():
    args = sys.argv[1:]
    target = Path(args[args.index("--preview") + 1]) if "--preview" in args else None
    f, b = front(), back()
    check(f, b)
    old = [APPMETA / "icon_front_8x8.png", APPMETA / "icon_back_11x11.png"]
    old_images = [Image.open(p).copy() if p.exists() else None for p in old]
    APPMETA.mkdir(parents=True, exist_ok=True)
    f.save(old[0])
    b.save(old[1])
    print("  src/appmeta/icon_front_8x8.png, src/appmeta/icon_back_11x11.png")
    if target is not None:
        preview(target, *old_images, f, b)
        print(f"  {target}")


if __name__ == "__main__":
    main()
