"""Prisoner's Kingdom: the cells of the Old Gaol. In the shut ones lies what was left in them, behind bars for good; the
open one in the west was somebody's store long after the guards had gone."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, hanging_chain, load

NAME = "pk_corridor_cells"
LOOK = load("prisoners_kingdom/_look").LOOK
THINGS = load("prisoners_kingdom/_things")
TEMPLATE = load("templates/corridor_cells")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["hallway", "straight"])
    furnish(room, 17)
    return room


def furnish(room: Room, length: int) -> None:
    """The two open cells and the shut ones. Nothing worth having lies behind bars nobody can cross."""
    spots = room.spots
    room.barrel("west_cell")
    THINGS.bed(room, spots["west_cell_back"].pos)
    THINGS.bed(room, spots["east_cell_back"].pos, skull=4)
    for index, (x, y, z) in enumerate(TEMPLATE.shut(length)):
        if index % 2 == 0:
            THINGS.bed(room, (x, y, z), skull=12 if x < 6 else 4)
            hanging_chain(room, (x, 3, z + 1))
        else:
            room.put((x, y, z - 1), THINGS.BUCKET)
            THINGS.bed(room, (x, y, z + 1))
    x, y, z = spots["west_pier"].pos
    room.pot((x, y, z), "east", "skull")
    room.skull(spots["east_pier"].pos, 5)
    THINGS.cobwebs(room, length // 8, 6)
