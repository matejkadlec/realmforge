"""Prisoner's Kingdom: the gate hall of the Old Gaol. Four portcullises hang drawn up since the day nobody was left to
let them down; the guards' table stands on its step, a light on it and the keys on the wall."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "pk_lobby_gate"
LOOK = load("prisoners_kingdom/_look").LOOK
THINGS = load("prisoners_kingdom/_things")
TEMPLATE = load("templates/lobby_gate")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["hallway", "crossing"])
    spots = room.spots
    room.pot(spots["guards_corner"].pos, "south", "archer", "prize")
    room.put((13, 3, 2), "minecraft:candle[candles=3,lit=true]")
    for z in (2, 3):
        room.put((15, 4, z), "minecraft:tripwire_hook[attached=false,facing=west,powered=false]")
    THINGS.bed(room, spots["northwest"].pos, skull=10)
    room.put(spots["southwest"].pos, THINGS.BUCKET)
    x, y, z = spots["southeast"].pos
    room.pot((x, y, z), "west")
    room.skull((x, y, z + 1), 6)
    room.barrel("west_wall")
    THINGS.cobwebs(room, 3, 2)
    return room
