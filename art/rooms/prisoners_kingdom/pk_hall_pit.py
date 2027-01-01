"""Prisoner's Kingdom: the yard. Here the prisoners walked in rings round the post, an hour a day, and the guards watched
from above. One hangs in his cage over it still; the two holes behind the bars were for those who would not walk."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, hanging_chain, load

NAME = "pk_hall_pit"
LOOK = load("prisoners_kingdom/_look").LOOK
THINGS = load("prisoners_kingdom/_things")
TEMPLATE = load("templates/hall_pit")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["combat", "curved"], max_per_layout=2)
    THINGS.cage(room, (14, 9), 5)
    THINGS.bed(room, (2, 1, 10), skull=True)
    THINGS.bed(room, (12, 1, 2))
    room.skull((10, 1, 3))
    hanging_chain(room, (3, 2, 12))
    for x, z in ((10, 11), (12, 11)):
        room.put((x, 3, z), "minecraft:iron_chain[axis=x]")
    THINGS.timber(room, (9, 1, 16), "x", 3)
    room.put((5, 1, 14), THINGS.BUCKET)
    room.pot(room.spots["between_the_doorways"].pos, "north", "guster", "blade")
    THINGS.bed(room, room.spots["southwest"].pos)
    room.skull((2, 4, 21))
    room.pot(room.spots["northeast"].pos, "south")
    THINGS.cobwebs(room, 4, 3, stone_only=True)
    room.spawner("yard_northwest", "minecraft:zombie")
    room.spawner("yard_southeast", "minecraft:husk")
    room.chest("far_corner")
    room.barrel("north_walk")
    room.camera("own-cage", (5.2, 5.62, 14.6), (13.0, 5.6, 9.4))
    room.camera("own-cells", (9.4, 2.62, 9.6), (3.0, 1.6, 11.4))
    return room
