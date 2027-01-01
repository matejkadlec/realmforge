"""Prisoner's Kingdom: a short stretch of the Old Gaol's cells, two on a side."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "pk_corridor_cells_short"
LENGTH = 11
LOOK = load("prisoners_kingdom/_look").LOOK
CELLS = load("prisoners_kingdom/pk_corridor_cells")


def build() -> Room:
    room = CELLS.TEMPLATE.template(LOOK.for_room(NAME), NAME, LENGTH)
    room.content(pools=[], tags=["hallway", "straight"])
    CELLS.furnish(room, LENGTH)
    return room
