"""The catacombs: a vaulted corridor between the halls. An urn, a skull that somebody still lights candles for, and a
dull crystal in the corner where the light once turned."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "cat_corridor_vaulted"
LOOK = load("catacombs/_look").LOOK
THINGS = load("catacombs/_things")
TEMPLATE = load("templates/corridor_vaulted")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["hallway", "straight"])
    spots = room.spots
    room.pot(spots["west_first"].pos, "east", "friend", "brewer")
    x, y, z = spots["east_last"].pos
    room.put((x, y, z), "minecraft:chiseled_tuff_bricks")
    room.skull((x, y + 1, z), 12)
    THINGS.candles(room, (x, y, z + 1), 3)
    THINGS.crystal(room, (1, 1, 9), 3)
    return room
