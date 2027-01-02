"""What lies about in the catacombs, for the rooms that share it: what the Gatewrights left with their dead (RLM-750,
``art/rooms/undervault/treasure_treasury.py``)."""

from __future__ import annotations

from realmforge_tools.rooms.block_states import DIRECTIONS, OPPOSITE
from realmforge_tools.rooms.kit import Room, box, load
from realmforge_tools.rooms.set_pieces import transform, transform_state
from realmforge_tools.rooms.structure import BlockState, Pos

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


def standing_coffin(room: Room, foot: Pos) -> None:
    """A stone coffin set upright against a wall, two and a half blocks high, its head end up."""
    x, y, z = foot
    room.put(foot, "minecraft:polished_tuff")
    room.put((x, y + 1, z), "minecraft:chiseled_tuff_bricks")
    room.put((x, y + 2, z), "minecraft:polished_tuff_slab[type=bottom]")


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


STONE = "minecraft:stone_bricks"
STAIRS = "minecraft:stone_brick_stairs"
BOOTS = "minecraft:polished_andesite_stairs[facing=north,half=bottom]"
HOOD = f"{STAIRS}[facing=north,half=bottom]"
SIGNET = "minecraft:ochre_froglight"
NOSE = "minecraft:stone_button[face=wall,facing=south,powered=false]"
FACE = "minecraft:iron_trapdoor[facing=south,half=bottom,open=true,powered=false,waterlogged=false]"
"""The small figure's face: a trapdoor that stands upright before the head, its four holes like a helmet's. Nothing with
a redstone signal may stand beside it, or it folds down."""
SPARK = "minecraft:amethyst_cluster[facing=up,waterlogged=false]"
TURNS = {"south": 0, "west": 1, "north": 2, "east": 3}
"""Clockwise turns from the way the founder is written down, facing south."""


def founder(room: Room, foot: Pos, facing: str, height: int) -> None:
    """The founder, a Gatewright with a signet raised to the light: 5 blocks high, or the 8 of the treasury's apse.

    ``foot`` is the cell the figure stands on, under its back; it is three wide, one more block deep towards
    ``facing`` and, with its face, two. Where nothing stands behind it, a mantle closes the back. Nothing near it may
    show cells, bars or cages; the small one's face is the one exception, Matěj's own (``docs/lore/practices.md``,
    RLM-1051).
    """
    figure, shoulders = {5: (_founder_small(), 2), 8: (_founder_tall(), 5)}[height]
    mantle = _mantle(shoulders)
    x, y, z = foot
    for (across, up, front), state in (*figure.items(), *mantle.items()):
        dx, dz = transform(across, front, TURNS[facing], False)
        pos = (x + dx, y + up, z + dz)
        if (across, up, front) in figure or room.open(pos):
            room.put(pos, str(transform_state(BlockState.parse(state), TURNS[facing], False)))


def _founder_tall() -> dict[Pos, str]:
    """The figure of ``apse()`` in the treasury (RLM-750) stone for stone, which stands against a wall there."""
    figure = {(x, 0, z): "minecraft:chiseled_deepslate" for x in (-1, 0, 1) for z in (0, 1)}
    figure |= {(x, y, 0): STONE for x in (-1, 0, 1) for y in range(1, 6)}
    figure |= {(0, y, 1): STONE for y in range(2, 6)}
    for x, inward in ((-1, "east"), (1, "west")):
        figure[x, 1, 1] = BOOTS
        figure[x, 2, 1] = f"{STAIRS}[facing={inward},half=bottom]"
        figure[x, 4, 1] = f"{STAIRS}[facing={inward},half=top]"
    figure |= {
        (0, 4, 1): "minecraft:chiseled_stone_bricks",
        (-1, 5, 1): f"{STAIRS}[facing=east,half=bottom]",
        (1, 5, 1): STONE,
        (0, 6, 0): STONE,
        (0, 6, 1): "minecraft:smooth_stone",
        (0, 7, 1): HOOD,
        (1, 6, 1): "minecraft:stone_brick_wall",
        (1, 7, 1): SIGNET,
        (0, 6, 2): NOSE,
    }
    return figure


def _founder_small() -> dict[Pos, str]:
    """The same figure five high, for a plinth: boots, robe, chest, head, hood, and Matěj's face and signet of RLM-1051:
    he holds the light out before his shoulder, on half a block, and a crystal grows from it."""
    figure = {(x, y, 0): STONE for x in (-1, 0, 1) for y in range(3)}
    for x, inward in ((-1, "east"), (1, "west")):
        figure[x, 0, 1] = BOOTS
        figure[x, 1, 1] = f"{STAIRS}[facing={inward},half=top]"
    figure |= {
        (0, 1, 1): STONE,
        (0, 2, 1): "minecraft:chiseled_stone_bricks",
        (-1, 2, 1): f"{STAIRS}[facing=east,half=bottom]",
        (1, 2, 1): STONE,
        (0, 3, 0): STONE,
        (0, 3, 1): "minecraft:smooth_stone",
        (0, 4, 1): HOOD,
        (0, 3, 2): FACE,
        (1, 2, 2): "minecraft:stone_brick_slab[type=top]",
        (1, 3, 2): SIGNET,
        (1, 4, 2): SPARK,
    }
    return figure


def _mantle(shoulders: int) -> dict[Pos, str]:
    """What falls from the shoulders down the back, wider towards the floor, and the back of the hood."""
    slope = f"{STAIRS}[facing=south,half=bottom]"
    hem = shoulders // 2 - 1
    mantle = {(0, y, -1): STONE for y in range(shoulders)}
    mantle |= {(0, shoulders, -1): slope, (0, shoulders + 2, 0): slope}
    for x in (-1, 1):
        mantle |= {(x, y, -1): STONE for y in range(hem)}
        mantle[x, hem, -1] = slope
    return mantle
