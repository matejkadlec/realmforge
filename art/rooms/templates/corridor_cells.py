"""A passage between two rows of cells: it says "gaol" before the first fight.

The way runs five wide between the bars, so a corridor keeps its breadth here too, and the cells lie two deep behind
them. Most are shut and hold only what was left in them. Two stand open, far apart and on opposite sides: pockets off the
line of sight, and the only cells worth walking into. Where there is room for a third pair, one cell was walled up.
"""

from __future__ import annotations

from realmforge_tools.rooms.kit import QUARTZ, Look, Room, box, hanging_lantern, load, path, preview, tiles
from realmforge_tools.rooms.structure import Pos

WAYS = load("templates/_ways")
NAME = "corridor_cells"
WIDTH, HEIGHT = 13, 7
FLOOR = WAYS.FLOOR
MIDDLE = 6
CELL = 4
"""From one pier between two cells to the next."""
SIDES = ("west", "east")


def count(length: int) -> int:
    """How many cells a side has in a passage of ``length`` blocks."""
    return (length - 3) // CELL


def first(length: int, index: int) -> int:
    """The northernmost row of a side's cell number ``index``; it is three rows long."""
    return (length - 1 - CELL * count(length)) // 2 + CELL * index + 1


def opened(length: int) -> dict[str, int]:
    """The cell of each side whose door stands open."""
    return {"west": 0, "east": count(length) - 1}


def walled(length: int) -> tuple[str, int] | None:
    return ("west", count(length) - 1) if count(length) > 2 else None


def shut(length: int) -> list[Pos]:
    """The middle of every shut cell, against its back wall: nobody gets in, so a dungeon puts only scenery there."""
    return [
        (1 if side == "west" else 11, FLOOR, first(length, index) + 1)
        for side in SIDES
        for index in range(count(length))
        if opened(length)[side] != index and walled(length) != (side, index)
    ]


def template(look: Look, name: str = NAME, length: int = 17) -> Room:
    """``length``: 11, 13, 15, ..., odd for the doorways' sake; every 4 blocks make room for another pair of cells."""
    if length < 11 or length % 2 == 0:
        raise ValueError(f"{name}: a passage of cells is 11, 13, 15, ... blocks long, not {length}")
    room = Room(name, (WIDTH, HEIGHT, length), look=look)
    last = length - 1
    piers = [first(length, index) - 1 for index in range(count(length) + 1)]
    room.carve(box((4, FLOOR, 1), (8, 5, last - 1)))
    for side in SIDES:
        for index in range(count(length)):
            if walled(length) != (side, index):
                north = first(length, index)
                near, far = (1, 3) if side == "west" else (9, 11)
                room.carve(box((near, FLOOR, north), (far, 3, north + 2)))
    WAYS.courses(room, look, (4,))
    for x in (3, 9):
        for z in piers:
            room.fill(box((x, FLOOR, z), (x, 4, z)), look.pillar.full)
    WAYS.tunnel(room, look, box((4, 3, 1), (8, 5, last - 1)), 6.5, 3.6, 2.5, 2.3, piers)
    room.fill(box((4, 6, 1), (8, 6, last - 1)), look.ceiling)
    floor(room, look, piers, last)
    for side in SIDES:
        for index in range(count(length)):
            front(room, look, side, first(length, index), index == opened(length)[side], length, index)
    WAYS.doorways(room, look, {"north": FLOOR, "south": FLOOR})
    for index in range(count(length)):
        hanging_lantern(room, (MIDDLE, 4, first(length, index) + 1), look.lantern, look.chain)
    spots(room, length, piers)
    cameras(room, length)
    room.cut = 4
    return room


def front(room: Room, look: Look, side: str, north: int, is_open: bool, length: int, index: int) -> None:
    """Bars from pier to pier. An open cell keeps one row of them, and its door stands against the wall inside."""
    if walled(length) == (side, index):
        return
    x, inside = (3, 2) if side == "west" else (9, 10)
    if not is_open:
        room.fill(box((x, FLOOR, north), (x, 3, north + 2)), look.bars)
        return
    hinge = north + 2 if side == "west" else north
    room.fill(
        box((x, FLOOR, hinge), (x, 3, hinge)) | box((inside, FLOOR, hinge), (inside, 3, hinge)), look.bars
    )


def floor(room: Room, look: Look, piers: list[int], last: int) -> None:
    field = tiles(["fsf", "sfs"], {"f": look.floor, "s": look.floor_alt}, (2, 1))
    worn = path([(MIDDLE, 0), (MIDDLE, last)], 1.9) * 0.6
    room.skin("floor", look.floor_alt, touched=True)
    room.fill(box((4, 0, 0), (8, 0, last)), look.walked(field, worn))
    for z in piers:
        room.fill(box((4, 0, z), (8, 0, z)), look.floor_border)
    for x in (3, 9):
        room.fill([(x, 0, z) for z in range(1, last) if room.open((x, FLOOR, z))], look.floor_border)
        room.fill(
            [(x, 0, z) for z in range(1, last) if room[x, FLOOR, z].name == look.bars], look.floor_border
        )


def spots(room: Room, length: int, piers: list[int]) -> None:
    west, east = first(length, 0), first(length, count(length) - 1)
    room.spot("west_cell", "barrel", (1, FLOOR, west), "east")
    room.spot("west_cell_back", "prop", (1, FLOOR, west + 2), "east")
    room.spot("east_cell_back", "prop", (11, FLOOR, east), "west")
    room.spot("west_pier", "prop", (4, FLOOR, piers[1]), "east")
    room.spot("east_pier", "prop", (8, FLOOR, piers[-2]), "west")


def cameras(room: Room, length: int) -> None:
    eye = FLOOR + WAYS.EYE
    west, east = first(length, 0), first(length, count(length) - 1)
    room.camera("along", (6.5, eye, 1.0), (6.0, 2.4, length - 1))
    room.camera("open-cell", (7.6, eye, west + 1.0), (1.0, 1.8, west + 1.4))
    room.camera("in-a-cell", (1.6, eye, west + 1.3), (9.5, 2.2, west + 3.0))
    room.camera(
        "shut-cells", (4.6, eye, east - 1.5), (11.0, 1.9, east - 3.0 if count(length) > 2 else east + 1.5)
    )


def build() -> Room:
    return preview(template(QUARTZ))
