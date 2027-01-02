"""A square stair that winds round one pier, three blocks wide and six up, from the south doorway to the east one.

Each side of the turn has a vault of its own, and each is higher than the last. One never sees more than the next corner:
what one sees is the light that stands in the pier's edge there, and whatever the dungeon put on the landing under it.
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
NAME = "stair_spiral"
SIZE = (11, 14, 11)
LOW, MID, TOP = 1, 4, 7
"""A player's feet in the south, on the landing opposite and in the east."""
PIER = box((4, LOW, 4), (6, 12, 6))
LAMPS = ((4, MID + 1, 4), (6, TOP + 1, 4), (6, TOP + 1, 6))
"""The holes in the pier's edges where a lantern stands, each at a climber's eyes."""


def template(look: Look, name: str = NAME) -> Room:
    room = Room(name, SIZE, look=look)
    room.carve(box((1, LOW, 7), (9, 5, 9)) | box((1, MID, 1), (3, 8, 3)) | box((7, TOP, 1), (9, 12, 9)))
    for i in range(3):
        room.carve(box((1, LOW + i, 6 - i), (3, 8, 6 - i)) | box((4 + i, MID + i, 1), (4 + i, 10, 3)))
    WAYS.courses(room, look)
    room.fill(PIER, look.wall)
    for x in (4, 6):
        for z in (4, 6):
            room.fill(box((x, LOW, z), (x, 12, z)), look.pillar.full)
    vaults(room, look)
    floor(room, look)
    WAYS.flight(room, look, (2, LOW, 6), "north", 3, range(1, 4))
    WAYS.flight(room, look, (4, MID, 2), "east", 3, range(1, 4))
    for lamp in LAMPS:
        room.put(lamp, look.standing_lantern)
    WAYS.doorways(room, look, {"south": LOW, "east": TOP})
    for at in ((2, 4, 8), (8, 4, 8), (2, 7, 2), (8, 11, 2), (8, 11, 8)):
        hanging_lantern(room, at, look.lantern, look.chain)
    room.spot("landing", "prop", (1, MID, 1), "south")
    room.spot("top", "prop", (7, TOP, 1), "south")
    cameras(room)
    room.cut = 11
    return room


def vaults(room: Room, look: Look) -> None:
    """A tunnel along each side and a small groin vault over each corner; a rib where one begins."""
    # Where the first flight comes down into it, the lowest one has neither a haunch nor a rib: the wall over the steps
    # ends in a straight edge, and nothing hangs into the view of whoever walks down (Matěj's picture, RLM-1052).
    mouth = box((1, 4, 7), (3, 5, 7))
    WAYS.tunnel(room, look, box((1, 4, 7), (9, 5, 9)) - mouth, 8.5, 4.4, 1.5, 1.4, (7,), "x")
    WAYS.tunnel(room, look, box((1, 7, 4), (3, 8, 6)), 2.5, 7.4, 1.5, 1.4, (4,))
    WAYS.groin(room, look, box((1, 7, 1), (3, 8, 3)), (2.5, 2.5), 1.5, 7.6, 1.2)
    WAYS.tunnel(room, look, box((4, 9, 1), (6, 10, 3)), 2.5, 9.4, 1.5, 1.4, (4,), "x")
    WAYS.groin(room, look, box((7, 11, 1), (9, 12, 3)), (8.5, 2.5), 1.5, 11.6, 1.2)
    WAYS.tunnel(room, look, box((7, 11, 4), (9, 12, 9)), 8.5, 11.4, 1.5, 1.4, (4, 8))
    room.skin("ceiling", look.ceiling)


def floor(room: Room, look: Look) -> None:
    field = tiles(["fs", "sf"], {"f": look.floor, "s": look.floor_alt})
    way = path([(5, 10), (4, 8), (2, 8), (2, 2), (8, 2), (8, 5), (10, 5)], 1.8) * 0.65
    room.skin("floor", look.walked(field, way), touched=True)
    room.fill(
        box((1, LOW - 1, 7), (3, LOW - 1, 7)) | box((3, MID - 1, 1), (3, MID - 1, 3)), look.floor_border
    )
    room.fill(box((7, TOP - 1, 1), (7, TOP - 1, 3)), look.floor_border)


def cameras(room: Room) -> None:
    eye = WAYS.EYE
    room.camera("foot", (6.6, LOW + eye, 9.4), (2.6, 3.0, 5.6))
    room.camera("pier", (5.5, LOW + eye, 9.7), (5.5, 2.9, 6.0))
    room.camera("first-corner", (2.5, 2 + eye, 6.2), (2.6, 5.6, 1.0))
    room.camera("landing", (1.8, MID + eye, 3.2), (8.0, 8.0, 1.8))
    room.camera("top", (8.4, TOP + eye, 1.6), (8.4, 8.0, 9.6))
    room.camera("first-flight", (2.4, MID + eye, 2.0), (2.5, 4.4, 9.0))
    room.camera("way-down", (7.6, TOP + eye, 1.8), (1.6, 4.6, 2.2))


def build() -> Room:
    return preview(template(QUARTZ))
