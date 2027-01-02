"""The stone arena: the armoury. Whoever came without a weapon took one of stone from these racks; what was blunted
was ground and straightened in the middle of the room."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "arena_side_armory"
LOOK = load("stone_arena/_look").LOOK
THINGS = load("stone_arena/_things")
TEMPLATE = load("templates/side_armory")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["combat", "curved"])
    spots = room.spots
    THINGS.rack(room, spots["north_bay"].pos, "south", ("axe", None, "hammer", None, "mace"))
    THINGS.rack(room, spots["northwest_bay"].pos, "east", ("hammer", None, "axe"))
    THINGS.rack(room, spots["southwest_bay"].pos, "east", ("axe", None, "mace"))
    room.put(spots["north_stand"].pos, "minecraft:grindstone[face=floor,facing=east]")
    room.put(spots["south_stand"].pos, "minecraft:anvil[facing=north]")
    room.chest("northeast")
    room.barrel("southeast", "west")
    return room
