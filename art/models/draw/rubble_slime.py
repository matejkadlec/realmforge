"""The Rubble Slime's model and texture (RLM-350): a slime's cube made of Undervault's stone, not a slime painted grey.

Twelve broken pieces of Vaultstone, each turned a little, lie round a dark core and make up the cube; moss grows over
the upper ones, and two small eyes look out of the widest. Every piece is a bone of its own, so the pieces part while
it jumps and clap together as it lands (the animations: ``tools/realmforge_tools/generate/mobs.py``).

    uv run python art/models/draw/rubble_slime.py [PICTURE]    # writes art/models/entity/rubble_slime.*

The model is the slime of size 2, a block across; the game draws the other sizes larger and smaller. With ``PICTURE``
it also saves the library's review sheet there.
"""

import sys
from pathlib import Path

import dwp
import numpy as np
from dwp.minecraft import mobs, skins

from realmforge_tools.art.draw import ramp

ENTITY = Path(__file__).parents[1] / "entity"
STONE = ramp("vaultstone")
DEEP = ramp("coreslate")
# The Hewn's moss: duller than the library's.
MOSS = np.array([(38, 48, 26), (52, 66, 33), (67, 84, 41), (83, 101, 50), (101, 118, 62)], np.uint8)

# Each piece: its corner with the smallest numbers, its size, its turn in degrees, its tone and how mossy it is.
# x is the mob's left, y is up from the ground and -z is its front.
PIECES = {
    "face": ((-7, 6, -8), (14, 6, 5), (0, 0, -2), 0.62, 0),
    "chin_right": ((-8, 0, -7.6), (8, 6, 8), (0, 3, 0), 0.5, 0),
    "chin_left": ((0.6, 0, -8), (7, 5, 7), (0, -4, 0), 0.42, 0.06),
    "heel_right": ((-7.6, 0, 1), (7, 7, 7), (0, -5, 0), 0.44, 0.1),
    "heel_left": ((0.2, 0, 0), (8, 6, 8), (0, 3, 0), 0.54, 0),
    "side_right": ((-8.2, 6.2, -2.6), (5, 5, 7), (4, 0, 3), 0.52, 0.12),
    "side_left": ((3.4, 5.4, -2.4), (5, 6, 7), (-5, 0, -2), 0.46, 0.05),
    "back": ((-4.6, 6.4, 3.4), (10, 5, 5), (0, 0, 4), 0.5, 0.12),
    "crown_right": ((-7, 11.6, -7), (8, 4, 7), (0, 6, 2), 0.56, 0.3),
    "crown_left": ((1.6, 11.2, -6.6), (6, 4, 8), (3, -5, -4), 0.5, 0.1),
    "crown_back": ((-7.2, 11, 0.6), (9, 5, 7), (-3, 4, 0), 0.5, 0.42),
    "crest": ((2.2, 10.6, 2), (5, 5, 5), (0, 12, -6), 0.58, 0.2),
}
# Lighter than the tones above by this much, to stand beside Vaultstone, which the baked shade darkens it from.
LIGHT = 0.16
EYES = ["kkk....kkk", "kwk....kwk"]
CRACKS = {
    "face": ("front", [(7, 0), (6, 2), (7, 3), (6, 5)]),
    "chin_right": ("front", [(2, 0), (3, 2), (2, 4), (4, 5)]),
    "heel_left": ("left", [(2, 0), (4, 2), (3, 4)]),
    "crown_right": ("top", [(0, 2), (3, 3), (5, 5), (7, 5)]),
    "heel_right": ("back", [(5, 1), (3, 3), (4, 6)]),
}


def build():
    model = mobs.Model((128, 64), "geometry.realmforge.rubble_slime")
    body = model.bone("body", (0, 0, 0))
    body.box((-6.5, 1, -6.5), (13, 13, 13), paint=skins.rubble(DEEP, size=3, tone=0.2, contrast=0.3))
    for number, (name, (corner, size, turn, tone, moss)) in enumerate(PIECES.items()):
        middle = tuple(low + side / 2 for low, side in zip(corner, size, strict=True))
        paint = [skins.rubble(STONE, size=5, tone=tone + LIGHT, contrast=0.34, seed=number)]
        if name in CRACKS:
            side, points = CRACKS[name]
            paint.append(skins.crack(points, on=side))
        if moss:
            paint.append(skins.moss(moss, ramp=MOSS, hang=3, seed=number))
        if name == "face":
            paint.append(skins.pixels(EYES, {"k": "#232327", "w": "#e9e4d2"}, at=(2, 2), glow="w"))
        model.bone(name, middle, parent="body").box(corner, size, paint=paint, rotation=turn)
    return model


def main():
    model = build()
    texture = skins.paint(model)
    for problem in mobs.check(model, texture):
        print(problem)
    dwp.save(texture, ENTITY / "rubble_slime.png")
    model.save(ENTITY / "rubble_slime.geo.json")
    if len(sys.argv) > 1:
        mobs.sheet(model, texture, sys.argv[1])


if __name__ == "__main__":
    main()
