"""The stone arena: a stair round a pier, a banner on it below, and a mark where the first flight ends."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, box, load

NAME = "arena_stair_spiral"
LOOK = load("stone_arena/_look").LOOK
THINGS = load("stone_arena/_things")
TEMPLATE = load("templates/stair_spiral")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["stairs", "curved"])
    room.fill(box((4, 1, 6), (6, 5, 6)), LOOK.wall)
    THINGS.banner(room, (5, 4, 7), "south")
    THINGS.mark(room, "glass", "north", (1, 7, 0))
    return room
