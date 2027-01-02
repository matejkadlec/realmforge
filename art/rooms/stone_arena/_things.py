"""What stands and hangs in the stone arena, for the rooms that share it: the banners of the trial, stone weapons,
plain figures of those who stood here, and the marks they left. The founder is the catacombs' (``catacombs/_things``)."""

from __future__ import annotations

from realmforge_tools.formats import nbt
from realmforge_tools.rooms.block_states import CLOCKWISE, DIRECTIONS, OPPOSITE, is_full
from realmforge_tools.rooms.kit import Picture, Room, box, load
from realmforge_tools.rooms.structure import Pos

founder = load("catacombs/_things").founder

COLOUR = "red"
"""The banners' one colour, in every room of the dungeon."""
PATTERNS = (("circle", "yellow"), ("triangles_top", "black"), ("gradient", "black"))
"""The gold disc of a seal on the cloth, dark towards the top."""

SHAFT = "minecraft:stone_brick_wall"
HEAD = "minecraft:smooth_stone"
EDGE = "minecraft:smooth_stone_slab"
INLAY = "minecraft:polished_blackstone"
GOLD = "minecraft:ochre_froglight"

MARKS = {
    "hammer": ["kgk", "kkk", " k "],
    "shield": ["kkk", "kgk", " k "],
    "tower": ["k k", "kgk", "kkk"],
    "horns": ["k k", "kgk", " k "],
    "arrow": [" k ", "kgk", "k k"],
    "glass": ["kkk", " g ", "kkk"],
}


def banner(room: Room, pos: Pos, facing: str) -> None:
    """A banner on the wall behind ``pos``, its front towards ``facing``. The cloth hangs from ``pos`` into the cell
    below, and both must be free."""
    x, y, z = pos
    dx, dz = DIRECTIONS[OPPOSITE[facing]]
    if not (room.open(pos) and room.open((x, y - 1, z))) or not is_full(room[x + dx, y, z + dz].name):
        raise ValueError(
            f"{room.name}: no banner hangs at {pos}: it needs two free cells and a full block behind"
        )
    layers = tuple({"pattern": f"minecraft:{pattern}", "color": colour} for pattern, colour in PATTERNS)
    room.put(
        pos,
        f"minecraft:{COLOUR}_wall_banner[facing={facing}]",
        {"id": "minecraft:banner", "patterns": nbt.NbtList(nbt.TAG_COMPOUND, layers)},
    )


def mark(room: Room, name: str, wall: str, at: Pos) -> None:
    """A challenger's mark, three by three, set into a wall with a light in it: whoever passed the trial left one. ``at``
    is its top left block."""
    room.hang(Picture.drawn(MARKS[name], {"k": INLAY, "g": GOLD}), wall, at)


def weapon(room: Room, foot: Pos, kind: str, facing: str, height: int = 3) -> None:
    """A stone weapon that stands upright on its shaft, head up, ``height`` blocks in all, every one of them free: inside
    a wall nobody would see it."""
    x, y, z = foot
    taken = [cell for up in range(height) if not room.open(cell := (x, y + up, z))]
    if taken:
        raise ValueError(
            f"{room.name}: no {kind} stands at {foot}: {room[taken[0]]} is in its way at {taken[0]}"
        )
    for up in range(height - 1):
        room.put((x, y + up, z), SHAFT)
    head = {
        "hammer": HEAD,
        "axe": f"minecraft:stone_brick_stairs[facing={CLOCKWISE[facing]},half=top]",
        "mace": "minecraft:heavy_core",
    }[kind]
    room.put((x, y + height - 1, z), head)


def rack(room: Room, foot: Pos, facing: str, kinds: tuple[str | None, ...], height: int = 3) -> None:
    """Weapons side by side before a dark panel in the wall, from the left as one sees them, ``foot``
    under the middle one. None leaves a place empty: two shafts side by side would grow together."""
    fx, fz = DIRECTIONS[facing]
    dx, dz = DIRECTIONS[CLOCKWISE[OPPOSITE[facing]]]
    for i, kind in enumerate(kinds):
        along = i - len(kinds) // 2
        at = (foot[0] + dx * along, foot[1], foot[2] + dz * along)
        room.fill(box((at[0] - fx, at[1], at[2] - fz), (at[0] - fx, at[1] + height - 1, at[2] - fz)), INLAY)
        if kind is not None:
            weapon(room, at, kind, facing, height)


def figure(room: Room, foot: Pos, facing: str) -> None:
    """A plain stone figure two blocks high, seated: knees, a back, and a hooded head bent over them. Nobody knows the
    names."""
    x, y, z = foot
    room.put(foot, f"minecraft:stone_brick_stairs[facing={OPPOSITE[facing]},half=bottom]")
    room.put((x, y + 1, z), "minecraft:heavy_core")


def broken(room: Room, foot: Pos, facing: str) -> None:
    """What is left of a weapon: the stump of its shaft on a plinth, and its head on the floor in front."""
    x, y, z = foot
    dx, dz = DIRECTIONS[CLOCKWISE[facing]]
    room.put(foot, SHAFT)
    room.put((x + dx, y - 1, z + dz), f"{EDGE}[type=bottom]")
