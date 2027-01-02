"""The catacombs: the old way down. The Gatewrights came here with their dead until the ground fell in; two lie in the
niches beside the steps, and over the way on stands what every one of them could read."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "cat_entrance_old_stair"
LOOK = load("catacombs/_look").LOOK
THINGS = load("catacombs/_things")
TEMPLATE = load("templates/entrance_old_stair")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["entrance", "dead_end"])
    spots = room.spots
    THINGS.coffin(room, (1, 5, 7), "south")
    THINGS.coffin(room, (9, 3, 14), "north")
    for where, count in (("upper_east", 4), ("lower_west", 3)):
        x, y, z = spots[where].pos
        THINGS.candles(room, (x, y, z), count)
        THINGS.candles(room, (x, y, z + 1), count - 2)
    room.skull((9, 5, 7))
    THINGS.plaque(room, 4, "south", (6, 8, 20))
    room.barrel("landing")
    return room
