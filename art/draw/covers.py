"""What a status effect's look covers a body in (RLM-754): Petrified's stone.

A body's skin is laid out on 64 x 64 pixels, a face of the head 8 x 8 of them, so the stone is drawn at that scale: rough
grain in clear steps of grey, and cracks close enough together that every side of a body shows one.

    uv run rf art draw covers
"""

import dwp
import numpy as np

from realmforge_tools.art.draw import ramp

SIZE = 64


def stone():
    """Rough light grey stone, crossed by cracks a pixel wide, each with a lit lower edge."""
    grain = dwp.noise(SIZE, SIZE, size=2, seed=3)
    patches = dwp.noise(SIZE, SIZE, size=7, seed=8, octaves=2)
    plates = dwp.cells(SIZE, SIZE, size=8, seed=5, jitter=0.9)
    tones = 0.68 + 0.3 * (patches - 0.5) + 0.5 * (grain - 0.5)
    # A crack runs where two plates meet, on one side of the seam alone, and closes where the patches are bright.
    seam = (plates.index != np.roll(plates.index, 1, 0)) | (plates.index != np.roll(plates.index, 1, 1))
    crack = seam & (patches < 0.56)
    lit = np.roll(crack, 1, 0) & ~crack
    tones = np.where(crack, 0.14, np.where(lit, tones + 0.16, tones))
    return dwp.colorize(tones.clip(0.02, 0.98), ramp("stone")[1:])


def draw():
    return {"cover/stone": stone()}
