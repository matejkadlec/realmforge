"""Prisoner's Kingdom: the stair every prisoner of the Old Gaol went down once. The guards' bucket stands by the gate,
and one who came no further than the foot of the stair still lies there."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "pk_entrance_stairhead"
LOOK = load("prisoners_kingdom/_look").LOOK
THINGS = load("prisoners_kingdom/_things")
TEMPLATE = load("templates/entrance_stairhead")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["entrance", "dead_end"])
    spots = room.spots
    room.put(spots["landing"].pos, THINGS.BUCKET)
    THINGS.bed(room, spots["foot"].pos, skull=True)
    THINGS.cobwebs(room, 2, 4)
    return room
