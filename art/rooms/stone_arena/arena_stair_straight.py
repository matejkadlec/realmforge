"""The stone arena: a stair between two rings, and on its landing the mark of one who climbed it."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "arena_stair_straight"
LOOK = load("stone_arena/_look").LOOK
THINGS = load("stone_arena/_things")
TEMPLATE = load("templates/stair_straight")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["stairs", "straight"])
    spots = room.spots
    THINGS.mark(room, "arrow", "west", (0, 7, 11))
    x, _, z = spots["landing_east"].pos
    THINGS.banner(room, (x, 7, z), "west")
    return room
