"""The parts a room is put together from: columns, plinths, stairs, niches, arches, tombs.

Each takes the room and a family of blocks and places itself; none knows anything about a certain room.
"""

from __future__ import annotations

from realmforge_tools.rooms.block_states import CLOCKWISE, DIRECTIONS, OPPOSITE, is_full
from realmforge_tools.rooms.connectors import COMMON_DOOR, door_size
from realmforge_tools.rooms.kit.materials import BRICK, Family, Material
from realmforge_tools.rooms.kit.room import Room
from realmforge_tools.rooms.kit.shapes import Curve, box
from realmforge_tools.rooms.structure import Pos

Square = tuple[int, int, int, int]
"""A rectangle seen from above: x0, z0, x1, z1, both corners included."""


def skirt(room: Room, square: Square, y: int, family: Family = BRICK, half: str = "bottom") -> set[Pos]:
    """A ring of stairs round a rectangle, rising towards it (a plinth's step; ``half="top"``: a capital's flare).
    Only into air. The corners take their shape from their neighbours."""
    x0, z0, x1, z1 = square
    placed = set()
    for x in range(x0 - 1, x1 + 2):
        for z in range(z0 - 1, z1 + 2):
            if x0 <= x <= x1 and z0 <= z <= z1:
                continue
            facing = "south" if z < z0 else "north" if z > z1 else "east" if x < x0 else "west"
            if room.open((x, y, z)):
                room.put((x, y, z), family.stair(facing, half))
                placed.add((x, y, z))
    return placed


def column(
    room: Room,
    square: Square,
    y0: int,
    y1: int,
    shaft: Material,
    family: Family = BRICK,
    *,
    base: bool = True,
    capital: bool = True,
) -> set[Pos]:
    """A column over a rectangle (one block, 2 x 2, 3 x 3, ...) from ``y0`` to ``y1``: the shaft, a foot of stairs
    round its lowest block and a flare of upside-down stairs under the ceiling."""
    x0, z0, x1, z1 = square
    cells = box((x0, y0, z0), (x1, y1, z1))
    room.fill(cells, shaft)
    if base:
        room.fill(box((x0, y0, z0), (x1, y0, z1)), family.full)
        cells |= skirt(room, square, y0, family)
    if capital:
        room.fill(box((x0, y1, z0), (x1, y1, z1)), family.full)
        cells |= skirt(room, square, y1, family, "top")
    return cells


def stairway(
    room: Room,
    foot: Pos,
    towards: str,
    steps: int,
    width: int,
    family: Family = BRICK,
    under: Material | None = None,
    headroom: int = 4,
) -> Pos:
    """Stairs up from ``foot``, the middle cell of the first step, ``width`` blocks wide (odd): each step a block on
    and a block up, stone under it, ``headroom`` blocks of air over it. Turn ``towards`` and the foot round for
    stairs down. Returns the cell in front of the last step, one block above it."""
    dx, dz = DIRECTIONS[towards]
    side = DIRECTIONS[CLOCKWISE[towards]]
    x, y, z = foot
    for i in range(steps):
        for across in range(-(width // 2), width // 2 + 1):
            at = (x + dx * i + side[0] * across, y + i, z + dz * i + side[1] * across)
            for up in range(1, headroom + 1):
                if room.inside((at[0], at[1] + up, at[2])):
                    room.put((at[0], at[1] + up, at[2]), "minecraft:air")
            for down in range(y, at[1]):
                room.put((at[0], down, at[2]), under or family.full)
            room.put(at, family.stair(towards))
    return x + dx * steps, y + steps, z + dz * steps


def niche(
    room: Room, at: Pos, wall: str, width: int = 1, height: int = 2, depth: int = 1, family: Family = BRICK
) -> list[Pos]:
    """A niche in the wall on the ``wall`` side: ``at`` is the lowest middle block of its opening in the wall's face.
    From three blocks of width on, upside-down stairs round its top corners. Returns its floor cells, the
    deepest row first."""
    dx, dz = DIRECTIONS[wall]
    right = DIRECTIONS[CLOCKWISE[wall]]
    reach = range(-((width - 1) // 2), width // 2 + 1)
    cells = []
    for into in range(depth - 1, -1, -1):
        for across in reach:
            x = at[0] + dx * into + right[0] * across
            z = at[2] + dz * into + right[1] * across
            for up in range(height):
                room.put((x, at[1] + up, z), "minecraft:air")
            cells.append((x, at[1], z))
            if width >= 3 and across in (reach[0], reach[-1]):
                outward = CLOCKWISE[wall] if across > 0 else OPPOSITE[CLOCKWISE[wall]]
                room.put((x, at[1] + height - 1, z), family.stair(outward, "top"))
    return cells


def hanging_chain(
    room: Room, end: Pos, chain: str = "minecraft:iron_chain", holder: Material | None = None
) -> None:
    """A chain from whatever is above ``end`` down to that cell, over a chain that hangs there already. A slab or a
    stair of the vault would leave a gap over it, so ``holder`` takes its place, a full block: the look's ceiling
    unless the script names one."""
    x, y, z = end
    while room.open((x, y, z)) or room[x, y, z].name.endswith("_chain"):
        room.put((x, y, z), f"{chain}[axis=y]")
        y += 1
    if holder is None and room.look is not None:
        holder = room.look.ceiling
    if holder is not None and not is_full(room[x, y, z].name):
        room.put((x, y, z), holder)


def hanging_lantern(
    room: Room,
    pos: Pos,
    lantern: str,
    chain: str = "minecraft:iron_chain",
    holder: Material | None = None,
) -> None:
    """A lantern at ``pos``, on a ``hanging_chain`` from whatever is above it."""
    room.put(pos, f"{lantern}[hanging=true]")
    hanging_chain(room, (pos[0], pos[1] + 1, pos[2]), chain, holder)


def door_frame(room: Room, side: str, material: Material, keystone: Material | None = None) -> None:
    """The frame of the doorway on ``side``, one block wide round its opening in the outermost layer, with a
    ``keystone`` over its middle. Two rooms meet there, so every room of a dungeon should have the same."""
    pos = next((pos for at, pos in room.doors if at == side), None)
    if pos is None:
        raise ValueError(f"{room.name}: no doorway on the {side} side; call Room.doorway first")
    width, height = door_size(room.data[pos]["name"]) or COMMON_DOOR
    dx, dz = DIRECTIONS[CLOCKWISE[side]]
    half = width // 2 + 1
    for along in range(-half, half + 1):
        for up in range(height + 1):
            cell = (pos[0] + dx * along, pos[1] + up, pos[2] + dz * along)
            if (abs(along) == half or up == height) and room.inside(cell):
                room.put(cell, keystone if keystone is not None and along == 0 else material)


def archway(
    room: Room,
    middle: tuple[float, float],
    y: int,
    axis: str,
    half: float,
    springing: float,
    curve: Curve,
    thickness: float,
    depth: tuple[int, int],
    family: Family = BRICK,
) -> None:
    """An arch across a passage along ``axis``: two posts and a curve of ``thickness`` blocks over an opening
    ``2 * half`` wide, from ``y`` up, springing at height ``springing``, over the cells ``depth`` (from, to) along
    the axis. ``middle`` is the opening's middle line (x, z), only the coordinate across the passage counts."""
    centre = middle[0] if axis == "z" else middle[1]
    outer = half + thickness
    scale = outer / half

    def solid(x: float, h: float, z: float) -> bool:
        u = abs((x if axis == "z" else z) - centre)
        if u >= outer:
            return False
        opening = u < half and h < springing + curve(u)
        body = h < springing + curve(u / scale) * scale
        return body and not opening

    first, last = int(centre - outer) - 1, int(centre + outer) + 1
    top = int(springing + curve(0) * scale) + 1
    if axis == "z":
        cells = box((first, y, depth[0]), (last, top, depth[1]))
    else:
        cells = box((depth[0], y, first), (depth[1], top, last))
    room.sculpt({c for c in cells if room.inside(c)}, solid, family, carve=False)
