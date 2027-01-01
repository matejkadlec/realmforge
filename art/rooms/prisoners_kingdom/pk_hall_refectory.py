"""Prisoner's Kingdom: the refectory. Nobody cleared the tables after the last meal. A beam came down on the eastern one
and broke it in two, and the cook's kettle still stands in the hatch."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, box, load

NAME = "pk_hall_refectory"
LOOK = load("prisoners_kingdom/_look").LOOK
THINGS = load("prisoners_kingdom/_things")
TEMPLATE = load("templates/hall_refectory")
BROKEN = range(14, 17)
"""The rows where the eastern table lies in pieces."""


def build() -> Room:
    look = LOOK.for_room(NAME)
    room = TEMPLATE.template(look, NAME)
    room.content(pools=[], tags=["combat", "t_junction"], max_per_layout=2)
    broken_table(room, look.rubble)
    meal(room)
    room.put((11, 2, 1), "minecraft:water_cauldron[level=2]")
    room.put((7, 2, 1), THINGS.STRAW)
    room.skull((1, 1, 25))
    room.pot(room.spots["northwest"].pos, "south", "plenty", "heart")
    room.pot(room.spots["northeast"].pos, "south")
    THINGS.bed(room, (16, 1, 25))
    THINGS.cobwebs(room, 4, 9, stone_only=True)
    room.spawner("west_table_end", "minecraft:zombie", count=5)
    room.spawner("east_table_end", "minecraft:zombie", count=5)
    room.chest("hatch")
    room.barrel("west_wall")
    room.barrel("east_wall", "west")
    room.camera("own-break", (9.5, 2.62, 18.6), (13.4, 1.4, 14.6))
    return room


def broken_table(room: Room, rubble: object) -> None:
    room.carve(box((11, 1, BROKEN[0]), (14, 1, BROKEN[-1])))
    for x, z in ((12, 14), (13, 16)):
        room.put((x, 1, z), rubble)
    room.put((13, 1, 14), "minecraft:polished_granite_slab[type=bottom]")
    room.put((11, 1, 16), "minecraft:polished_granite_slab[type=bottom]")
    THINGS.timber(room, (11, 1, 15), "x", 5)


def meal(room: Room) -> None:
    """Candles burnt down, mugs, and those who never got up again."""
    for x, z, lit in ((5, 8, True), (6, 14, True), (5, 20, False), (12, 8, True), (13, 19, True)):
        room.put((x, 2, z), f"minecraft:candle[candles={2 + z % 2},lit={str(lit).lower()}]")
    for x, z in ((6, 9), (5, 12), (5, 17), (13, 10), (12, 20)):
        room.put((x, 2, z), "minecraft:flower_pot")
    for x, z in ((6, 11), (13, 7), (12, 21)):
        room.skull((x, 2, z))
