"""The catacombs: the turn of the way. In the niche, where nobody can pass without seeing it, stands a pot for the one who
cut this passage."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "cat_bend_round"
LOOK = load("catacombs/_look").LOOK
THINGS = load("catacombs/_things")
TEMPLATE = load("templates/bend_round")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["hallway", "curved"])
    spots = room.spots
    x, y, z = spots["niche"].pos
    room.pot((x, y, z), "south", "miner", "friend")
    THINGS.candles(room, (x + 1, y, z), 4)
    THINGS.candles(room, (x + 2, y, z), 2)
    room.barrel("outer_wall")
    return room
