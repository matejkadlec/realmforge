"""Prisoner's Kingdom: the blind corner of the Old Gaol. Whoever was chained in the niche saw everybody who came by, and
everybody saw him."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, hanging_chain, load

NAME = "pk_bend_round"
LOOK = load("prisoners_kingdom/_look").LOOK
THINGS = load("prisoners_kingdom/_things")
TEMPLATE = load("templates/bend_round")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["hallway", "curved"])
    spots = room.spots
    x, y, z = spots["niche"].pos
    room.skull((x, y, z), 14)
    hanging_chain(room, (x, y + 2, z))
    room.barrel("outer_wall")
    THINGS.cobwebs(room, 2, 3)
    return room
