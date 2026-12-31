"""Undervault's four stones and the Bricks cut from Vaultstone, 16 x 16 tiles (RLM-901).

Matěj on the placeholders (2026-10-19): "it does not really look as a stone, more like colored sand", and Coreslate "a
lot darker, ... way closer to Deepslate". So every stone is a rock with a build of its own, not only a colour:

- Vaultstone, the realm's main stone: heavy lumps of mid grey, with short cracks where they meet;
- Mottlestone: brown, speckled dark and pale;
- Siltstone, below the floor: pale and fine, in thin beds with a seam under some of them;
- Coreslate, the ceiling's: flat dark grey chips, lying over each other;
- Vaultstone Bricks: two rows of blocks hewn from Vaultstone, in its colours.

A stone fills whole walls, so it is judged as a wall. The seeds were picked from thousands: those with the weakest
rhythm every 16 pixels and no crack that runs on into its own copy in the next tile, then by eye.

    uv run rf art draw undervault_stones
"""

import dwp
import numpy as np

from realmforge_tools.art.draw import ramp

SIZE = 16


def noise(size, seed, octaves=1):
    """Soft patches around 0, about -0.5 to 0.5."""
    return dwp.noise(SIZE, SIZE, size=size, seed=seed, octaves=octaves) - 0.5


def pieces(size, seed):
    """The pieces a stone is made of, and a tone around 0 for each of them."""
    cells = dwp.cells(SIZE, SIZE, size=size, seed=seed, jitter=1)
    return cells, dwp.chance(cells.index, seed=seed + 1) - 0.5


def finish(tones, stone):
    """The tile in the colours of the stone's ramp."""
    return dwp.drop_specks(dwp.colorize(tones.clip(0.01, 0.99), ramp(stone)), seamless=True)


def rock(seed):
    """Vaultstone's lumps in tones, without cracks; and the pieces."""
    lumps, tone = pieces((5.4, 5.4), seed)
    swell = dwp.light(np.clip(lumps.edge / 2.5, 0, 1), strength=0.42)
    return 0.58 + 0.36 * tone + swell + 0.4 * noise((4, 2), seed + 2, octaves=2), lumps


def vaultstone(seed=1060):
    tones, lumps = rock(seed)
    border = (lumps.index != np.roll(lumps.index, 1, 0)) | (lumps.index != np.roll(lumps.index, 1, 1))
    # Only some borders are open, their lower edge lit, and few of those are deep.
    depth = noise(4, seed + 3)
    crack = border & (depth < -0.06)
    tones = np.where(np.roll(crack, 1, 0) & ~crack, tones + 0.1, tones).clip(0.15, 0.85)
    tones = np.where(crack, 0.2, tones)
    return finish(np.where(border & (depth < -0.24), 0.05, tones), "vaultstone")


def mottlestone(seed=2120):
    specks, _ = pieces((2, 2), seed)
    kind = dwp.chance(specks.index, seed=seed + 1)
    dark, dim, bright, pale = kind < 0.1, kind < 0.27, kind > 0.93, kind > 0.76
    tones = np.select([dark, dim, bright, pale], [0.08, 0.32, 0.95, 0.74], 0.53)
    tones += 0.22 * noise(5.4, seed + 4, octaves=2)
    # Its specks may be a single pixel, so none are dropped.
    return dwp.colorize(tones, ramp("mottlestone"))


def siltstone(seed=6156):
    beds, tone = pieces((8, 2.7), seed)
    tones = 0.62 + 0.3 * tone + 0.45 * noise((5.4, 1.5), seed + 2)
    under = beds.index != np.roll(beds.index, 1, 0)
    depth = noise(4, seed + 3)
    tones = np.where(under & (depth < -0.02), 0.25, tones)
    return finish(np.where(under & (depth < -0.14), 0.05, tones), "siltstone")


def coreslate(seed=3408):
    chips, tone = pieces((5.4, 2.7), seed)
    edges = dwp.light(np.clip(chips.edge / 2, 0, 1), angle=100, strength=0.36)
    tones = 0.52 + 0.3 * tone + edges + 0.36 * noise((4, 2), seed + 2, octaves=2)
    return finish(tones.clip(0.18, 0.8), "coreslate")


def vaultstone_bricks(seed=1060):
    """Two rows of blocks, 16 x 8 with their joints, the second shifted by half a block."""
    y, x = np.mgrid[0:SIZE, 0:SIZE]
    row, down = y // 8, y % 8
    along = (x + 8 * row) % SIZE
    # The faces are Vaultstone worn flat: its lumps at half their strength, and an edge lit from the upper left.
    tones = 0.58 + 0.5 * (rock(seed)[0] - 0.58)
    tones += np.where(down == 0, 0.2, 0) + np.where(along == 0, 0.12, 0)
    tones -= np.where(down == 6, 0.16, 0) + np.where(along == SIZE - 2, 0.1, 0)
    corner = ((along == 0) | (along == SIZE - 2)) & ((down == 0) | (down == 6))
    chipped = corner & (dwp.chance(x, y, seed=seed + 5) < 0.5)
    tones = np.where(chipped, 0.2, tones.clip(0.16))
    return finish(np.where((down == 7) | (along == SIZE - 1), 0.05, tones), "vaultstone")


def draw():
    return {
        "block/vaultstone": vaultstone(),
        "block/mottlestone": mottlestone(),
        "block/siltstone": siltstone(),
        "block/coreslate": coreslate(),
        "block/vaultstone_bricks": vaultstone_bricks(),
    }
