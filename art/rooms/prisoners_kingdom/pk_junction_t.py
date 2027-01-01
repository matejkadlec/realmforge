"""Prisoner's Kingdom: where the ways of the Old Gaol part. The guard's bench is worn, and his bucket stands by it."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "pk_junction_t"
LOOK = load("prisoners_kingdom/_look").LOOK
THINGS = load("prisoners_kingdom/_things")
TEMPLATE = load("templates/junction_t")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["hallway", "t_junction"])
    spots = room.spots
    room.put(spots["niche"].pos, THINGS.BUCKET)
    THINGS.bed(room, spots["north_wall"].pos)
    THINGS.cobwebs(room, 2, 8)
    return room
