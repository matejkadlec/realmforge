"""The catacombs: the long stair. On the landing the bearers set the coffin down, and read the sign while they rested."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "cat_stair_straight"
LOOK = load("catacombs/_look").LOOK
THINGS = load("catacombs/_things")
TEMPLATE = load("templates/stair_straight")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["stairs", "straight"])
    spots = room.spots
    THINGS.plaque(room, 6, "west", (0, 7, 12))
    x, y, z = spots["landing_west"].pos
    THINGS.candles(room, (x, y, z), 4)
    THINGS.candles(room, (x, y, z + 1), 2)
    THINGS.candles(room, spots["landing_east"].pos, 3)
    return room
