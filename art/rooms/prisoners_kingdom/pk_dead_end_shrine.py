"""Prisoner's Kingdom: a passage the gaolers walled up, and what the prisoners made of the wall: a shrine, where they
left the little they had."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "pk_dead_end_shrine"
LOOK = load("prisoners_kingdom/_look").LOOK
THINGS = load("prisoners_kingdom/_things")
TEMPLATE = load("templates/dead_end_shrine")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["hallway", "dead_end"])
    spots = room.spots
    room.chest("niche")
    x, y, z = spots["beside"].pos
    room.pot((x, y, z), "east", "mourner", "heartbreak")
    room.put((x, y, z + 1), "minecraft:candle[candles=2,lit=true]")
    THINGS.cobwebs(room, 2, 5)
    return room
