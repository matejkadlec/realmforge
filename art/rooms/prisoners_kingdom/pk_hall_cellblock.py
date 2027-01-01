"""Prisoner's Kingdom: the great cell block of the Old Gaol. Everybody in it was forgotten, in two tiers. Most doors never
opened again; behind a few of them the dead got out, and one prisoner dug through to his neighbour and no further."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, hanging_chain, load

NAME = "pk_hall_cellblock"
LOOK = load("prisoners_kingdom/_look").LOOK
THINGS = load("prisoners_kingdom/_things")
TEMPLATE = load("templates/hall_cellblock")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["combat", "straight"], max_per_layout=1)
    for number, cell in enumerate(TEMPLATE.shut()):
        left(room, cell, number)
    THINGS.bed(room, room.spots["west_cell_back"].pos)
    THINGS.bed(room, room.spots["open_cell_above"].pos, skull=True)
    THINGS.bed(room, (15, 1, 7))
    THINGS.bed(room, (15, 1, 21))
    THINGS.bed(room, (15, 6, 13), skull=True)
    room.put((1, 6, 21), THINGS.BUCKET)
    room.pot(room.spots["northeast"].pos, "west", "skull", "mourner")
    room.skull(room.spots["southwest"].pos)
    THINGS.cobwebs(room, 5, 8, stone_only=True)
    room.spawner("west_cell_below", "minecraft:zombie", count=11, nearby=7)
    room.spawner("east_cell_below", "minecraft:husk", count=11, nearby=7)
    room.spawner("east_walkway", "minecraft:skeleton", count=6)
    room.chest("west_cell_above")
    room.barrel("fallen_cell", "east")
    room.barrel("through_the_hole", "west")
    room.camera("own-cells", (6.4, 2.62, 12.5), (15.0, 2.0, 17.0))
    return room


def left(room: Room, cell: tuple[str, int, int], number: int) -> None:
    """What was left in a shut cell. Nobody gets in, so it is nothing worth having."""
    x, y, z = TEMPLATE.middle(cell)
    if number % 3 == 0:
        THINGS.bed(room, (x, y, z), skull=True)
        hanging_chain(room, (x, y + 2, z + 1))
    elif number % 3 == 1:
        THINGS.bed(room, (x, y, z + 1))
        room.put((x, y, z - 1), THINGS.BUCKET)
    else:
        room.skull((x, y, z))
        for at in (z - 1, z + 1):
            hanging_chain(room, (x, y + 1, at))
