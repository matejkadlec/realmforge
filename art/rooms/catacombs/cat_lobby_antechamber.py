"""The catacombs: the antechamber. Here the kin waited on the benches while the coffin went on, and set down what they had
brought."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "cat_lobby_antechamber"
LOOK = load("catacombs/_look").LOOK
THINGS = load("catacombs/_things")
TEMPLATE = load("templates/lobby_antechamber")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["hallway", "t_junction"])
    spots = room.spots
    room.pot(spots["northwest"].pos, "east", "friend", "heart")
    room.pot(spots["southeast"].pos, "west", "mourner", "brewer")
    room.pot(spots["southwest"].pos, "east", "miner")
    THINGS.candles(room, spots["northeast"].pos, 4)
    THINGS.plaque(room, 7, "south", (8, 7, 15))
    room.barrel("north_wall")
    return room
