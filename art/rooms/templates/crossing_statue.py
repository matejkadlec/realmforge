"""A crossing round a plinth: four ways meet, and what stands in the middle faces every one of them.

Nobody walks straight through: the way goes round the plinth, four blocks wide, along walls that are bare but for the
pilasters beside the doorways. One groin vault covers it all, low in the corners and so high over the middle that a
figure twice a man's height stands free under it.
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
    path,
    preview,
    ring,
    skirt,
    tiles,
)

WAYS = load("templates/_ways")
NAME = "crossing_statue"
SIZE = (17, 11, 17)
FLOOR = WAYS.FLOOR
MIDDLE = 8
TOP = FLOOR + 2
"""The cell above the plinth, with five more open ones over it."""
LINES = (5, 11)
"""The pilasters beside the doorways."""
SPRINGING = 5


def template(look: Look, name: str = NAME, figure: bool = True) -> Room:
    """``figure``: a plain column where a dungeon sets its statue, so the shape can be judged."""
    room = Room(name, SIZE, look=look)
    room.carve(box((1, FLOOR, 1), (15, 9, 15)))
    WAYS.courses(room, look, (SPRINGING,))
    WAYS.groin(room, look, box((1, SPRINGING, 1), (15, 9, 15)), (8.5, 8.5), 7.5, SPRINGING + 0.5, 4.5)
    room.skin("ceiling", look.ceiling)
    room.put((MIDDLE, 9, MIDDLE), look.accent)
    floor(room, look)
    pilasters(room, look)
    room.fill(box((7, FLOOR, 7), (9, FLOOR + 1, 9)), look.trim.full)
    skirt(room, (7, 7, 9, 9), FLOOR, look.trim)
    WAYS.doorways(room, look, dict.fromkeys(("north", "south", "west", "east"), FLOOR))
    for x, z in itertools.product((4, 12), (4, 12)):
        hanging_lantern(room, (x, 5, z), look.lantern, look.chain)
    room.spot("plinth", "prop", (MIDDLE, TOP, MIDDLE), "south")
    for x, z in itertools.product((2, 14), (2, 14)):
        side = ("north" if z < MIDDLE else "south") + ("west" if x < MIDDLE else "east")
        room.spot(side, "prop", (x, FLOOR, z), "south" if z < MIDDLE else "north")
    if figure:
        column(room, look)
    cameras(room)
    room.cut = 6
    return room


def column(room: Room, look: Look) -> None:
    room.fill(box((MIDDLE, TOP, MIDDLE), (MIDDLE, TOP + 4, MIDDLE)), look.pillar.full)


def pilasters(room: Room, look: Look) -> None:
    """Half a pier on each side of a doorway with a light on it, and one in each corner, where a rib comes down."""
    beside = [at for line in LINES for end in (1, 15) for at in ((line, end), (end, line))]
    for x, z in (*beside, *itertools.product((1, 15), (1, 15))):
        room.put((x, FLOOR, z), look.trim.full)
        room.fill(box((x, FLOOR + 1, z), (x, SPRINGING - 1, z)), look.pillar.full)
        room.put((x, SPRINGING, z), look.trim.full)
    for x, z in beside:
        room.put((x, SPRINGING + 1, z), look.standing_lantern)


def floor(room: Room, look: Look) -> None:
    field = tiles(["ff", "fs"], {"f": look.floor, "s": look.floor_alt})
    loop = path([(4, 4), (12, 4), (12, 12), (4, 12), (4, 4)], 1.9)
    for a, b in (((8, 0), (8, 4)), ((8, 16), (8, 12)), ((0, 8), (4, 8)), ((16, 8), (12, 8))):
        loop = loop | path([a, b], 2.2)
    room.skin("floor", look.walked(field, loop * 0.55), touched=True)
    room.fill(ring((1, 0, 1), (15, 0, 15)) | ring((5, 0, 5), (11, 0, 11)), look.floor_border)


def cameras(room: Room) -> None:
    eye = FLOOR + WAYS.EYE
    room.camera("arrival", (8.5, eye, 15.6), (8.5, 4.6, 8.0))
    room.camera("round", (3.4, eye, 13.0), (9.0, 4.6, 6.0))
    room.camera("corner", (6.0, eye, 5.0), (1.6, 2.6, 1.6))
    room.camera("figure-front", (6.6, 6.0, 13.6), (8.7, 5.2, 8.5))
    room.camera("figure-side", (14.0, 6.0, 8.0), (8.8, 5.2, 8.8))
    room.camera("figure-back", (10.8, 6.2, 3.2), (8.5, 5.0, 8.5))
    room.camera("vault", (3.2, eye, 3.2), (9.5, 7.4, 9.5))


def build() -> Room:
    room = preview(template(QUARTZ))
    column(room, QUARTZ)
    return room
