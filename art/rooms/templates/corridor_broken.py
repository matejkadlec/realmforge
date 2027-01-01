"""A passage whose vault came down: the way that is left winds round the fall.

Seven blocks wide at its ends, three in the middle, and crooked: the great heap lies against the east wall, a small one
against the west wall behind it, so nobody sees or shoots straight through. Over the fall the vault is open to the raw
ground, and one of its beams lies across from the heap to the wall, just over the heads of those who pass.
"""

from __future__ import annotations

from realmforge_tools.rooms.kit import (
    QUARTZ,
    Look,
    Room,
    box,
    hanging_lantern,
    laid,
    load,
    path,
    preview,
    tiles,
)

WAYS = load("templates/_ways")
NAME = "corridor_broken"
SIZE = (9, 8, 15)
FLOOR = WAYS.FLOOR
RIBS = (2, 12)
"""The two that still stand."""
FALL = (6.4, 6.6)


def template(look: Look, name: str = NAME) -> Room:
    room = Room(name, SIZE, look=look)
    space = box((1, FLOOR, 1), (7, 6, 13))
    room.carve(space)
    WAYS.courses(room, look, (4,))
    for x in (0, 8):
        for z in RIBS:
            room.fill(box((x, FLOOR, z), (x, 4, z)), look.pillar.full)
    WAYS.tunnel(room, look, box((1, 3, 1), (7, 6, 13)), 4.5, 3.9, 3.5, 2.7, RIBS)
    room.fill(box((1, 7, 1), (7, 7, 13)), look.ceiling)
    WAYS.torn(room, look, box((1, 4, 3), (7, 6, 10)), (5.2, 5.6, 6.6), 3.5, 5)
    floor(room, look)
    WAYS.doorways(room, look, {"north": FLOOR, "south": FLOOR})
    WAYS.heap(room, look, FALL, 4.1, 1.15, 21)
    WAYS.heap(room, look, (0.8, 10.4), 1.9, 0.75, 4)
    beam(room, look)
    for x, y, z in ((4, 5, 3), (4, 5, 11), (2, 4, 6)):
        hanging_lantern(room, (x, y, z), look.lantern, look.chain)
    room.spot("west_wall", "prop", (1, FLOOR, 4), "east")
    room.spot("before_the_fall", "prop", (7, FLOOR, 3), "west")
    room.spot("east_end", "prop", (7, FLOOR, 11), "west")
    cameras(room)
    room.cut = 5
    return room


def floor(room: Room, look: Look) -> None:
    field = tiles(["fsf", "sfs"], {"f": look.floor, "s": look.floor_alt})
    way = path([(4, 0), (3, 3), (2, 6), (4, 10), (4, 14)], 2.2) * 0.7
    room.skin("floor", look.walked(field, way), touched=True)
    for x in (1, 7):
        room.fill(box((x, 0, 1), (x, 0, 13)), look.floor_border)


def beam(room: Room, look: Look) -> None:
    """From the top of the heap into the west wall, and the piece that broke off it."""
    for x in range(1, 8):
        room.put((x, 4, 7), laid(look.ribs.full, "x"))
    for x, z in ((3, 9), (4, 9)):
        if room.open((x, FLOOR, z)):
            room.put((x, FLOOR, z), look.ribs.slabs())


def cameras(room: Room) -> None:
    eye = FLOOR + WAYS.EYE
    room.camera("along", (4.5, eye, 1.2), (3.5, eye, 13.0))
    room.camera("fall", (2.2, eye, 3.2), (6.0, 3.6, 7.5))
    room.camera("back", (5.0, eye, 13.0), (3.4, 2.6, 4.0))


def build() -> Room:
    return preview(template(QUARTZ))
