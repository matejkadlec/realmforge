"""The stone arena: the prizes, behind a screen of stone. In the niches stand the weapons that were given to whoever
passed."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, box, load

NAME = "arena_treasure_strongroom"
LOOK = load("stone_arena/_look").LOOK
THINGS = load("stone_arena/_things")
TEMPLATE = load("templates/treasure_strongroom")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["treasure", "dead_end"])
    spots = room.spots
    for x in (3, 11):
        room.carve(box((x, 2, TEMPLATE.SCREEN), (x, 3, TEMPLATE.SCREEN)))
    for x in (5, 9):
        room.carve(box((x, 1, TEMPLATE.SCREEN - 1), (x, 3, TEMPLATE.SCREEN - 1)))
    THINGS.weapon(room, spots["niche_west"].pos, "hammer", "south")
    THINGS.weapon(room, spots["niche_east"].pos, "axe", "south")
    for x, facing in ((1, "east"), (13, "west")):
        THINGS.banner(room, (x, 4, 9), facing)
    for name in ("niche", "hoard_east", "guards"):
        room.chest(name)
    return room
