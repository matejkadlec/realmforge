"""The stone arena: a passage where those who passed the trial stand, and two places are left."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "arena_corridor_alcoves"
LOOK = load("stone_arena/_look").LOOK
THINGS = load("stone_arena/_things")
TEMPLATE = load("templates/corridor_alcoves")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["hallway", "straight"])
    spots = room.spots
    for where, facing in (
        ("north_west", "east"),
        ("north_east", "west"),
        ("middle_east", "west"),
        ("south_west", "east"),
    ):
        THINGS.figure(room, spots[where].pos, facing)
    return room
