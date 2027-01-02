"""The stone arena: what the challengers left behind when they had won. Half the plinths are empty. The place of honour
bears the mark of one of them, and what they laid down is still under it."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "arena_side_trophy_hall"
LOOK = load("stone_arena/_look").LOOK
THINGS = load("stone_arena/_things")
TEMPLATE = load("templates/side_trophy_hall")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["combat", "straight"])
    spots = room.spots
    room.pot(spots["north_west"].pos, "east", "archer", "prize")
    room.skull(spots["middle_east"].pos)
    THINGS.broken(room, spots["south_west"].pos, "east")
    THINGS.mark(room, "shield", "east", (12, 5, 12))
    room.chest("honour")
    return room
