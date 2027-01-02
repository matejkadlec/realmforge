"""The stone arena: a small crossing, a banner over each doorway, and nothing on the kerb in the middle but the hammer
nobody has lifted."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "arena_crossing_dome"
LOOK = load("stone_arena/_look").LOOK
THINGS = load("stone_arena/_things")
TEMPLATE = load("templates/crossing_dome")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["hallway", "crossing"])
    spots = room.spots
    THINGS.weapon(room, spots["middle"].pos, "hammer", "south")
    for pos, facing in (
        ((7, 6, 1), "south"),
        ((7, 6, 13), "north"),
        ((1, 6, 7), "east"),
        ((13, 6, 7), "west"),
    ):
        THINGS.banner(room, pos, facing)
    return room
