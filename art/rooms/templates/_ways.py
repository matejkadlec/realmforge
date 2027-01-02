"""What the ways between a dungeon's fights are built from: wall courses, tunnels on ribs, flights of stairs, the heap of
something that fell. A part that templates share (``load("templates/_ways")``), no room."""

from __future__ import annotations

import math
from bisect import bisect_right
from collections.abc import Collection, Iterable, Mapping, Sequence

from realmforge_tools.rooms.block_states import DIRECTIONS
from realmforge_tools.rooms.kit import Look, Room, arch, barrel_vault, door_frame, groin_vault, speck
from realmforge_tools.rooms.structure import Pos

FLOOR = 1
"""The cell feet are in, in a room with one floor."""
EYE = 1.62


def courses(room: Room, look: Look, bands: Collection[int] = ()) -> None:
    """Dresses the bare walls: a base course wherever a wall meets a floor, also up a flight of steps, and a band of
    trim at each height of ``bands``."""
    room.skin("wall", look.wall)
    foot = {
        (x + dx, y, z + dz)
        for x, y, z in room.blocks
        if room.open((x, y, z)) and not room.open((x, y - 1, z))
        for dx, dz in DIRECTIONS.values()
    }
    room.skin("wall", look.wall_base, within=foot, touched=True)
    room.skin("wall", look.wall_trim, within={c for c in room.blocks if c[1] in bands}, touched=True)


def doorways(room: Room, look: Look, doors: Mapping[str, int]) -> None:
    """A framed doorway on each side of ``doors``, its floor at the height given."""
    for side, y in doors.items():
        room.doorway(side, y)
        door_frame(room, side, look.wall_trim, look.accent)


def tunnel(
    room: Room,
    look: Look,
    cells: Iterable[Pos],
    middle: float,
    springing: float,
    half: float,
    rise: float,
    ribs: Collection[int] = (),
    axis: str = "z",
) -> None:
    """A barrel vault along ``axis`` over the open ones of ``cells``, with a rib a block deeper at each of ``ribs``."""
    curve, along = arch(half, rise), 2 if axis == "z" else 0
    free = {c for c in cells if room.open(c)}
    on_ribs = {c for c in free if c[along] in ribs}
    beam = look.ribs.laid("x" if axis == "z" else "z")
    room.sculpt(on_ribs, barrel_vault(middle, springing - 0.9, curve, axis), beam, carve=False)
    room.sculpt(free - on_ribs, barrel_vault(middle, springing, curve, axis), look.vault, carve=False)


def groin(
    room: Room,
    look: Look,
    cells: Iterable[Pos],
    centre: tuple[float, float],
    half: float,
    springing: float,
    rise: float,
) -> None:
    """A square groin vault over the open ones of ``cells``: high over the middle of each side, low in the corners, with
    a rib a block deeper along both diagonals. ``centre`` is the middle (x, z), ``half`` from there to a side."""
    curve = arch(half, rise)
    shell = groin_vault(centre, springing, curve, curve)
    free = {c for c in cells if room.open(c)}
    on_ribs = {c for c in free if abs(abs(c[0] + 0.5 - centre[0]) - abs(c[2] + 0.5 - centre[1])) < 0.1}
    room.sculpt(on_ribs, lambda x, y, z: shell(x, y + 0.9, z), look.ribs, carve=False)
    room.sculpt(free - on_ribs, shell, look.vault, carve=False)


def shelf(room: Room, look: Look, cells: Iterable[Pos]) -> None:
    """Boards of slabs in the upper half of ``cells``: what stands on one stands in the cell above it."""
    room.fill(cells, look.trim.slabs("top"))


def bays(edges: Sequence[float], rise: float, at: float) -> float:
    """How high a row of arches from edge to edge stands at ``at``: up over each bay, down on the lines between."""
    index = min(len(edges) - 2, max(0, bisect_right(edges, at) - 1))
    left, right = edges[index], edges[index + 1]
    return arch((right - left) / 2, rise)(at - (left + right) / 2)


def flight(room: Room, look: Look, start: Pos, towards: str, steps: int, across: range) -> None:
    """``steps`` stairs up from ``start``, over the whole of ``across`` (x for a flight to the north or south, z for
    one to the east or west), solid down to the foot of the first."""
    dx, dz = DIRECTIONS[towards]
    x, y, z = start
    for i in range(steps):
        for side in across:
            at = (side, y + i, z + dz * i) if dz else (x + dx * i, y + i, side)
            room.fill([(at[0], down, at[2]) for down in range(y, at[1])], look.trim.full)
            room.put(at, look.trim.stair(towards))


def stringers(room: Room, look: Look, start: Pos, towards: str, steps: int, sides: Iterable[int]) -> None:
    """The ramps that close a flight on its ``sides``, a block above its steps; ``start``, ``towards`` and ``steps`` are
    the flight's."""
    for side in sides:
        flight(room, look, (start[0], start[1] + 1, start[2]), towards, steps, range(side, side + 1))
        dx, dz = DIRECTIONS[towards]
        for i in range(steps):
            room.put(
                (side, start[1], start[2] + dz * i) if dz else (start[0] + dx * i, start[1], side),
                look.trim.full,
            )


def heap(
    room: Room, look: Look, top: tuple[float, float], height: float, slope: float, seed: int, y: int = FLOOR
) -> None:
    """What lies under a place that fell in: highest at ``top`` (x, z), lower by ``slope`` a block from there, uneven,
    and finished with slabs. Only on open floor."""
    reach = math.ceil(height / slope) + 1
    cx, cz = round(top[0]), round(top[1])
    for x in range(cx - reach, cx + reach + 1):
        for z in range(cz - reach, cz + reach + 1):
            tall = height - slope * math.dist((x, z), top) + 1.4 * (speck((x, z), seed) - 0.5)
            if tall < 0.4 or not room.open((x, y, z)) or room.open((x, y - 1, z)):
                continue
            whole = int(tall)
            for up in range(whole):
                if room.open((x, y + up, z)):
                    room.put((x, y + up, z), look.rubble)
            if tall - whole >= 0.4 and room.open((x, y + whole, z)):
                room.put((x, y + whole, z), look.pillar.slabs())


def torn(
    room: Room, look: Look, cells: Iterable[Pos], middle: tuple[float, float, float], radius: float, seed: int
) -> None:
    """A hole with a ragged edge where part of a vault came down; the raw ground shows over it."""
    for x, y, z in sorted(cells):
        if math.dist((x, y, z), middle) + 1.1 * speck((x, y, z), seed) < radius:
            room.carve([(x, y, z)])
            over = (x, y + 1, z)
            if room.inside(over) and not room.open(over):
                room.put(over, look.rubble)
