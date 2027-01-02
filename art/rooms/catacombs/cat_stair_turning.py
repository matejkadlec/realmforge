"""The catacombs: the stair round the great pier. On the balcony stands a pot that somebody carried up this far and no
further. At the foot a sign of the script is let into the wall."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "cat_stair_turning"
LOOK = load("catacombs/_look").LOOK
THINGS = load("catacombs/_things")
TEMPLATE = load("templates/stair_turning")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["stairs", "curved"])
    spots = room.spots
    room.pot(spots["balcony_end"].pos, "east", "friend", "burn")
    THINGS.candles(room, spots["landing"].pos, 3)
    THINGS.plaque(room, 3, "north", (9, 4, 8))
    return room
