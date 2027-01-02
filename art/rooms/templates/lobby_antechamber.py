"""A room to wait in: benches along the walls, and in the middle of the floor a lid that somebody sealed.

Three ways meet here, and everybody who takes one walks over the lid or round it. The fourth wall has a wide niche with a
seat on either side of a place of honour. The wall over the south doorway is bare up to the vault, for a dungeon to write
on.
"""

from __future__ import annotations

import itertools

from realmforge_tools.rooms.kit import (
    QUARTZ,
    Look,
    Room,
    box,
    hanging_lantern,
    load,
    niche,
    path,
    preview,
    ring,
    tiles,
)

WAYS = load("templates/_ways")
NAME = "lobby_antechamber"
SIZE = (15, 9, 17)
FLOOR = WAYS.FLOOR
MIDDLE = 7
CROSS = 8
"""The row of the west and east doorways."""
RIBS = (5, 11)
SOUTH_WALL = 15
"""The layer of the wall one sees over the south doorway."""


def template(look: Look, name: str = NAME) -> Room:
    room = Room(name, SIZE, look=look)
    room.carve(box((1, FLOOR, 2), (13, 7, 14)) | box((5, FLOOR, SOUTH_WALL), (9, 4, SOUTH_WALL)))
    niche(room, (MIDDLE, FLOOR, 1), "north", 5, 4, 1, look.trim)
    WAYS.courses(room, look)
    for x in (0, 14):
        room.fill(box((x, 5, 2), (x, 5, 14)), look.wall_trim)
        for z in RIBS:
            room.fill(box((x, FLOOR, z), (x, 5, z)), look.pillar.full)
    for x in (4, 10):
        room.fill(box((x, FLOOR, 1), (x, 4, 1)) | box((x, FLOOR, 15), (x, 4, 15)), look.pillar.full)
    WAYS.tunnel(room, look, box((1, 4, 2), (13, 7, 14)), 7.5, 4.9, 6.5, 2.9, RIBS)
    room.skin("ceiling", look.ceiling)
    floor(room, look)
    benches(room, look)
    WAYS.doorways(room, look, {"west": FLOOR, "east": FLOOR, "south": FLOOR})
    for x, z in itertools.product((3, 11), (5, 12)):
        hanging_lantern(room, (x, 4, z), look.lantern, look.chain)
    for z in (4, 12):
        hanging_lantern(room, (MIDDLE, 5, z), look.lantern, look.chain)
    for x, z in itertools.product((1, 13), (2, 14)):
        side = ("north" if z < CROSS else "south") + ("west" if x < MIDDLE else "east")
        room.spot(side, "prop", (x, FLOOR + 1, z), "east" if x < MIDDLE else "west")
    room.spot("niche", "chest", (MIDDLE, FLOOR, 1), "south")
    room.spot("north_wall", "barrel", (10, FLOOR, 2), "south")
    cameras(room)
    room.cut = 5
    return room


def benches(room: Room, look: Look) -> None:
    """In each corner a low table, and from it a bench along both walls; two seats in the niche."""
    for x, z in itertools.product((1, 13), (2, 14)):
        room.put((x, FLOOR, z), look.trim.full)
    for x, side in ((1, "west"), (13, "east")):
        for z in (3, 13):
            room.put((x, FLOOR, z), look.trim.stair(side))
    for x in (2, 3, 4, 11, 12):
        room.put((x, FLOOR, 2), look.trim.stair("north"))
    for x in (2, 12):
        room.put((x, FLOOR, 14), look.trim.stair("south"))
    for x in (5, 9):
        room.put((x, FLOOR, 1), look.trim.stair("north"))


def floor(room: Room, look: Look) -> None:
    field = tiles(["ffs", "fsf", "sff"], {"f": look.floor, "s": look.floor_alt})
    ways = path([(0, CROSS), (4, CROSS), (MIDDLE, 12), (MIDDLE, 16)], 2.2)
    ways = ways | path([(14, CROSS), (10, CROSS), (MIDDLE, 12)], 2.2)
    room.skin("floor", look.walked(field, ways * 0.6), touched=True)
    for z in RIBS:
        room.fill(box((1, 0, z), (13, 0, z)), look.floor_border)
    room.fill(ring((5, 0, 5), (9, 0, 11)), look.floor_border)
    room.fill(box((6, 0, 6), (8, 0, 10)), look.accent)


def cameras(room: Room) -> None:
    eye = FLOOR + WAYS.EYE
    room.camera("stem", (7.5, eye, 15.6), (7.5, 2.4, 1.0))
    room.camera("lid", (10.6, eye, 12.4), (6.0, 0.6, 7.0))
    room.camera("over-the-door", (7.5, eye, 4.0), (7.5, 4.4, 15.0))
    room.camera("benches", (7.0, eye, 7.0), (1.4, 1.8, 1.8))


def build() -> Room:
    return preview(template(QUARTZ))
