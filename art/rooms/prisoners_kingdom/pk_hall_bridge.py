"""Prisoner's Kingdom: the drowning vault. Cages were let down from here into the water, and one of them was never drawn up
again. Those who were in the others walk about down there."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, hanging_chain, load

NAME = "pk_hall_bridge"
LOOK = load("prisoners_kingdom/_look").LOOK
THINGS = load("prisoners_kingdom/_things")
TEMPLATE = load("templates/hall_bridge")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["combat", "straight"], max_per_layout=2)
    THINGS.cage(room, (2, 16), 4)
    hanging_chain(room, (12, 4, 12))
    hanging_chain(room, (11, 5, 20))
    THINGS.timber(room, (11, 2, 12), "x", 2)
    THINGS.timber(room, (1, 2, 20), "x", 3)
    room.skull((3, 3, 9))
    room.skull((11, 3, 17))
    THINGS.bed(room, room.spots["northeast"].pos)
    room.pot(room.spots["southeast"].pos, "north", "angler", "shelter")
    room.pot((1, 7, 1), "south")
    THINGS.cobwebs(room, 4, 2, stone_only=True)
    room.spawner("high_ledge", "minecraft:skeleton", count=8, nearby=7)
    room.spawner("west_stump", "minecraft:drowned", count=6)
    room.chest("east_ledge")
    room.barrel("southwest")
    room.camera("own-cage", (6.4, 8.62, 20.4), (2.0, 5.4, 16.0))
    return room
