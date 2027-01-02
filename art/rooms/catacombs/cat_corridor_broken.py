"""The catacombs: the passage that came down on a burial. The coffin stands where the bearers let go of it, its lid broken
under the first stones."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "cat_corridor_broken"
LOOK = load("catacombs/_look").LOOK
THINGS = load("catacombs/_things")
TEMPLATE = load("templates/corridor_broken")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["hallway", "straight"])
    spots = room.spots
    x, y, z = spots["before_the_fall"].pos
    THINGS.coffin(room, (x, y, z), "south")
    room.put((x, y, z + 1), "minecraft:polished_tuff_slab[type=bottom]")
    room.put((x - 1, y, z + 1), "minecraft:polished_tuff_stairs[facing=east,half=bottom]")
    THINGS.shard(room, spots["east_end"].pos)
    return room
