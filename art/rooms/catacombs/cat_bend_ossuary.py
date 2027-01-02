"""The catacombs: the ossuary. When the halls were full, the oldest bones were moved to these shelves, each skull with its
face to the way, and the pots hold the rest."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "cat_bend_ossuary"
LOOK = load("catacombs/_look").LOOK
THINGS = load("catacombs/_things")
TEMPLATE = load("templates/bend_ossuary")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["hallway", "curved"])
    places = TEMPLATE.SHELVES
    for index, pos in enumerate(places):
        if index % 5 in (0, 1, 3):
            room.skull(pos)
        elif index % 5 == 2:
            room.pot(pos, "east" if pos[0] == 1 else "south", "friend" if index % 2 else "skull")
        elif index % 2 == 0:
            THINGS.candles(room, pos, 1 + index % 4)
    room.chest("corner")
    return room
