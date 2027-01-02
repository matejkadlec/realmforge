"""Undervault's four stones and the Bricks cut from Vaultstone, 16 x 16 tiles (RLM-901, RLM-1049).

Every stone is a rock with a build of its own, not only a colour. Matěj on the placeholders (2026-10-19): "it does not
really look as a stone, more like colored sand", and Coreslate "a lot darker, ... way closer to Deepslate":

- Vaultstone, the realm's main stone: rough lumps of mid grey, with short cracks where they meet;
- Mottlestone: brown, speckled dark and pale, with a few grey and rusty grains;
- Siltstone, below the floor: pale and fine, broken seams under its thin beds, a grain of sand here and there;
- Coreslate, the ceiling's: dark, broken chips with black gaps;
- Vaultstone Bricks: two rows of blocks hewn from Vaultstone, in its colours.

The stones are full of detail (Matěj, 2027-01-02, RLM-1049: "more different pixels", as in vanilla's dirt): large
pieces give the build, small chips and single grains lie on them, and only about one neighbour in five has the same
colour. What is wider than a few pixels is evened out, or the eye finds it again every 16 pixels. The Bricks are calmer
and stay as they were drawn for RLM-901.

A stone fills whole walls, so it is judged as a wall. The seeds were picked from thousands: those with the weakest
rhythm every 16 pixels, then by eye.

    uv run rf art draw undervault_stones
"""

import dwp
import numpy as np

from realmforge_tools.art.draw import ramp

SIZE = 16
Y, X = np.mgrid[0:SIZE, 0:SIZE]


def noise(size, seed, octaves=1):
    """Soft patches around 0, about -0.5 to 0.5."""
    return dwp.noise(SIZE, SIZE, size=size, seed=seed, octaves=octaves) - 0.5


def pieces(size, seed):
    """The pieces a stone is made of, and a tone around 0 for each of them."""
    cells = dwp.cells(SIZE, SIZE, size=size, seed=seed, jitter=1)
    return cells, dwp.chance(cells.index, seed=seed + 1) - 0.5


def grains(seed):
    """A value around 0 for every single pixel."""
    return dwp.chance(X, Y, seed=seed) - 0.5


def swell(large, reach, angle, strength):
    """Light on the large pieces, which rise from their borders."""
    return dwp.light(np.clip(large.edge / reach, 0, 1), angle=angle, strength=strength)


def even(tones, share=0.7):
    """The tones with most of their wide light and dark patches taken out; the small detail stays."""
    across, down = np.fft.fftfreq(SIZE)[None], np.fft.fftfreq(SIZE)[:, None]
    wide = np.fft.fft2(tones) * np.exp(-2 * (np.pi * 2.4) ** 2 * (across**2 + down**2))
    patches = np.fft.ifft2(wide).real
    return tones - share * (patches - patches.mean())


def borders(large, sideways=True):
    """The pixels right under a border between two pieces and, ``sideways``, right of one."""
    under = large.index != np.roll(large.index, 1, 0)
    return under | (large.index != np.roll(large.index, 1, 1)) if sideways else under


def gaps(border, seed, share, size=2.5):
    """The ``share`` of the border's pixels that is open, in runs about ``size`` long."""
    depth = noise(size, seed) + 0.15 * grains(seed + 1)
    return border & (depth < np.quantile(depth[border], share))


def lit_below(tones, gap, light):
    """The tones with the lower edge of every gap lit."""
    return np.where(np.roll(gap, 1, 0) & ~gap, tones + light, tones)


def paint(tones, stone):
    """The tile in the finest colours of the stone."""
    return dwp.colorize(tones.clip(0.005, 0.995), ramp(f"{stone} fine"))


def strew(tile, where, colour):
    """The tile with single grains of another colour."""
    tile = tile.copy()
    tile[where, :3] = colour
    return tile


def vaultstone(seed=3334):
    lumps, tone = pieces((5.4, 4.6), seed)
    _, chip = pieces((2.2, 1.6), seed + 10)
    tones = 0.57 + 0.26 * tone + swell(lumps, 2.5, 135, 0.32) + 0.24 * chip + 0.22 * grains(seed + 20)
    border = borders(lumps)
    crack, deep = gaps(border, seed + 3, 0.34), gaps(border, seed + 3, 0.1)
    tones = lit_below(even(tones, 0.6), crack, 0.11).clip(0.2, 0.94)
    tones = np.where(crack, 0.27 + 0.16 * grains(seed + 21), tones)
    return paint(np.where(deep, 0.05, tones), "vaultstone")


def mottlestone(seed=1609):
    specks, _ = pieces((2.1, 1.9), seed)
    kind = dwp.chance(specks.index, seed=seed + 1)
    dark, dim, bright, pale = kind < 0.1, kind < 0.3, kind > 0.92, kind > 0.74
    tones = np.select([dark, dim, bright, pale], [0.13, 0.34, 0.9, 0.71], 0.53)
    tile = paint(even(tones + 0.28 * grains(seed + 5)), "mottlestone")
    grey, rusty = ramp("mottlestone grain")
    kind = grains(seed + 8) + 0.5
    return strew(strew(tile, kind < 0.035, grey), kind > 0.965, rusty)


def siltstone(seed=2883):
    beds, tone = pieces((9, 2.9), seed)
    _, streak = pieces((3.6, 1), seed + 10)
    tones = 0.6 + 0.16 * tone + 0.32 * streak + 0.18 * grains(seed + 20)
    border = borders(beds, sideways=False)
    seam, deep = gaps(border, seed + 3, 0.42, size=3), gaps(border, seed + 3, 0.15, size=3)
    tones = lit_below(even(tones), seam, 0.13).clip(0.25, 0.97)
    tones = np.where(seam, 0.3 + 0.16 * grains(seed + 21), tones)
    tile = paint(np.where(deep, 0.08, tones), "siltstone")
    return strew(tile, (grains(seed + 8) + 0.5 < 0.035) & ~seam, ramp("siltstone grain")[0])


def coreslate(seed=3763):
    chips, tone = pieces((5.4, 3.2), seed)
    _, flake = pieces((2.3, 1.4), seed + 10)
    tones = 0.52 + 0.22 * tone + swell(chips, 2, 110, 0.28) + 0.28 * flake + 0.26 * grains(seed + 20)
    border = borders(chips)
    gap, deep = gaps(border, seed + 3, 0.26), gaps(border, seed + 3, 0.08)
    tones = lit_below(even(tones), gap, 0.1).clip(0.2, 0.97)
    tones = np.where(gap, 0.16 + 0.14 * grains(seed + 21), tones)
    return paint(np.where(deep, 0.06, tones), "coreslate")


def rough_face(seed):
    """Large lumps of Vaultstone in tones, without cracks and chips: what the Bricks are hewn from."""
    lumps, tone = pieces((5.4, 5.4), seed)
    return 0.58 + 0.36 * tone + swell(lumps, 2.5, 135, 0.42) + 0.4 * noise((4, 2), seed + 2, octaves=2)


def vaultstone_bricks(seed=1060):
    """Two rows of blocks, 16 x 8 with their joints, the second shifted by half a block."""
    row, down = Y // 8, Y % 8
    along = (X + 8 * row) % SIZE
    # The faces are worn flat: their lumps at half their strength, and an edge lit from the upper left.
    tones = 0.58 + 0.5 * (rough_face(seed) - 0.58)
    tones += np.where(down == 0, 0.2, 0) + np.where(along == 0, 0.12, 0)
    tones -= np.where(down == 6, 0.16, 0) + np.where(along == SIZE - 2, 0.1, 0)
    corner = ((along == 0) | (along == SIZE - 2)) & ((down == 0) | (down == 6))
    chipped = corner & (dwp.chance(X, Y, seed=seed + 5) < 0.5)
    tones = np.where(chipped, 0.2, tones.clip(0.16))
    tones = np.where((down == 7) | (along == SIZE - 1), 0.05, tones)
    return dwp.drop_specks(dwp.colorize(tones.clip(0.01, 0.99), ramp("vaultstone")), seamless=True)


def draw():
    return {
        "block/vaultstone": vaultstone(),
        "block/mottlestone": mottlestone(),
        "block/siltstone": siltstone(),
        "block/coreslate": coreslate(),
        "block/vaultstone_bricks": vaultstone_bricks(),
    }
