"""The catacombs: the passage of the upright dead. Four stand in their alcoves as they stood at work; the fifth place was
kept for somebody who never came, and his kin left a pot and candles in it."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "cat_corridor_alcoves"
LOOK = load("catacombs/_look").LOOK
THINGS = load("catacombs/_things")
TEMPLATE = load("templates/corridor_alcoves")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["hallway", "straight"])
    spots = room.spots
    for where in ("north_west", "north_east", "middle_west", "south_west"):
        THINGS.standing_coffin(room, spots[where].pos)
    x, y, z = spots["middle_east"].pos
    room.pot((x, y, z), "west", "friend", "mourner")
    THINGS.candles(room, (x, y, z - 1), 3)
    THINGS.candles(room, (x, y, z + 1), 1)
    room.barrel("south_east_side")
    return room
