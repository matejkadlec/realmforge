"""Prisoner's Kingdom: the strongroom of the Old Gaol, where they kept what they took off the prisoners. The guard's
table is still there, his keys on the wall; the one who opened the gate got as far as the step."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "pk_treasure_strongroom"
LOOK = load("prisoners_kingdom/_look").LOOK
TEMPLATE = load("templates/treasure_strongroom")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["treasure", "dead_end"])
    spots = room.spots
    room.pot(spots["niche_west"].pos, "south", "prize", "miner")
    room.pot(spots["niche_east"].pos, "south", "heartbreak", "prize")
    x, y, z = spots["screen_east"].pos
    room.put((x, y, z), "minecraft:dark_oak_slab[type=top]")
    room.put((x, y + 1, z), "minecraft:candle[candles=2,lit=true]")
    room.put((x, y, z + 1), "minecraft:dark_oak_stairs[facing=south,half=bottom]")
    for at in (10, 11):
        room.put((13, 3, at), "minecraft:tripwire_hook[attached=false,facing=west,powered=false]")
    room.skull((8, 1, 6), 9)
    for name in ("niche", "hoard_west", "hoard_east", "guards"):
        room.chest(name)
    room.barrel("guards_barrel")
    room.camera("own-table", (8.4, 2.62, 11.2), (13.0, 2.0, 9.2))
    return room
