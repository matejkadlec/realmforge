"""The stone arena: the way the challengers walked. Banners still hang over it, but for two that are gone."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "arena_corridor_banners"
LOOK = load("stone_arena/_look").LOOK
THINGS = load("stone_arena/_things")
TEMPLATE = load("templates/corridor_banners")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["hallway", "straight"])
    spots = room.spots
    for where, facing in (
        ("north_west", "east"),
        ("north_east", "west"),
        ("middle_west", "east"),
        ("south_east", "west"),
    ):
        x, _, z = spots[where].pos
        THINGS.banner(room, (x, 4, z), facing)
    return room
