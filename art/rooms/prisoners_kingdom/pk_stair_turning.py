"""Prisoner's Kingdom: the stair round the great pier of the Old Gaol. In its corner a prisoner sat down to rest, and the
guards let him."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "pk_stair_turning"
LOOK = load("prisoners_kingdom/_look").LOOK
THINGS = load("prisoners_kingdom/_things")
TEMPLATE = load("templates/stair_turning")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["stairs", "curved"])
    spots = room.spots
    room.skull(spots["landing"].pos)
    room.chest("balcony_end")
    THINGS.cobwebs(room, 2, 12)
    return room
