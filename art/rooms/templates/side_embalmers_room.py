"""A work room: a long table in the middle, a second one along the wall, and shelves let into the walls.

The one room of a dungeon that was made for the hands and not for the eyes. No vault with a show of ribs: straight beams
from wall to wall, each with a light just over the work. The way from one doorway to the other bends round the long
table, and the far side of it is where one is not seen from either.
"""

from __future__ import annotations

from realmforge_tools.rooms.kit import (
    QUARTZ,
    Look,
    Room,
    box,
    checker,
    hanging_lantern,
    load,
    path,
    preview,
)

WAYS = load("templates/_ways")
NAME = "side_embalmers_room"
SIZE = (13, 8, 15)
FLOOR = WAYS.FLOOR
BEAMS = (3, 7, 11)
NICHES = (4, 10)
"""The middle rows of the shelf niches in the west wall."""
BOARD = FLOOR + 2
"""The height of the board in a niche: things stand under it and on it."""
TABLE = box((5, FLOOR, 6), (6, FLOOR, 10))
WALL_TABLE = box((4, FLOOR, 2), (9, FLOOR, 2))


def template(look: Look, name: str = NAME) -> Room:
    room = Room(name, SIZE, look=look)
    room.carve(box((2, FLOOR, 2), (11, 6, 13)) | box((5, BOARD - 1, 1), (8, BOARD + 1, 1)))
    for z in NICHES:
        room.carve(box((1, BOARD - 1, z - 1), (1, BOARD + 1, z + 1)))
    WAYS.courses(room, look)
    floor(room, look)
    frames(room, look)
    ceiling(room, look)
    WAYS.shelf(room, look, TABLE | WALL_TABLE)
    for at in ((5, 6), (6, 6), (5, 10), (6, 10), (4, 2), (9, 2)):
        room.put((at[0], FLOOR, at[1]), look.trim.full)
    WAYS.doorways(room, look, {"south": FLOOR, "east": FLOOR})
    for x, z in ((4, 3), (9, 3), (3, 7), (8, 7), (4, 11), (9, 11)):
        hanging_lantern(room, (x, 4, z), look.lantern, look.chain)
    spots(room)
    cameras(room)
    room.cut = 4
    return room


def frames(room: Room, look: Look) -> None:
    """The niches: a post on either side, a lintel over them and a board across. Between the posts the
    lintel is cut back from below, so the lid of a chest on the board opens."""
    for z in NICHES:
        for side in (z - 2, z + 2):
            room.fill(box((1, FLOOR, side), (1, BOARD + 1, side)), look.pillar.full)
        room.fill(box((1, BOARD + 2, z - 2), (1, BOARD + 2, z + 2)), look.wall_trim)
        room.fill(box((1, BOARD + 2, z - 1), (1, BOARD + 2, z + 1)), look.trim.stair("west", "top"))
        room.fill(box((1, BOARD - 2, z - 1), (1, BOARD - 2, z + 1)), look.trim.full)
        WAYS.shelf(room, look, box((1, BOARD, z - 1), (1, BOARD, z + 1)))
    for x in (4, 9):
        room.fill(box((x, FLOOR, 1), (x, BOARD + 1, 1)), look.pillar.full)
    room.fill(box((4, BOARD + 2, 1), (9, BOARD + 2, 1)), look.wall_trim)
    room.fill(box((5, BOARD + 2, 1), (8, BOARD + 2, 1)), look.trim.stair("north", "top"))
    room.fill(box((5, BOARD - 2, 1), (8, BOARD - 2, 1)), look.trim.full)
    WAYS.shelf(room, look, box((5, BOARD, 1), (8, BOARD, 1)))


def ceiling(room: Room, look: Look) -> None:
    """A flat curve of a vault, and the beams under it, each on two brackets."""
    WAYS.tunnel(room, look, box((2, 5, 2), (11, 6, 13)), 7.0, 5.2, 5.0, 1.6)
    room.skin("ceiling", look.ceiling)
    beam = look.ribs.laid("x")
    for z in BEAMS:
        room.fill(box((2, 5, z), (11, 5, z)), beam.full)
        for x, side in ((2, "west"), (11, "east")):
            room.put((x, 4, z), beam.stair(side, "top"))


def floor(room: Room, look: Look) -> None:
    way = path([(6, 14), (8, 11), (9, 8), (12, 7)], 2.2) | path([(3, 4), (3, 10), (6, 13)], 1.6)
    room.skin("floor", look.walked(checker(look.floor, look.floor_alt, 2), way * 0.6), touched=True)
    room.fill(box((4, 0, 5), (7, 0, 11)), look.floor_border)


def spots(room: Room) -> None:
    room.spot("southeast", "chest", (11, FLOOR, 12), "west")
    room.spot("northeast", "chest", (11, FLOOR, 2), "west")
    room.spot("west_wall", "barrel", (2, FLOOR, 7), "east")
    room.spot("northwest", "barrel", (2, FLOOR, 2), "south")
    room.spot("north_niche", "prop", (1, BOARD - 1, 4), "east")
    room.spot("south_niche", "prop", (1, BOARD - 1, 10), "east")
    room.spot("table", "prop", (5, FLOOR + 1, 7), "west")
    room.spot("wall_table", "prop", (5, FLOOR + 1, 2), "south")
    room.spot("behind_the_table", "spawner", (4, FLOOR, 7))
    room.spot("north", "spawner", (5, FLOOR, 4))


def cameras(room: Room) -> None:
    eye = FLOOR + WAYS.EYE
    room.camera("work", (8.0, eye, 12.6), (4.4, 1.8, 3.0))
    room.camera("other-way", (11.6, eye, 7.5), (2.0, 2.2, 6.0))
    room.camera("niches", (4.4, eye, 12.2), (1.0, 2.6, 5.0))
    room.camera("wall-table", (7.4, eye, 5.6), (6.4, 2.2, 1.0))


def build() -> Room:
    return preview(template(QUARTZ))
