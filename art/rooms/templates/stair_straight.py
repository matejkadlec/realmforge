"""A straight stair in two flights, five wide, six blocks up from one doorway to the other.

Halfway lies a landing deep enough to stand and fight on. The vault climbs in three steps with the floor, so each
stretch is as high as a corridor and ends at an arch: from below one sees the next arch, not the top.
"""

from __future__ import annotations

from realmforge_tools.rooms.kit import QUARTZ, Look, Room, box, hanging_lantern, load, path, preview, tiles

WAYS = load("templates/_ways")
NAME = "stair_straight"
SIZE = (9, 13, 19)
FLOOR = WAYS.FLOOR
MIDDLE = 4
RISE = 3
"""The steps of one flight."""
STRETCHES = ((1, 15, 17, 6), (4, 8, 14, 6), (7, 1, 7, 5))
"""The height of each stretch's floor, its rows and how many blocks high it is in the middle, from below: the flight up to a floor lies under that floor's vault."""
FLIGHTS = (14, 7)
"""The rows the two flights start in."""


def template(look: Look, name: str = NAME) -> Room:
    room = Room(name, SIZE, look=look)
    for feet, north, south, high in STRETCHES:
        room.carve(box((1, feet, north), (7, feet + high - 1, south)))
    for start, feet in zip(FLIGHTS, (1, 4), strict=True):
        for i in range(RISE):
            room.carve(box((1, feet + i, start - i), (7, feet + RISE, start - i)))
    WAYS.courses(room, look)
    for stretch in STRETCHES:
        vault(room, look, *stretch)
    floor(room, look)
    for start, feet in zip(FLIGHTS, (1, 4), strict=True):
        WAYS.flight(room, look, (MIDDLE, feet, start), "north", RISE, range(2, 7))
        WAYS.stringers(room, look, (MIDDLE, feet, start), "north", RISE, (1, 7))
    WAYS.doorways(room, look, {"south": 1, "north": 7})
    for (feet, _, _, high), z in zip(STRETCHES, (16, 10, 3), strict=True):
        hanging_lantern(room, (MIDDLE, feet + high - 2, z), look.lantern, look.chain)
    room.spot("landing_west", "prop", (1, 4, 10), "east")
    room.spot("landing_east", "prop", (7, 4, 9), "west")
    cameras(room)
    room.cut = 10
    return room


def vault(room: Room, look: Look, feet: int, north: int, south: int, high: int) -> None:
    """A tunnel over one stretch; the rib at its lower end stands in the wall that closes the step in the vault."""
    crown = feet + high - 1
    for x in (0, 8):
        room.fill(box((x, crown - 1, north), (x, crown - 1, south)), look.wall_trim)
        room.fill(box((x, feet, south), (x, crown - 1, south)), look.pillar.full)
    cells = box((1, crown - 2, north), (7, crown, south))
    WAYS.tunnel(room, look, cells, 4.5, crown - 1.3, 3.5, 2.2, (north, south))
    room.fill(box((1, crown + 1, north), (7, crown + 1, south)), look.ceiling, "rock")


def floor(room: Room, look: Look) -> None:
    field = tiles(["fsf", "sfs"], {"f": look.floor, "s": look.floor_alt}, (0, 0))
    worn = path([(MIDDLE, 0), (MIDDLE, 18)], 2.0) * 0.6
    room.skin("floor", look.walked(field, worn), touched=True)
    for feet, z in ((1, 15), (4, 11), (4, 8), (7, 4)):
        room.fill(box((1, feet - 1, z), (7, feet - 1, z)), look.floor_border)


def cameras(room: Room) -> None:
    room.camera("up", (4.5, 1 + WAYS.EYE, 17.0), (4.5, 6.0, 5.0))
    room.camera("landing", (2.4, 4 + WAYS.EYE, 11.4), (6.6, 6.0, 5.0))
    room.camera("down", (4.5, 7 + WAYS.EYE, 2.4), (4.5, 3.4, 14.0))


def build() -> Room:
    return preview(template(QUARTZ))
