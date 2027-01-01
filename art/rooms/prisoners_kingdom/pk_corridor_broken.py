"""Prisoner's Kingdom: the passage of the Old Gaol that fell in. Somebody tried to dig through it, and was still at it
when the rest came down."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "pk_corridor_broken"
LOOK = load("prisoners_kingdom/_look").LOOK
THINGS = load("prisoners_kingdom/_things")
TEMPLATE = load("templates/corridor_broken")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["hallway", "straight"])
    spots = room.spots
    room.put(spots["west_wall"].pos, THINGS.BUCKET)
    room.pot(spots["before_the_fall"].pos, "west", "miner")
    room.skull(spots["east_end"].pos, 3)
    THINGS.cobwebs(room, 2, 9)
    return room
