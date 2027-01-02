"""Where a run begins on the old way down: a landing, and a narrow stair between niches.

The way in has fallen shut behind the landing. The stair goes down six blocks in three short flights, and on each of the
two treads between them a niche opens in either wall, deep enough for somebody to lie in. The vault comes down with the
steps, lower and closer, until the foot opens into a hall as wide as the landing and much higher.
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
    ring,
    tiles,
)

WAYS = load("templates/_ways")
NAME = "entrance_old_stair"
SIZE = (11, 13, 21)
FLOOR = WAYS.FLOOR
LANDING = FLOOR + 6
"""A player's feet on the landing."""
MIDDLE = 5
STRETCHES = ((LANDING, 1, 6, 11), (5, 7, 11, 10), (3, 12, 16, 8))
"""The stretches of the way down: the height of the floor, the first and the last row, and the highest open cell. The
last two rows of each are the flight down to the next."""
TREADS = ((5, 8), (3, 13))
"""The two treads between the flights: the floor's height and the row in the middle of their niches."""
HALL = (17, 19)
CROWN = 9
"""The rows of the hall at the foot, and its highest open cell."""


def template(look: Look, name: str = NAME) -> Room:
    room = Room(name, SIZE, look=look)
    carve(room, look)
    WAYS.courses(room, look)
    for feet, _, last, crown in STRETCHES:
        for x in (2, 8):
            room.fill(box((x, feet - 2, last), (x, crown - 1, last)), look.pillar.full)
    vaults(room, look)
    floor(room, look)
    for feet, _, last, _ in STRETCHES:
        WAYS.flight(room, look, (MIDDLE, feet - 2, last), "north", 2, range(3, 8))
    WAYS.doorways(room, look, {"south": FLOOR})
    for at in ((MIDDLE, 10, 3), (MIDDLE, 8, 8), (MIDDLE, 6, 13), (2, 5, 18), (8, 5, 18)):
        hanging_lantern(room, at, look.lantern, look.chain)
    room.marker("entrance", (MIDDLE, LANDING, 3))
    fallen_way(room, look)
    for (feet, z), where in zip(TREADS, ("upper", "lower"), strict=True):
        room.spot(f"{where}_west", "prop", (1, feet, z), "east")
        room.spot(f"{where}_east", "prop", (9, feet, z), "west")
    room.spot("landing", "barrel", (1, LANDING, 3), "east")
    cameras(room)
    room.cut = 10
    return room


def carve(room: Room, look: Look) -> None:
    room.carve(box((1, LANDING, 1), (9, 11, 4)) | box((1, FLOOR, HALL[0]), (9, CROWN, HALL[1])))
    for feet, first, last, crown in STRETCHES:
        room.carve(box((3, feet, first), (7, crown, last)) | box((3, feet - 1, last), (7, feet, last)))
    for feet, z in TREADS:
        niche(room, (2, feet, z), "west", 3, 3, 2, look.trim)
        niche(room, (8, feet, z), "east", 3, 3, 2, look.trim)


def vaults(room: Room, look: Look) -> None:
    """A wide tunnel over the landing and the hall, a narrow one over each stretch, with a rib where it steps down."""
    WAYS.tunnel(room, look, box((1, 9, 1), (9, 11, 4)), 5.5, 10, 4.5, 2.2, (4,))
    for _, first, last, crown in STRETCHES:
        rows = box((3, crown - 2, max(first, 5)), (7, crown, last))
        WAYS.tunnel(room, look, rows, 5.5, crown - 1.3, 2.5, 2.2, (last,))
    WAYS.tunnel(
        room, look, box((1, CROWN - 2, HALL[0]), (9, CROWN, HALL[1])), 5.5, CROWN - 1.2, 4.5, 2.4, HALL[:1]
    )
    room.skin("ceiling", look.ceiling)


def floor(room: Room, look: Look) -> None:
    field = tiles(["fsf", "sfs"], {"f": look.floor, "s": look.floor_alt}, (1, 0))
    worn = path([(MIDDLE, 2), (MIDDLE, 20)], 2.4) * 0.65
    room.skin("floor", look.walked(field, worn), touched=True)
    room.fill(ring((1, 0, HALL[0]), (9, 0, HALL[1])) - box((3, 0, 19), (7, 0, 19)), look.floor_border)
    for feet, z in ((LANDING, 4), (5, 9), (3, 14)):
        room.fill(box((3, feet - 1, z), (7, feet - 1, z)), look.floor_border)


def fallen_way(room: Room, look: Look) -> None:
    """The arch people once came in by, and the ground that came down in it."""
    room.fill(box((2, LANDING, 0), (8, 11, 0)), look.pillar.full)
    room.fill(box((3, LANDING, 0), (7, 10, 0)), look.rubble)
    room.put((MIDDLE, 11, 0), look.accent)
    WAYS.heap(room, look, (5.4, 0.2), 3.5, 1.35, 17, LANDING)


def cameras(room: Room) -> None:
    eye = WAYS.EYE
    room.camera("arrival", (5.5, LANDING + eye, 3.4), (5.5, 3.4, 17.0))
    room.camera("niches", (5.5, 5 + eye, 7.2), (2.4, 4.0, 13.5))
    room.camera("up", (5.5, FLOOR + eye, 18.6), (5.5, 7.4, 5.0))
    room.camera("hall", (5.5, 3 + eye, 14.4), (5.5, 4.4, 20.0))
    room.camera("fallen-way", (7.4, LANDING + eye, 4.4), (4.4, LANDING + 1.4, 0.0))


def build() -> Room:
    return preview(template(QUARTZ))
