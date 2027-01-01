"""Prisoner's Kingdom: just inside the outer gate of the Old Gaol. New prisoners waited here to be written down; their
straw still lies by the gate, which has not opened since the ground came down behind it."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "pk_entrance_gatehouse"
LOOK = load("prisoners_kingdom/_look").LOOK
THINGS = load("prisoners_kingdom/_things")
TEMPLATE = load("templates/entrance_gatehouse")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["entrance", "dead_end"])
    spots = room.spots
    THINGS.bed(room, spots["gate_west"].pos)
    x, y, z = spots["gate_east"].pos
    room.pot((x, y, z), "west", "miner", "danger")
    room.pot((x, y, z + 1), "west")
    room.barrel("east_wall")
    THINGS.cobwebs(room, 2, 11)
    return room
