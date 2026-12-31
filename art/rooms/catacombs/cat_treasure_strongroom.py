"""The catacombs: the strongroom, where the Gatewrights laid by what the forge still needed. A screen of stone, no
grille, and no gate: whoever came down here was trusted."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, box, load

NAME = "cat_treasure_strongroom"
LOOK = load("catacombs/_look").LOOK
THINGS = load("catacombs/_things")
TEMPLATE = load("templates/treasure_strongroom")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["treasure", "dead_end"])
    for x in (3, 11):
        THINGS.openwork(room, box((x, 2, TEMPLATE.SCREEN), (x, 3, TEMPLATE.SCREEN)))
    for x in (5, 9):
        THINGS.openwork(room, box((x, 1, TEMPLATE.SCREEN - 1), (x, 3, TEMPLATE.SCREEN - 1)))
    THINGS.sign(room, 0, "north", (2, 6, 1))
    THINGS.sign(room, 4, "north", (10, 6, 1))
    spots = room.spots
    for name, sherds in (("niche_west", ("friend", "prize")), ("niche_east", ("miner", "friend"))):
        x, y, z = spots[name].pos
        room.pot((x, y, z), "south", *sherds)
        THINGS.candles(room, (x - 1 if x < 7 else x + 1, y, z), 3)
    x, y, z = spots["screen_east"].pos
    room.pot((x, y, z), "south", "brewer", "friend")
    # The best piece stands before its niche, which is left to the lights.
    THINGS.candles(room, spots["niche"].pos, 4)
    for name in ("step_middle", "back_west", "screen_west"):
        room.chest(name)
    return room
