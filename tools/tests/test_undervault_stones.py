"""Undervault's four stones keep their detail (RLM-1049): Matěj found large patches of one colour too plain."""

from __future__ import annotations

import pytest
from PIL import Image

from realmforge_tools.project import RepoPaths

SIZE = 16


@pytest.mark.parametrize("stone", ["vaultstone", "mottlestone", "siltstone", "coreslate"])
def test_a_stone_is_made_of_many_different_pixels(stone: str) -> None:
    with Image.open(RepoPaths().root / "art" / "textures" / "block" / f"{stone}.png") as picture:
        tile = picture.convert("RGB")
    pixels = [[tile.getpixel((x, y)) for x in range(SIZE)] for y in range(SIZE)]
    # The tile joins itself on every side, so its last row and column have the first ones as their neighbours.
    equal = sum(
        (pixels[y][x] == pixels[y][(x + 1) % SIZE]) + (pixels[y][x] == pixels[(y + 1) % SIZE][x])
        for y in range(SIZE)
        for x in range(SIZE)
    )
    assert equal / (2 * SIZE * SIZE) < 0.25
    assert len({color for row in pixels for color in row}) >= 10
