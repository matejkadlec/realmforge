"""The stone arena: a round hall for four who passed the trial. Two of them stand here; two plinths wait."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "arena_crossing_plinths"
LOOK = load("stone_arena/_look").LOOK
THINGS = load("stone_arena/_things")
TEMPLATE = load("templates/crossing_plinths")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["hallway", "crossing"])
    spots = room.spots
    THINGS.figure(room, spots["northwest"].pos, "south")
    THINGS.figure(room, spots["southeast"].pos, "north")
    room.barrel("northwest_side")
    return room
