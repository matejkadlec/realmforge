"""The stone arena: where a trial begins. The gate has shut behind whoever came for the realm's seal; the
arena's banners hang beside it, and over the only way on shines the mark of one who went before."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "arena_gate_proving"
LOOK = load("stone_arena/_look").LOOK
THINGS = load("stone_arena/_things")
TEMPLATE = load("templates/gate_proving")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["entrance", "dead_end"])
    for x in (2, 12):
        THINGS.banner(room, (x, 5, 4), "south")
    THINGS.mark(room, "hammer", "south", (8, 8, 18))
    room.barrel("east_wall")
    return room
