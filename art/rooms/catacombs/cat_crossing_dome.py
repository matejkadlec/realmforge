"""The catacombs: the crossing. On the Gatewrights' stone in the middle stands the crystal that sent the light down the
four ways; it has gone dull. Urns and candles in the niches."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "cat_crossing_dome"
LOOK = load("catacombs/_look").LOOK
THINGS = load("catacombs/_things")
TEMPLATE = load("templates/crossing_dome")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["hallway", "crossing"])
    spots = room.spots
    x, y, z = spots["middle"].pos
    THINGS.crystal(room, (x, y, z), 4)
    for at in ((x - 1, y - 1, z), (x, y - 1, z + 1)):
        THINGS.shard(room, at)
    room.pot(spots["northwest"].pos, "south", "friend", "prize")
    room.pot(spots["southeast"].pos, "north", "miner", "friend")
    for side, turn in (("northeast", 10), ("southwest", 2)):
        x, y, z = spots[side].pos
        room.skull((x, y, z), turn)
        THINGS.candles(room, (x + (1 if x < 7 else -1), y, z), 4)
    return room
