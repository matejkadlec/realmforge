"""The shapes of a room: sets of positions (boxes, discs, lines, cracks) and solids for ``Room.sculpt``.

A **solid** is a function that says whether a point (in blocks, with halves: a block's corners lie at .25 and .75) is
stone. ``Room.sculpt`` asks it at a block's eight corners and picks the full block, slab or stair that fits best, so a
vault, a dome, an arch or a face in a wall comes out as smooth as half blocks allow.
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Callable, Iterable, Sequence

from realmforge_tools.rooms.kit.materials import speck
from realmforge_tools.rooms.structure import Pos

Solid = Callable[[float, float, float], bool]
Curve = Callable[[float], float]
"""The height of an arch above its springing line at a distance from its middle."""


def box(a: Pos, b: Pos) -> set[Pos]:
    """Every position from corner ``a`` to corner ``b``, both included."""
    (x0, x1), (y0, y1), (z0, z1) = (sorted(pair) for pair in zip(a, b, strict=True))
    return {(x, y, z) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1) for z in range(z0, z1 + 1)}


def walls(a: Pos, b: Pos) -> set[Pos]:
    """The four sides of a box, without its floor and ceiling."""
    (x0, x1), _, (z0, z1) = (sorted(pair) for pair in zip(a, b, strict=True))
    return {p for p in box(a, b) if p[0] in (x0, x1) or p[2] in (z0, z1)}


def ring(a: Pos, b: Pos, width: int = 1) -> set[Pos]:
    """The border of a box seen from above, ``width`` blocks wide, inside its edge."""
    (x0, x1), _, (z0, z1) = (sorted(pair) for pair in zip(a, b, strict=True))
    return {p for p in box(a, b) if min(p[0] - x0, x1 - p[0], p[2] - z0, z1 - p[2]) < width}


def disc(centre: tuple[float, float], radius: float, y0: int, y1: int | None = None) -> set[Pos]:
    """A round slab of blocks between two heights; with a lower ``radius`` taken away from it, a round wall."""
    cx, cz = centre
    top = y0 if y1 is None else y1
    reach = math.ceil(radius) + 1
    return {
        (x, y, z)
        for x in range(math.floor(cx) - reach, math.ceil(cx) + reach + 1)
        for z in range(math.floor(cz) - reach, math.ceil(cz) + reach + 1)
        if math.dist((x, z), centre) <= radius
        for y in range(y0, top + 1)
    }


def polygon(corners: Sequence[tuple[float, float]], y0: int, y1: int | None = None) -> set[Pos]:
    """The columns inside a polygon on the floor (x, z), its edge included, between two heights."""
    top = y0 if y1 is None else y1
    xs, zs = [c[0] for c in corners], [c[1] for c in corners]
    edges = list(zip(corners, [*corners[1:], corners[0]], strict=True))
    found = set()
    for x in range(math.floor(min(xs)), math.ceil(max(xs)) + 1):
        for z in range(math.floor(min(zs)), math.ceil(max(zs)) + 1):
            inside = False
            for (ax, az), (bx, bz) in edges:
                cross = (bx - ax) * (z - az) - (bz - az) * (x - ax)
                on_edge = (
                    abs(cross) < 1e-9 and min(ax, bx) <= x <= max(ax, bx) and min(az, bz) <= z <= max(az, bz)
                )
                if on_edge:
                    inside = True
                    break
                if (az > z) != (bz > z) and x < (bx - ax) * (z - az) / (bz - az) + ax:
                    inside = not inside
            if inside:
                found |= {(x, y, z) for y in range(y0, top + 1)}
    return found


def line(a: Sequence[float], b: Sequence[float]) -> list[tuple[int, ...]]:
    """The cells of a straight line between two points of any dimension, ends included, each touching the last."""
    steps = max(1, math.ceil(max(abs(q - p) for p, q in zip(a, b, strict=True))))
    cells: list[tuple[int, ...]] = []
    for i in range(steps + 1):
        cell = tuple(math.floor(p + (q - p) * i / steps + 0.5) for p, q in zip(a, b, strict=True))
        if not cells or cells[-1] != cell:
            cells.append(cell)
    return cells


def crack(points: Sequence[tuple[float, float]], seed: int, wander: float = 0.35) -> list[tuple[int, int]]:
    """A crack on a surface (u, v) through ``points``: between two of them the line breaks again and again to one
    side, by up to ``wander`` of its length, so it is jagged but goes where the points say. Every cell shares an edge
    with the one before it."""
    bent = [points[0]]
    for index, (a, b) in enumerate(itertools.pairwise(points)):
        bent += _bend(a, b, seed * 101 + index, wander)[1:]
    cells: list[tuple[int, int]] = []
    for a, b in itertools.pairwise(bent):
        for u, v in line(a, b):
            if cells and cells[-1][0] != u and cells[-1][1] != v:
                cells.append((u, cells[-1][1]))
            if not cells or cells[-1] != (u, v):
                cells.append((u, v))
    return cells


def _bend(
    a: tuple[float, float], b: tuple[float, float], seed: int, wander: float
) -> list[tuple[float, float]]:
    length = math.dist(a, b)
    if length < 3:
        return [a, b]
    push = (
        (speck((round(a[0] * 4), round(a[1] * 4), round(length * 4)), seed) - 0.5) * 2 * wander * length / 2
    )
    middle = (
        (a[0] + b[0]) / 2 - (b[1] - a[1]) / length * push,
        (a[1] + b[1]) / 2 + (b[0] - a[0]) / length * push,
    )
    return _bend(a, middle, seed * 2 + 1, wander)[:-1] + _bend(middle, b, seed * 2 + 2, wander)


# --- arches and vaults ---------------------------------------------------------------------------------------------


def arch(half: float, rise: float | None = None, kind: str = "round") -> Curve:
    """The curve of an arch ``2 * half`` blocks wide: ``round`` (half an ellipse, a half circle when ``rise`` is
    ``half``), ``pointed`` (two arcs that meet at the top) or ``flat``. 0 outside it."""
    top = half if rise is None else rise

    def curve(offset: float) -> float:
        u = abs(offset)
        if u >= half:
            return 0.0
        if kind == "flat":
            return top
        if kind == "pointed":
            radius = (half * half + top * top) / (2 * half)
            return math.sqrt(max(0.0, radius * radius - (u + radius - half) ** 2))
        return top * math.sqrt(1 - (u / half) ** 2)

    return curve


def barrel_vault(middle: float, springing: float, curve: Curve, axis: str = "z") -> Solid:
    """Stone above a tunnel along ``axis``: ``middle`` is its middle line on the other axis (a block's middle is at
    +0.5), ``springing`` the height where the curve starts."""
    if axis == "z":
        return lambda x, y, z: y > springing + curve(x - middle)
    return lambda x, y, z: y > springing + curve(z - middle)


def groin_vault(centre: tuple[float, float], springing: float, across: Curve, along: Curve) -> Solid:
    """Stone above two tunnels that cross: ``across`` curves over x, ``along`` over z. A rib vault is this and
    ``ribs`` on its groins."""
    return lambda x, y, z: y > springing + max(across(x - centre[0]), along(z - centre[1]))


def dome(centre: tuple[float, float], radius: float, springing: float, rise: float, sides: int = 0) -> Solid:
    """Stone above a dome: round, or with ``sides`` flat sides (8 for an octagon, one side to the north)."""

    def distance(x: float, z: float) -> float:
        dx, dz = x - centre[0], z - centre[1]
        if not sides:
            return math.hypot(dx, dz)
        return max(
            dx * math.sin(2 * math.pi * i / sides) - dz * math.cos(2 * math.pi * i / sides)
            for i in range(sides)
        )

    def solid(x: float, y: float, z: float) -> bool:
        share = distance(x, z) / radius
        return share >= 1 or y > springing + rise * math.sqrt(1 - share * share)

    return solid


def ribs(solid: Solid, on_rib: Callable[[float, float], bool], depth: float) -> Solid:
    """The ribs of a vault: ``solid`` let down by ``depth`` blocks where ``on_rib`` (x, z) says so, and nothing
    elsewhere. Sculpt the ribs first and the vault behind them after."""
    return lambda x, y, z: on_rib(x, z) and solid(x, y + depth, z)


def union(cells: Iterable[Iterable[Pos]]) -> set[Pos]:
    found: set[Pos] = set()
    for part in cells:
        found |= set(part)
    return found
