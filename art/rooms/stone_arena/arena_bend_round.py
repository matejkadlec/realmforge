"""The stone arena: a turn of the way, and at the turn, weapons for whoever still needs one."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, box, load

NAME = "arena_bend_round"
LOOK = load("stone_arena/_look").LOOK
THINGS = load("stone_arena/_things")
TEMPLATE = load("templates/bend_round")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["hallway", "curved"])
    spots = room.spots
    x, y, z = spots["niche"].pos
    room.skin("wall", THINGS.INLAY, within=box((1, 1, 0), (5, 3, 5)), touched=True)
    THINGS.weapon(room, (x, y, z), "hammer", "south")
    THINGS.weapon(room, (x + 2, y, z - 1), "axe", "south")
    THINGS.banner(room, (5, 3, 3), "south")
    room.barrel("outer_wall")
    return room
