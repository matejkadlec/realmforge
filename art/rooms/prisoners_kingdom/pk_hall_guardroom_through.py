"""Prisoner's Kingdom: the guardroom with two doorways, on the way from one part of the gaol to the next. Its west wall is
whole, and there the watch slept."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "pk_hall_guardroom_through"
LOOK = load("prisoners_kingdom/_look").LOOK
THINGS = load("prisoners_kingdom/_things")
TEMPLATE = load("templates/hall_guardroom")
GUARDROOM = load("prisoners_kingdom/pk_hall_guardroom")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME, doors=2)
    room.content(pools=[], tags=["combat", "straight"], max_per_layout=3)
    GUARDROOM.furnish(room)
    room.chest("southwest")
    room.barrel("south_wall", "north")
    for z in (5, 9):
        THINGS.bed(room, (1, 1, z), skull=z == 9)
    room.pot((1, 1, 7), "east", "arms_up")
    return room
