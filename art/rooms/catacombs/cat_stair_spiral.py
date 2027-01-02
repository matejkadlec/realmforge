"""The catacombs: the winding stair. A sign on the pier says what lies below, and somebody set candles where the bearers
rested."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, box, load

NAME = "cat_stair_spiral"
LOOK = load("catacombs/_look").LOOK
THINGS = load("catacombs/_things")
TEMPLATE = load("templates/stair_spiral")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["stairs", "curved"])
    spots = room.spots
    THINGS.candles(room, spots["landing"].pos, 4)
    THINGS.candles(room, (2, 4, 1), 2)
    THINGS.candles(room, spots["top"].pos, 3)
    room.fill(box((4, 1, 6), (6, 5, 6)), LOOK.wall)
    THINGS.sign(room, 2, "north", (4, 4, 6))
    return room
