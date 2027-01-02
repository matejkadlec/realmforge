"""The stone arena: the founder, whose trial this is, and the arena's colours round him."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "arena_crossing_statue"
LOOK = load("stone_arena/_look").LOOK
THINGS = load("stone_arena/_things")
TEMPLATE = load("templates/crossing_statue")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME, figure=False)
    room.content(pools=[], tags=["hallway", "crossing"])
    THINGS.founder(room, room.spots.pop("plinth").pos, "south", 5)
    for near, along, across in ((1, "south", "east"), (15, "north", "west")):
        for line in (3, 13):
            THINGS.banner(room, (line, 4, near), along)
            THINGS.banner(room, (near, 4, line), across)
    return room
