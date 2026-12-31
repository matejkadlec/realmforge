"""Prisoner's Kingdom: the crossing of the Old Gaol. The guards kept a fire in the middle, straw and water in the
corners, and somebody else's bones."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "pk_crossing_dome"
LOOK = load("prisoners_kingdom/_look").LOOK
THINGS = load("prisoners_kingdom/_things")
TEMPLATE = load("templates/crossing_dome")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["hallway", "crossing"])
    spots = room.spots
    room.put(
        spots["middle"].pos, "minecraft:campfire[facing=north,lit=true,signal_fire=false,waterlogged=false]"
    )
    x, y, z = spots["northwest"].pos
    room.pot((x, y, z), "south")
    room.pot((x + 1, y, z), "south", "burn", "shelter")
    x, y, z = spots["northeast"].pos
    room.put((x, y, z), THINGS.STRAW)
    room.put((x, y, z + 1), "minecraft:dark_oak_slab[type=bottom]")
    room.put(spots["southwest"].pos, "minecraft:water_cauldron[level=2]")
    room.skull(spots["southeast"].pos, 14)
    return room
