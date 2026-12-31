"""What lies about in the catacombs, for the rooms that share it: what the Gatewrights left with their dead (RLM-750,
``art/rooms/undervault/treasure_treasury.py``)."""

from __future__ import annotations

from realmforge_tools.rooms.block_states import DIRECTIONS, OPPOSITE
from realmforge_tools.rooms.kit import Room, box, load
from realmforge_tools.rooms.structure import Pos

TREASURY = load("undervault/treasure_treasury")


def sign(room: Room, index: int, wall: str, at: Pos) -> None:
    """A sign of the Gatewrights' script, three by three, let into a pale wall: ``at`` is its top left block."""
    TREASURY.inscribe(room, TREASURY.SCRIPT[index], wall, at)


def candles(room: Room, pos: Pos, count: int = 3) -> None:
    room.put(pos, f"minecraft:candle[candles={count},lit=true]")


def coffin(room: Room, head: Pos, feet: str, length: int = 3) -> None:
    """A stone coffin one block wide from its ``head`` on towards ``feet``, the head end under a raised stone."""
    dx, dz = DIRECTIONS[feet]
    x, y, z = head
    room.put(head, "minecraft:chiseled_tuff_bricks")
    room.put((x, y + 1, z), f"minecraft:polished_tuff_stairs[facing={OPPOSITE[feet]},half=bottom]")
    for along in range(1, length):
        room.put((x + dx * along, y, z + dz * along), "minecraft:polished_tuff")


def crystal(room: Room, foot: Pos, height: int = 3) -> None:
    """One of the crystals that steered the light from hall to hall, dull now."""
    x, y, z = foot
    room.fill(box(foot, (x, y + height - 3, z)), "minecraft:calcite")
    room.put((x, y + height - 2, z), "minecraft:white_stained_glass")
    room.put((x, y + height - 1, z), "minecraft:white_stained_glass_pane")


def shard(room: Room, foot: Pos) -> None:
    """A small one at the foot of a crystal."""
    x, y, z = foot
    room.put(foot, "minecraft:calcite")
    room.put((x, y + 1, z), "minecraft:white_stained_glass_pane")


def openwork(room: Room, cells: set[Pos]) -> None:
    """Openings in a screen: the look's ``bars`` are stone here, and stone from pier to pier would be a wall."""
    room.carve(cells)
