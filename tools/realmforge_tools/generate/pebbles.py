"""The blockstate and block models of pebbles (kind ``pebbles``, RLM-900): one to three small stones, a pixel high, on
the block's floor.

Matěj, 2026-10-19: "make it 1-3 per block, various sizes and shapes, minimum 2x3 or 3x2, 1px tall; same color as the
stone it spawns on". A block has ``MODELS`` models, a third of them with one stone, a third with two and a third with
three, and its blockstate lists each in four turns; the game picks one by the block's position. The stones come from a
hash of the block's id and the model's number, so they are the same on every machine.
"""

from __future__ import annotations

import hashlib
from collections.abc import Iterator
from dataclasses import dataclass

from realmforge_tools.formats.jsonfmt import dump_json
from realmforge_tools.project import MOD_ID

MODELS = 6
TURNS = (0, 90, 180, 270)
MOST_STONES = 3
# A stone's shorter and longer side, in pixels: from 2 x 3 to 4 x 5.
SHORTER = (2, 4)
LONGER = (3, 5)
# A block's width in pixels; no stone touches its edge, and a pixel at least lies between two stones.
SIZE = 16


@dataclass(frozen=True)
class Stone:
    """A stone's corner on the block's floor, its size along x and z, and where its top lies on its stone's tile."""

    x: int
    z: int
    width: int
    depth: int
    u: int
    v: int

    def touches(self, other: Stone) -> bool:
        """Whether no free pixel lies between the two, corners included."""
        return (
            self.x <= other.x + other.width
            and other.x <= self.x + self.width
            and self.z <= other.z + other.depth
            and other.z <= self.z + self.depth
        )


def models(block_id: str, stone: str) -> dict[str, bytes]:
    """The blockstate and block models of pebbles of the block ``stone``, by path under ``assets/realmforge/``."""
    names = [f"{block_id}_{number}" for number in range(1, MODELS + 1)]
    files = {
        f"blockstates/{block_id}.json": dump_json(
            {
                "variants": {
                    "": [
                        {"model": f"{MOD_ID}:block/{name}"} | ({"y": turn} if turn else {})
                        for name in names
                        for turn in TURNS
                    ]
                }
            }
        )
    }
    texture = f"{MOD_ID}:block/{stone}"
    for index, name in enumerate(names):
        count = 1 + index * MOST_STONES // MODELS
        files[f"models/block/{name}.json"] = dump_json(
            {
                "textures": {"particle": texture, "stone": texture},
                "elements": [_element(each) for each in stones(f"{MOD_ID}:{name}", count)],
            }
        )
    return files


def stones(seed: str, count: int) -> list[Stone]:
    """``count`` stones that touch neither each other nor the block's edge."""
    draws = _draws(seed)
    placed: list[Stone] = []
    while len(placed) < count:
        shorter = _between(draws, *SHORTER)
        longer = _between(draws, max(shorter, LONGER[0]), LONGER[1])
        width, depth = (shorter, longer) if next(draws) % 2 else (longer, shorter)
        stone = Stone(
            x=_between(draws, 1, SIZE - 1 - width),
            z=_between(draws, 1, SIZE - 1 - depth),
            width=width,
            depth=depth,
            # Another piece of the tile than the one it lies on, or its top would not stand out from the floor.
            u=_between(draws, 0, SIZE - width),
            v=_between(draws, 0, SIZE - depth),
        )
        if not any(stone.touches(other) for other in placed):
            placed.append(stone)
    return placed


def _element(stone: Stone) -> dict[str, object]:
    """A stone as a model's box: its top, and its four sides, each a row of the tile. Nobody sees its bottom."""
    left, top, right, bottom = stone.u, stone.v, stone.u + stone.width, stone.v + stone.depth
    faces = {
        "up": [left, top, right, bottom],
        "north": [left, top, right, top + 1],
        "south": [left, bottom - 1, right, bottom],
        "east": [top, left, bottom, left + 1],
        "west": [top, right - 1, bottom, right],
    }
    return {
        "from": [stone.x, 0, stone.z],
        "to": [stone.x + stone.width, 1, stone.z + stone.depth],
        "faces": {side: {"uv": uv, "texture": "#stone"} for side, uv in faces.items()},
    }


def _draws(seed: str) -> Iterator[int]:
    """Endless numbers of 32 bits from a hash of ``seed``."""
    block = 0
    while True:
        digest = hashlib.sha256(f"{seed}/{block}".encode()).digest()
        for start in range(0, len(digest), 4):
            yield int.from_bytes(digest[start : start + 4])
        block += 1


def _between(draws: Iterator[int], lowest: int, highest: int) -> int:
    return lowest + next(draws) % (highest - lowest + 1)
