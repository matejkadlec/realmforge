"""The catacombs: a shrine at the end of a passage, for those who were never found. A crystal was brought to light it."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "cat_dead_end_shrine"
LOOK = load("catacombs/_look").LOOK
THINGS = load("catacombs/_things")
TEMPLATE = load("templates/dead_end_shrine")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["hallway", "dead_end"])
    spots = room.spots
    room.chest("niche")
    THINGS.shard(room, (2, 2, 1))
    THINGS.candles(room, (4, 2, 2), 4)
    x, y, z = spots["beside"].pos
    THINGS.crystal(room, (x, y, z), 3)
    THINGS.candles(room, (x, y, z + 1), 2)
    return room
