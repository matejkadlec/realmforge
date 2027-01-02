"""A blind corner lined with shelves: two tiers of them run round the outside of the turn, from one doorway to the other.

Whoever comes in sees the shelves first and the way out last, behind a square pier with a light in its edge. Where the two
runs of shelves meet, in the corner everybody walks towards, something may stand before them.
"""

from __future__ import annotations

from realmforge_tools.rooms.kit import (
    QUARTZ,
    Look,
    Room,
    box,
    hanging_lantern,
    load,
    path,
    preview,
    tiles,
)

WAYS = load("templates/_ways")
NAME = "bend_ossuary"
SIZE = (11, 7, 11)
FLOOR = WAYS.FLOOR
PIER = box((8, FLOOR, 8), (9, 5, 9))
LAMP = (8, FLOOR + 2, 8)
"""The hole in the pier's edge where a lantern stands."""
UPRIGHTS = (1, 4, 7)
"""Where the posts of the shelves stand, by z along the west wall and by x along the north one."""
TIERS = (FLOOR, FLOOR + 2)
"""The heights of the boards."""
SHELVES = tuple(
    (x, tier + 1, z)
    for tier in TIERS
    for x, z in ((1, 6), (1, 5), (1, 3), (1, 2), (2, 1), (3, 1), (5, 1), (6, 1))
)
"""The places on the boards, from the south doorway to the east one, the lower tier first."""


def template(look: Look, name: str = NAME) -> Room:
    room = Room(name, SIZE, look=look)
    room.carve(box((1, FLOOR, 1), (9, 5, 9)) - PIER)
    WAYS.courses(room, look, (5,))
    room.fill(PIER, look.pillar.full)
    room.fill({c for c in PIER if c[1] == FLOOR}, look.trim.full)
    WAYS.groin(room, look, box((1, 4, 1), (9, 5, 9)), (5.5, 5.5), 4.5, 4.0, 1.9)
    room.skin("ceiling", look.ceiling)
    floor(room, look)
    shelves(room, look)
    room.put(LAMP, look.standing_lantern)
    WAYS.doorways(room, look, {"south": FLOOR, "east": FLOOR})
    for at in ((5, 4, 5), (3, 4, 3), (4, 4, 8), (8, 4, 4)):
        hanging_lantern(room, at, look.lantern, look.chain)
    room.spot("west_shelf", "prop", (1, FLOOR + 1, 5), "east")
    room.spot("corner_shelf", "prop", (1, FLOOR + 1, 3), "east")
    room.spot("north_shelf", "prop", (5, FLOOR + 1, 1), "south")
    room.spot("corner", "chest", (2, FLOOR, 2), "south")
    cameras(room)
    room.cut = 4
    return room


def shelves(room: Room, look: Look) -> None:
    for at in UPRIGHTS:
        for x, z in ((1, at), (at, 1)):
            room.put((x, FLOOR, z), look.trim.full)
            room.fill(box((x, FLOOR + 1, z), (x, 4, z)), look.pillar.full)
    WAYS.shelf(room, look, [(x, y - 1, z) for x, y, z in SHELVES])


def floor(room: Room, look: Look) -> None:
    field = tiles(["ff", "fs"], {"f": look.floor, "s": look.floor_alt})
    way = path([(5, 10), (5, 7), (7, 5), (10, 5)], 2.0) * 0.65
    room.skin("floor", look.walked(field, way), touched=True)
    room.fill(box((2, 0, 2), (2, 0, 8)) | box((2, 0, 2), (8, 0, 2)), look.floor_border)


def cameras(room: Room) -> None:
    eye = FLOOR + WAYS.EYE
    room.camera("turn", (5.5, eye, 9.6), (3.2, 2.4, 1.0))
    room.camera("corner", (6.6, eye, 6.6), (1.2, 2.4, 1.2))
    room.camera("other-way", (9.6, eye, 5.5), (1.0, 2.4, 3.6))
    room.camera("pier", (3.0, eye, 3.0), (9.0, 2.6, 9.0))


def build() -> Room:
    return preview(template(QUARTZ))
