"""The stone arena: the great stair down to the ring, a banner over each landing."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "arena_stair_grand"
LOOK = load("stone_arena/_look").LOOK
THINGS = load("stone_arena/_things")
TEMPLATE = load("templates/stair_grand")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["stairs", "straight"])
    spots = room.spots
    x, y, z = spots["lower_west"].pos
    THINGS.banner(room, (x, y + 4, z), "east")
    x, y, z = spots["upper_east"].pos
    THINGS.banner(room, (x, y + 3, z), "west")
    return room
