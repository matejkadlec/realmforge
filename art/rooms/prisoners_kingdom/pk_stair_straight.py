"""Prisoner's Kingdom: the long stair of the Old Gaol. On the landing the guards changed watch; somebody else slept there
after them."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "pk_stair_straight"
LOOK = load("prisoners_kingdom/_look").LOOK
THINGS = load("prisoners_kingdom/_things")
TEMPLATE = load("templates/stair_straight")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["stairs", "straight"])
    spots = room.spots
    THINGS.bed(room, spots["landing_west"].pos, skull=True)
    x, y, z = spots["landing_east"].pos
    room.pot((x, y, z), "west", "shelter", "danger")
    room.pot((x, y, z + 1), "west")
    THINGS.cobwebs(room, 2, 7)
    return room
