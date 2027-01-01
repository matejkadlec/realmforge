"""What lies about in Prisoner's Kingdom, for the rooms that share it (``_look.py``)."""

from __future__ import annotations

from realmforge_tools.rooms.block_states import DIRECTIONS, is_full
from realmforge_tools.rooms.kit import Room, box, hanging_chain, laid, ring, speck
from realmforge_tools.rooms.structure import Pos

TIMBER = "minecraft:dark_oak_log"
BARS = "minecraft:iron_bars"
STRAW = "minecraft:hay_block[axis=x]"
BUCKET = "minecraft:water_cauldron[level=1]"
WEB = "minecraft:cobweb"


def cage(room: Room, middle: tuple[int, int], y: int) -> None:
    """A cage three blocks wide with its floor at ``y``, on a chain from the vault, and who was left in it."""
    x, z = middle
    low, high = (x - 1, z - 1), (x + 1, z + 1)
    room.fill(box((low[0], y, low[1]), (high[0], y, high[1])), "minecraft:dark_oak_slab[type=top]")
    for up in (1, 2):
        room.fill(ring((low[0], y + up, low[1]), (high[0], y + up, high[1])), BARS)
    room.put((x, y + 2, z), "minecraft:air")
    room.skull((x, y + 1, z))
    room.fill(box((low[0], y + 3, low[1]), (high[0], y + 3, high[1])), "minecraft:dark_oak_slab[type=bottom]")
    room.put((x, y + 3, z), "minecraft:dark_oak_planks")
    hanging_chain(room, (x, y + 4, z))


def timber(room: Room, start: Pos, axis: str, length: int) -> None:
    """A beam that lies where it fell, over whatever cells are free."""
    step = {"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[axis]
    cells = [tuple(c + d * i for c, d in zip(start, step, strict=True)) for i in range(length)]
    room.fill([cell for cell in cells if room.open(cell)], laid(TIMBER, axis))


def cobwebs(room: Room, count: int, seed: int, stone_only: bool = False) -> None:
    """``count`` webs under the vault, each in a corner at a wall, far over anybody's head and never next to
    a light. ``seed`` picks the corners. With ``stone_only`` a corner is one of full blocks inside the room, never of bars,
    a rail or a doorway."""

    def held(room: Room, at: Pos) -> bool:
        return is_full(room[at].name) if stone_only else not room.open(at)

    doorways = {
        cell for cell in room.blocks if cell[0] in (0, room.size[0] - 1) or cell[2] in (0, room.size[2] - 1)
    }
    corners = [
        (x, y, z)
        for x, y, z in room.blocks
        if not (stone_only and (x, y, z) in doorways)
        and all(room.open((x, y - down, z)) for down in range(4))
        and not room.open((x, y + 1, z))
        and sum(held(room, (x + dx, y, z + dz)) for dx, dz in DIRECTIONS.values()) >= 2
        and any(not room.open((x + dx, y - 2, z + dz)) for dx, dz in DIRECTIONS.values())
        and not any("lantern" in room[near].name for near in _around(room, (x, y, z)))
    ]
    for at in sorted(corners, key=lambda cell: speck(cell, seed))[:count]:
        room.put(at, WEB)


def _around(room: Room, pos: Pos) -> list[Pos]:
    low, high = tuple(c - 1 for c in pos), tuple(c + 1 for c in pos)
    return [cell for cell in box(low, high) if room.inside(cell)]


def bed(room: Room, at: Pos, skull: bool = False) -> None:
    """A bundle of straw to sleep on, and with ``skull`` the one who slept there, on top of it."""
    room.put(at, STRAW)
    if skull:
        room.skull((at[0], at[1] + 1, at[2]))
