"""The stone arena: a side way between two rings, a banner in its bay."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "arena_corridor_vaulted"
LOOK = load("stone_arena/_look").LOOK
THINGS = load("stone_arena/_things")
TEMPLATE = load("templates/corridor_vaulted")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["hallway", "straight"])
    spots = room.spots
    x, _, z = spots["west_first"].pos
    THINGS.banner(room, (x, 3, z), "east")
    x, _, z = spots["east_last"].pos
    THINGS.banner(room, (x, 3, z), "west")
    return room
