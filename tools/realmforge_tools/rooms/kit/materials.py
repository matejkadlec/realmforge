"""What a room is made of: block families, patterns, and mixes of blocks that follow a reason.

A **material** is a block (``minecraft:deepslate_tiles``, a block state text or a ``BlockState``) or a function from a
position to one. A **field** says how strong something is at a position, from 0 to 1: near the floor, along a crack,
in the middle of a path. ``Mix`` turns fields into blocks, so moss sits where water gathers and steps are worn where
people walked, instead of noise that is the same everywhere.

Everything is a function of the position and a seed, never of the order of the calls or of ``random``, so a room's
bytes are the same on every run and one part of a room can change without moving the noise in the others.
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, replace

from realmforge_tools.rooms.structure import BlockState, Pos

Paint = Callable[[Pos], "str | BlockState"]
Material = str | BlockState | Paint


def block(material: Material, pos: Pos) -> BlockState:
    """The block state ``material`` gives at ``pos``."""
    value = material(pos) if callable(material) else material
    return BlockState.parse(value) if isinstance(value, str) else value


@dataclass(frozen=True)
class Family:
    """A stone and the shapes that go with it. Our own stones have no stairs, slabs or walls, so theirs come from
    vanilla's deepslate (Matěj's decision 4A on RLM-730)."""

    full: Material
    stairs: str
    slab: str
    wall: str = "minecraft:deepslate_brick_wall"

    def stair(self, facing: str, half: str = "bottom") -> BlockState:
        return BlockState(self.stairs, (("facing", facing), ("half", half)))

    def slabs(self, kind: str = "bottom") -> BlockState:
        return BlockState(self.slab, (("type", kind),))

    def laid(self, axis: str) -> Family:
        """The same family with its full blocks lying along ``axis``: a beam of logs, an arch of pillars."""
        return replace(self, full=laid(self.full, axis))


# Blocks with a grain, which stand upright unless told otherwise (``RotatedPillarBlock``).
_GRAINED = (
    "_log",
    "_wood",
    "_stem",
    "_hyphae",
    "_pillar",
    "_chain",
    "_froglight",
    "minecraft:basalt",
    "minecraft:polished_basalt",
    "minecraft:bone_block",
    "minecraft:deepslate",
    "minecraft:hay_block",
    "minecraft:bamboo_block",
)


def laid(material: Material, axis: str) -> Paint:
    """``material`` with its grain along ``axis`` (``x``, ``y`` or ``z``) where its block has one."""

    def paint(pos: Pos) -> BlockState:
        state = block(material, pos)
        if not state.name.endswith(_GRAINED):
            return state
        return BlockState(state.name, tuple(sorted({**dict(state.properties), "axis": axis}.items())))

    return paint


def deepslate(kind: str) -> Family:
    """Vanilla's deepslate family ``brick``, ``tile``, ``polished`` or ``cobbled``."""
    full = {"brick": "deepslate_bricks", "tile": "deepslate_tiles"}.get(kind, f"{kind}_deepslate")
    shape = f"deepslate_{kind}" if kind in ("brick", "tile") else f"{kind}_deepslate"
    return Family(
        *(f"minecraft:{name}" for name in (full, f"{shape}_stairs", f"{shape}_slab", f"{shape}_wall"))
    )


BRICK, TILE, POLISHED, COBBLED = (deepslate(kind) for kind in ("brick", "tile", "polished", "cobbled"))


def shaped(full: Material, like: Family = BRICK) -> Family:
    """``full`` as the whole blocks of a family whose stairs, slabs and walls are another one's."""
    return Family(full, like.stairs, like.slab, like.wall)


# --- numbers from positions ----------------------------------------------------------------------------------------

_MASK = 0xFFFFFFFF


def speck(pos: Sequence[int], seed: int = 0) -> float:
    """A number from 0 to 1 for a position, unlike its neighbours'."""
    value = (seed * 0x9E3779B1 + 0x7F4A7C15) & _MASK
    for coordinate in pos:
        value ^= (coordinate * 0x85EBCA6B) & _MASK
        value = (value * 0xC2B2AE35) & _MASK
        value ^= value >> 15
        value = (value * 0x27D4EB2F) & _MASK
        value ^= value >> 13
    return value / (_MASK + 1)


def noise(pos: Sequence[int], grain: float = 3.0, seed: int = 0) -> float:
    """A number from 0 to 1 that changes slowly from one position to the next, over about ``grain`` blocks: patches,
    not speckles."""
    low = [math.floor(c / grain) for c in pos]
    part = [c / grain - f for c, f in zip(pos, low, strict=True)]
    part = [p * p * (3 - 2 * p) for p in part]
    total = 0.0
    for corner in range(2 ** len(low)):
        weight = 1.0
        at = []
        for axis, (cell, share) in enumerate(zip(low, part, strict=True)):
            up = corner >> axis & 1
            at.append(cell + up)
            weight *= share if up else 1 - share
        total += weight * speck(at, seed)
    # A mean of eight numbers stays near a half: spread it, so a field of 0.2 covers about a fifth of a surface.
    return min(1.0, max(0.0, (total - 0.5) * 1.9 + 0.5))


# --- fields: reasons -----------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Field:
    """How strong something is at a position, from 0 to 1. Fields multiply (both reasons), scale by a number and
    join with ``|`` (either reason); ``~`` turns one round."""

    at: Callable[[Pos], float]

    def __call__(self, pos: Pos) -> float:
        return min(1.0, max(0.0, self.at(pos)))

    def __mul__(self, other: Field | float) -> Field:
        if isinstance(other, Field):
            return Field(lambda pos: self(pos) * other(pos))
        return Field(lambda pos: self(pos) * other)

    __rmul__ = __mul__

    def __or__(self, other: Field) -> Field:
        return Field(lambda pos: max(self(pos), other(pos)))

    def __invert__(self) -> Field:
        return Field(lambda pos: 1 - self(pos))


def always(strength: float = 1.0) -> Field:
    return Field(lambda pos: strength)


def low(y: int, reach: float) -> Field:
    """Strong at height ``y`` and gone ``reach`` blocks above it: damp, moss, the dirt feet leave."""
    return Field(lambda pos: 1 - (pos[1] - y) / reach if pos[1] >= y else 1.0)


def high(y: int, reach: float) -> Field:
    """Strong at height ``y`` and gone ``reach`` blocks below it: soot, what drips from a ceiling."""
    return Field(lambda pos: 1 - (y - pos[1]) / reach if pos[1] <= y else 1.0)


def near(cells: Iterable[Pos], reach: float) -> Field:
    """Strong at ``cells`` and gone ``reach`` blocks from the nearest of them: round a crack, a light, a doorway."""
    known = sorted(set(cells))
    buckets: dict[Pos, list[Pos]] = {}
    size = max(1, math.ceil(reach))
    for cell in known:
        buckets.setdefault((cell[0] // size, cell[1] // size, cell[2] // size), []).append(cell)

    def strength(pos: Pos) -> float:
        bx, by, bz = pos[0] // size, pos[1] // size, pos[2] // size
        best = reach
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for cell in buckets.get((bx + dx, by + dy, bz + dz), ()):
                        best = min(best, math.dist(pos, cell))
        return 1 - best / reach

    return Field(strength)


def path(points: Sequence[tuple[float, float]], width: float) -> Field:
    """Strong along a line on the floor through ``points`` (x, z) and gone ``width`` blocks beside it: where people
    walked."""

    def strength(pos: Pos) -> float:
        distance = min(_to_segment((pos[0], pos[2]), a, b) for a, b in itertools.pairwise(points))
        return 1 - distance / width

    return Field(strength)


def _to_segment(p: tuple[float, float], a: tuple[float, float], b: tuple[float, float]) -> float:
    dx, dz = b[0] - a[0], b[1] - a[1]
    length = dx * dx + dz * dz
    t = 0.0 if length == 0 else min(1.0, max(0.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / length))
    return math.dist(p, (a[0] + t * dx, a[1] + t * dz))


class Mix:
    """A material of patches: at each position the first patch whose field is stronger than the position's own number
    gives the block, and the base where none is. ``grain`` is the patches' size in blocks (1 for single blocks)."""

    def __init__(self, base: Material, *patches: tuple[Material, Field], seed: int = 0, grain: float = 2.5):
        self.base = base
        self.patches = patches
        self.seed = seed
        self.grain = grain

    def __call__(self, pos: Pos) -> BlockState:
        for index, (material, field) in enumerate(self.patches):
            strength = field(pos)
            if strength <= 0:
                continue
            seed = self.seed * 31 + index
            roll = speck(pos, seed) if self.grain <= 1 else noise(pos, self.grain, seed)
            if roll < strength:
                return block(material, pos)
        return block(self.base, pos)


# --- floor patterns ------------------------------------------------------------------------------------------------


def checker(first: Material, second: Material, size: int = 1) -> Paint:
    """Squares of ``size`` blocks in turn, seen from above."""
    return lambda pos: block(first if (pos[0] // size + pos[2] // size) % 2 == 0 else second, pos)


def tiles(rows: Sequence[str], key: dict[str, Material], origin: tuple[int, int] = (0, 0)) -> Paint:
    """A pattern drawn as rows of characters (north first, west to east) and repeated over the floor."""
    height, width = len(rows), len(rows[0])
    if any(len(row) != width for row in rows):
        raise ValueError("a pattern's rows must be equally long")

    def paint(pos: Pos) -> BlockState:
        char = rows[(pos[2] - origin[1]) % height][(pos[0] - origin[0]) % width]
        return block(key[char], pos)

    return paint


def rings(centre: tuple[float, float], bands: Sequence[tuple[float, Material]], outside: Material) -> Paint:
    """Circles round ``centre`` (x, z): each band reaches to its radius, the smallest first."""

    def paint(pos: Pos) -> BlockState:
        distance = math.dist((pos[0], pos[2]), centre)
        return block(next((m for radius, m in bands if distance <= radius), outside), pos)

    return paint
