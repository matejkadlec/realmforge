"""The catacombs: one family's crypt. Two lie to the west and two to the east, each pair under its sign, and the place of
honour between them holds what they left to each other."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "cat_side_family_crypt"
LOOK = load("catacombs/_look").LOOK
THINGS = load("catacombs/_things")
TEMPLATE = load("templates/side_family_crypt")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["combat", "straight"])
    for z in (3, 11):
        THINGS.coffin(room, (1, 1, z - 1), "south")
        THINGS.coffin(room, (11, 1, z + 1), "north")
        THINGS.candles(room, (2, 1, z - 1), 3)
        THINGS.candles(room, (10, 1, 2 if z == 3 else 12), 2)
    THINGS.plaque(room, 0, "west", (2, 4, 8))
    THINGS.plaque(room, 5, "east", (12, 5, 6))
    THINGS.candles(room, (11, 2, 6), 4)
    THINGS.candles(room, (11, 2, 8), 2)
    room.chest("honour")
    return room
