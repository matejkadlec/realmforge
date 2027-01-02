"""A small crypt: two tomb bays in each long wall, and between two of them, opposite a bare wall, a place of honour.

The hall is narrow and the bays are deep, so it is wider than it looks from either doorway: one passes the first pair
before one sees what lies in them. The place of honour is a step up under the highest arch of the room.
"""

from __future__ import annotations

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
    tiles,
)

WAYS = load("templates/_ways")
NAME = "side_family_crypt"
SIZE = (13, 8, 15)
FLOOR = WAYS.FLOOR
MIDDLE = 6
BAYS = (3, 11)
"""The middle rows of the bays in both walls."""
HONOUR = 7
STEP = FLOOR + 1
"""A player's feet in the place of honour."""
PIERS = (1, 5, 9, 13)


def template(look: Look, name: str = NAME) -> Room:
    room = Room(name, SIZE, look=look)
    room.carve(box((3, FLOOR, 1), (9, 6, 13)))
    for z in BAYS:
        niche(room, (2, FLOOR, z), "west", 3, 4, 2, look.trim)
        niche(room, (10, FLOOR, z), "east", 3, 4, 2, look.trim)
    niche(room, (10, STEP, HONOUR), "east", 3, 4, 2, look.trim)
    WAYS.courses(room, look)
    for x in (2, 10):
        for z in PIERS:
            room.put((x, FLOOR, z), look.trim.full)
            room.fill(box((x, STEP, z), (x, 4, z)), look.pillar.full)
    WAYS.tunnel(room, look, box((3, 4, 1), (9, 6, 13)), 6.5, 4.6, 3.5, 2.3, PIERS[1:3])
    room.skin("ceiling", look.ceiling)
    floor(room, look)
    for z in (6, 7, 8):
        room.put((9, FLOOR, z), look.trim.stair("east"))
    room.fill(box((10, FLOOR, 6), (11, FLOOR, 8)), look.trim.full)
    WAYS.doorways(room, look, {"north": FLOOR, "south": FLOOR})
    for z in (3, HONOUR, 11):
        hanging_lantern(room, (MIDDLE, 4, z), look.lantern, look.chain)
    spots(room)
    cameras(room)
    room.cut = 5
    return room


def floor(room: Room, look: Look) -> None:
    field = tiles(["fsf", "sfs"], {"f": look.floor, "s": look.floor_alt}, (4, 0))
    way = path([(MIDDLE, 0), (MIDDLE, 14)], 2.0) | path([(MIDDLE, HONOUR), (9, HONOUR)], 1.5)
    room.skin("floor", look.walked(field, way * 0.6), touched=True)
    for x in (3, 9):
        room.fill(box((x, 0, 1), (x, 0, 13)), look.floor_border)
    for z in PIERS[1:3]:
        room.fill(box((3, 0, z), (9, 0, z)), look.floor_border)


def spots(room: Room) -> None:
    for z, end in zip(BAYS, ("north", "south"), strict=True):
        room.spot(f"{end}west_bay", "prop", (1, FLOOR, z), "east")
        room.spot(f"{end}east_bay", "prop", (11, FLOOR, z), "west")
    room.spot("honour", "chest", (11, STEP, HONOUR), "west")
    room.spot("before_the_bay", "chest", (2, FLOOR, 10), "east")
    room.spot("east_bay_side", "barrel", (10, FLOOR, 4), "west")
    room.spot("bare_wall", "spawner", (4, FLOOR, HONOUR))
    room.spot("before_the_step", "spawner", (7, FLOOR, HONOUR))


def cameras(room: Room) -> None:
    eye = FLOOR + WAYS.EYE
    room.camera("honour", (3.6, eye, 7.5), (11.5, 3.0, 7.5))
    room.camera("bays", (8.6, eye, 6.0), (1.0, 2.0, 11.0))
    room.camera("bare-wall", (8.8, eye, 7.5), (2.0, 2.8, 7.5))
    room.camera("along", (6.5, eye, 13.4), (6.5, 2.8, 1.0))


def build() -> Room:
    return preview(template(QUARTZ))
