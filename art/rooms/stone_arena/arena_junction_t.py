"""The stone arena: where the way parts, before the mark of one who found theirs."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "arena_junction_t"
LOOK = load("stone_arena/_look").LOOK
THINGS = load("stone_arena/_things")
TEMPLATE = load("templates/junction_t")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["hallway", "t_junction"])
    spots = room.spots
    THINGS.mark(room, "horns", "north", (5, 4, 0))
    x, _, z = spots["north_wall"].pos
    THINGS.weapon(room, (x, 1, z), "axe", "south")
    return room
