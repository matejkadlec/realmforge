"""The stone arena: the last room before a ring. One chose a weapon here, and read over the door whose turn it had
been before."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "arena_lobby_antechamber"
LOOK = load("stone_arena/_look").LOOK
THINGS = load("stone_arena/_things")
TEMPLATE = load("templates/lobby_antechamber")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["hallway", "t_junction"])
    spots = room.spots
    # The weapons take the place of the niche's two seats.
    x, y, z = spots["niche"].pos
    room.carve([(x - 2, y, z), (x + 2, y, z)])
    THINGS.rack(room, spots["niche"].pos, "south", ("axe", None, "hammer", None, "mace"))
    THINGS.mark(room, "tower", "south", (8, 7, 15))
    room.barrel("north_wall")
    return room
