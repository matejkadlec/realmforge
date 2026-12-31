"""The catacombs: the hall of piers. Two coffins stand against the walls under signs of the Gatewrights' script; the
others were carried further down. The Hewn that carried them are still called: one by the coffins' aisle, one on the
way itself, between two piers."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "cat_hall_pillars"
LOOK = load("catacombs/_look").LOOK
THINGS = load("catacombs/_things")
TEMPLATE = load("templates/hall_pillars")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["combat", "straight"])
    spots = room.spots
    THINGS.coffin(room, spots["west_respond"].pos, "south")
    THINGS.coffin(room, spots["east_respond"].pos, "north")
    x, y, z = spots["south_respond"].pos
    room.pot((x, y, z), "north", "friend", "brewer")
    THINGS.candles(room, (x + 1, y, z), 2)
    x, y, z = spots["north_respond"].pos
    room.skull((x, y, z), 9)
    THINGS.candles(room, (x + 1, y, z), 4)
    for index, wall, at in ((0, "west", (0, 4, 14)), (3, "east", (20, 4, 6)), (5, "south", (8, 4, 20))):
        if wall != "south":
            THINGS.sign(room, index, wall, at)
    # Three blocks tall and broader than a block, a Hewn Sentinel finds less room among the piers than a person does, and
    # the first of a wave stand in the way of the rest: with these counts the game brings a little over two of them.
    room.spawner("bay_southwest", "realmforge:hewn_sentinel", count=6)
    room.spawner("between_east_piers", "realmforge:hewn_sentinel", count=7)
    room.camera("own-coffin", (5.6, 2.62, 9.4), (1.0, 2.0, 5.5))
    room.camera("own-sign", (6.0, 2.62, 13.5), (0.0, 3.0, 13.5))
    return room
