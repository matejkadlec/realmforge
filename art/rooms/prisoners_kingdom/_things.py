"""What lies about in Prisoner's Kingdom, for the rooms that share it (look A, ``_look.py``)."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, box, hanging_chain, laid, ring
from realmforge_tools.rooms.structure import Pos

TIMBER = "minecraft:dark_oak_log"
BARS = "minecraft:iron_bars"
STRAW = "minecraft:hay_block[axis=x]"


def cage(room: Room, middle: tuple[int, int], y: int) -> None:
    """A cage three blocks wide with its floor at ``y``, on a chain from the vault, and who was left in it."""
    x, z = middle
    low, high = (x - 1, z - 1), (x + 1, z + 1)
    room.fill(box((low[0], y, low[1]), (high[0], y, high[1])), "minecraft:dark_oak_slab[type=top]")
    for up in (1, 2):
        room.fill(ring((low[0], y + up, low[1]), (high[0], y + up, high[1])), BARS)
    room.put((x, y + 2, z), "minecraft:air")
    room.skull((x, y + 1, z), 6)
    room.fill(box((low[0], y + 3, low[1]), (high[0], y + 3, high[1])), "minecraft:dark_oak_slab[type=bottom]")
    room.put((x, y + 3, z), "minecraft:dark_oak_planks")
    hanging_chain(room, (x, y + 4, z))


def timber(room: Room, start: Pos, axis: str, length: int) -> None:
    """A beam that lies where it fell, over whatever cells are free."""
    step = {"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[axis]
    cells = [tuple(c + d * i for c, d in zip(start, step, strict=True)) for i in range(length)]
    room.fill([cell for cell in cells if room.open(cell)], laid(TIMBER, axis))
