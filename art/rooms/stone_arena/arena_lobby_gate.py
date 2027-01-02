"""The stone arena: the hall between the rings. Stone screens hang drawn up over the ways, and those who watched over
the trials kept their weapons by their table."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "arena_lobby_gate"
LOOK = load("stone_arena/_look").LOOK
THINGS = load("stone_arena/_things")
TEMPLATE = load("templates/lobby_gate")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["hallway", "crossing"])
    spots = room.spots
    for x, z, facing in ((3, 1, "south"), (13, 15, "north")):
        THINGS.banner(room, (x, 4, z), facing)
    THINGS.weapon(room, spots["guards_corner"].pos, "axe", "west")
    THINGS.weapon(room, spots["southeast"].pos, "hammer", "west")
    THINGS.weapon(room, (15, 1, 12), "mace", "west")
    room.barrel("west_wall")
    return room
