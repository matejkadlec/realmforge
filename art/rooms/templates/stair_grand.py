"""A great stair: seven blocks wide, six up, in three short flights with two landings between them.

Made to walk up side by side. Each landing is as wide as the hall, with bare walls at both ends, and the vault climbs
with the floor in low steps, so from the foot one sees the doorway at the top under four arches, one behind another.
"""

from __future__ import annotations

from realmforge_tools.rooms.kit import QUARTZ, Look, Room, box, hanging_lantern, load, path, preview, tiles

WAYS = load("templates/_ways")
NAME = "stair_grand"
SIZE = (13, 14, 23)
FLOOR = WAYS.FLOOR
MIDDLE = 6
RISE = 2
"""The steps of one flight."""
STRETCHES = ((1, 19, 21, 9), (3, 13, 18, 8), (5, 7, 12, 7), (7, 1, 6, 6))
"""From below, the height of each stretch's floor, its rows and how many blocks high it is in the middle; the flight up
to a floor lies under that floor's vault."""
FLIGHTS = ((18, 1), (12, 3), (6, 5))
"""The row each flight starts in and the height it starts from."""
STAIR = range(3, 10)


def template(look: Look, name: str = NAME) -> Room:
    room = Room(name, SIZE, look=look)
    for feet, north, south, high in STRETCHES:
        room.carve(box((1, feet, north), (11, feet + high - 1, south)))
    for start, feet in FLIGHTS:
        for i in range(RISE):
            room.carve(box((1, feet + i, start - i), (11, feet + RISE, start - i)))
    WAYS.courses(room, look)
    for stretch in STRETCHES:
        vault(room, look, *stretch)
    floor(room, look)
    for start, feet in FLIGHTS:
        WAYS.flight(room, look, (MIDDLE, feet, start), "north", RISE, STAIR)
        WAYS.stringers(room, look, (MIDDLE, feet, start), "north", RISE, (1, 2, 10, 11))
    WAYS.doorways(room, look, {"south": 1, "north": 7})
    for (feet, *_), z in zip(STRETCHES, (20, 15, 9, 2), strict=True):
        for x in (4, 8):
            hanging_lantern(room, (x, 4 + feet, z), look.lantern, look.chain)
    for (feet, *_), z, where in zip(STRETCHES[1:3], (15, 9), ("lower", "upper"), strict=True):
        room.spot(f"{where}_west", "prop", (1, feet, z), "east")
        room.spot(f"{where}_east", "prop", (11, feet, z), "west")
    cameras(room)
    room.cut = 9
    return room


def vault(room: Room, look: Look, feet: int, north: int, south: int, high: int) -> None:
    """A tunnel over one stretch, on a rib at its lower end, before the step in the vault, which stands on piers of its own."""
    crown = feet + high - 1
    for x in (0, 12):
        room.fill(box((x, crown - 2, north), (x, crown - 2, south)), look.wall_trim)
        room.fill(box((x, feet, south), (x, crown - 2, south)), look.pillar.full)
    if south < SIZE[2] - 2:
        for x in (1, 11):
            room.fill(box((x, feet, south), (x, crown - 2, south)), look.pillar.full)
    cells = box((1, crown - 3, north), (11, crown, south))
    WAYS.tunnel(room, look, cells, 6.5, crown - 2.3, 5.5, 3.2, (south,))
    room.fill(box((1, crown + 1, north), (11, crown + 1, south)), look.ceiling, "rock")
    room.put((MIDDLE, crown, south), look.accent)


def floor(room: Room, look: Look) -> None:
    field = tiles(["fsf", "sfs"], {"f": look.floor, "s": look.floor_alt}, (0, 0))
    worn = path([(MIDDLE, 0), (MIDDLE, 22)], 2.6) * 0.6
    room.skin("floor", look.walked(field, worn), touched=True)
    for feet, z in ((1, 19), (3, 16), (3, 13), (5, 10), (5, 7), (7, 4)):
        room.fill(box((1, feet - 1, z), (11, feet - 1, z)), look.floor_border)


def cameras(room: Room) -> None:
    room.camera("up", (6.5, 1 + WAYS.EYE, 21.4), (6.5, 7.4, 5.0))
    room.camera("landing", (9.8, 3 + WAYS.EYE, 13.6), (2.0, 7.0, 7.0))
    room.camera("down", (6.5, 7 + WAYS.EYE, 2.0), (6.5, 3.6, 18.0))


def build() -> Room:
    return preview(template(QUARTZ))
