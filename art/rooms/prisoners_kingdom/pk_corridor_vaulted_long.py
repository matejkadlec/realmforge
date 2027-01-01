"""Prisoner's Kingdom: a longer stretch of the Old Gaol's vaulted corridor, for the seeds that need distance. Here all
the beams hold, and somebody has been sleeping under them."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "pk_corridor_vaulted_long"
LOOK = load("prisoners_kingdom/_look").LOOK
THINGS = load("prisoners_kingdom/_things")
TEMPLATE = load("templates/corridor_vaulted")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME, length=21)
    room.content(pools=[], tags=["hallway", "straight"])
    spots = room.spots
    THINGS.bed(room, spots["west_first"].pos)
    room.put(spots["east_last"].pos, THINGS.BUCKET)
    room.barrel("east_corner")
    THINGS.cobwebs(room, 3, 15)
    return room
