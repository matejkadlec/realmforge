"""Prisoner's Kingdom: the great hall of the Old Gaol. A cage hangs over the bay where the pier came down, and the
timbers of the arches lie in the heap. The dead of the gaol rise in two bays that lie across from each other, so whoever
turns to one has the other at the back."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, hanging_chain, load

NAME = "pk_hall_pillars"
LOOK = load("prisoners_kingdom/_look").LOOK
THINGS = load("prisoners_kingdom/_things")
TEMPLATE = load("templates/hall_pillars")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["combat", "straight"])
    room.put((13, 5, 7), "minecraft:air")
    THINGS.cage(room, (13, 7), 4)
    THINGS.timber(room, (12, 1, 3), "x", 3)
    THINGS.timber(room, (17, 1, 6), "z", 2)
    spots = room.spots
    x, y, z = spots["west_respond"].pos
    room.put((x, y, z), THINGS.STRAW)
    room.skull((x, y, z + 1), 3)
    room.put(spots["east_respond"].pos, "minecraft:water_cauldron[level=1]")
    x, y, z = spots["south_respond"].pos
    room.pot((x, y, z), "north", "blade", "danger")
    room.pot((x + 1, y, z), "north")
    hanging_chain(room, (5, 3, 1))
    room.skull(spots["north_respond"].pos, 8)
    room.spawner("bay_northwest", "minecraft:zombie")
    room.spawner("bay_southeast", "minecraft:skeleton")
    room.chest("behind_the_fall")
    room.barrel("south_wall", "north")
    room.camera("own-cage", (9.2, 2.62, 10.2), (13.6, 5.4, 6.6))
    room.camera("own-corner", (3.4, 2.62, 8.6), (1.0, 1.8, 4.6))
    return room
