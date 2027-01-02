"""The catacombs: the room where the dead were made ready. The mason cut the coffin in the same room, and his tools lie
where he put them down; the last coffin is still on the table."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "cat_side_embalmers_room"
LOOK = load("catacombs/_look").LOOK
THINGS = load("catacombs/_things")
TEMPLATE = load("templates/side_embalmers_room")
SHELF_CHESTS = {(1, 4, 5): "east", (1, 4, 9): "east", (7, 4, 1): "south"}
"""The places on the boards where a chest may stand instead of the one on the floor: a run keeps one of the four."""


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["combat", "curved"], containers={"chests": {1: 100}})
    spots = room.spots
    room.put((5, 2, 7), "minecraft:chiseled_tuff_bricks")
    for z in (8, 9):
        room.put((5, 2, z), "minecraft:polished_tuff")
        room.put((5, 3, z), "minecraft:polished_tuff_slab[type=bottom]")
    THINGS.candles(room, (6, 2, 6), 3)
    jars(room)
    room.put((11, 1, 2), "minecraft:water_cauldron[level=2]")
    room.put(spots["wall_table"].pos, "minecraft:stonecutter[facing=south]")
    room.put((8, 2, 2), "minecraft:grindstone[face=floor,facing=east]")
    THINGS.candles(room, (6, 2, 2), 2)
    room.chest("southeast")
    for pos, facing in SHELF_CHESTS.items():
        room.chest(pos, facing)
    room.barrel("northwest")
    return room


def jars(room: Room) -> None:
    """What goes into the coffin with the dead, on the boards of the niches and under them."""
    for (x, y, z), facing, sherds in (
        ((1, 2, 4), "east", ("heart", "friend")),
        ((1, 4, 3), "east", ("brewer",)),
        ((1, 4, 10), "east", ("brewer", "heart")),
        ((1, 2, 11), "east", ()),
        ((6, 4, 1), "south", ("friend",)),
    ):
        room.pot((x, y, z), facing, *sherds)
