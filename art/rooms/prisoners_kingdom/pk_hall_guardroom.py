"""Prisoner's Kingdom: a guardroom of the Old Gaol. The keys still hang on their hooks behind the table, and the bell that
called the watch hangs by the way in. The watch is dead and does not know it."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "pk_hall_guardroom"
LOOK = load("prisoners_kingdom/_look").LOOK
THINGS = load("prisoners_kingdom/_things")
TEMPLATE = load("templates/hall_guardroom")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["combat", "t_junction"], max_per_layout=3)
    furnish(room)
    room.chest("northeast")
    room.barrel("south_wall", "north")
    room.skull((1, 1, 13))
    return room


def furnish(room: Room) -> None:
    """What every guardroom has: the watch in the middle, the keys, the bell, and a meal nobody finished."""
    room.spawner("middle", "minecraft:zombie", count=6)
    for z in (5, 6, 7, 9):
        room.put((13, 2, z), "minecraft:tripwire_hook[facing=west]")
    room.put((13, 1, 10), "minecraft:grindstone[face=floor,facing=west]")
    x, y, z = room.spots["table"].pos
    room.put((x, y, z), "minecraft:candle[candles=3,lit=true]")
    room.put((x, y, z - 1), "minecraft:flower_pot")
    room.skull((x, y, z - 2))
    room.put((4, 3, 7), "minecraft:air")
    room.put((7, 4, 2), "minecraft:bell[attachment=ceiling,facing=north]")
    x, y, z = room.spots["northwest"].pos
    THINGS.bed(room, (x, y, z))
    THINGS.cobwebs(room, 2, 4)
