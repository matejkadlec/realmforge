"""The catacombs: where the way parts. Whoever comes up the stem reads the sign and knows which side is theirs."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "cat_junction_t"
LOOK = load("catacombs/_look").LOOK
THINGS = load("catacombs/_things")
TEMPLATE = load("templates/junction_t")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["hallway", "t_junction"])
    spots = room.spots
    THINGS.sign(room, 1, "north", (5, 4, 0))
    THINGS.candles(room, spots["niche"].pos, 4)
    THINGS.crystal(room, spots["north_wall"].pos, 3)
    return room
