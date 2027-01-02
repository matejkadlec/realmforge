"""The catacombs: the reliquary. What the founder's own hands had held was kept behind the low wall, with a crystal on
either side to light it. They shine no more."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "cat_treasure_reliquary"
LOOK = load("catacombs/_look").LOOK
THINGS = load("catacombs/_things")
TEMPLATE = load("templates/treasure_reliquary")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["treasure", "dead_end"])
    spots = room.spots
    for where, height in (("corner_west", 4), ("corner_east", 3)):
        x, y, z = spots[where].pos
        THINGS.crystal(room, (x, y, z), height)
        THINGS.shard(room, (x, y, z + 1))
    room.pot(spots["back_west"].pos, "south", "prize", "friend")
    room.pot(spots["back_east"].pos, "south", "friend", "prize")
    x, y, z = spots["front_wall"].pos
    room.pot((x, y, z), "east", "miner", "friend")
    THINGS.candles(room, (x, y, z - 1), 3)
    for where in ("middle", "west", "east"):
        room.chest(where)
    room.barrel("front_west")
    return room
