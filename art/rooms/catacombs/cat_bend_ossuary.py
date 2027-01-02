"""The catacombs: the ossuary. When the halls were full, the oldest bones were moved to these shelves, each skull with its
face to the way. Many places are empty, and on some board stands a chest with what was kept for the dead: one in every
run, now and then two, never where it stood the last time."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "cat_bend_ossuary"
LOOK = load("catacombs/_look").LOOK
THINGS = load("catacombs/_things")
TEMPLATE = load("templates/bend_ossuary")
SKULLS = ((1, 2, 6), (1, 4, 3), (1, 2, 2), (3, 4, 1), (5, 2, 1))
POTS = {(1, 2, 3): "skull", (6, 2, 1): "friend"}
CANDLES = {(2, 2, 1): 1, (5, 4, 1): 3}
CHESTS = ((1, 4, 6), (1, 2, 5), (1, 4, 5), (3, 2, 1), (6, 4, 1))
"""The places a chest may stand in. The two upper ones in the corner stay empty: the vault before them is too low for a
lid."""
KEPT = {1: 70, 2: 30}
"""How many of them a run keeps, in percent."""


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["hallway", "curved"], containers={"chests": KEPT})
    for pos in SKULLS:
        room.skull(pos)
    for pos, sherd in POTS.items():
        room.pot(pos, side(pos), sherd)
    for pos, count in CANDLES.items():
        THINGS.candles(room, pos, count)
    for pos in CHESTS:
        room.chest(pos, side(pos))
    return room


def side(pos: tuple[int, int, int]) -> str:
    """Which way the front of something on the shelves looks: along the west wall to the east, else to the south."""
    return "east" if pos[0] == 1 else "south"
