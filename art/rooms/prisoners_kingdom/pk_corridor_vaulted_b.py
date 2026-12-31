"""Prisoner's Kingdom, look B, "The Drowned Keep", in the vaulted corridor: the water left moss on the walls, silt on
the floor, a drain that no longer keeps up and a cauldron that still catches what drips. Shown beside
``pk_corridor_vaulted`` until Matěj chose the dungeon's look (RLM-814, question 2)."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "pk_corridor_vaulted_b"
LOOK = load("prisoners_kingdom/_look_b").LOOK
TEMPLATE = load("templates/corridor_vaulted")
CARPET = "minecraft:moss_carpet"
GRATE = "minecraft:waxed_weathered_copper_grate"


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    spots = room.spots
    room.put(spots["west_first"].pos, "minecraft:water_cauldron[level=3]")
    x, y, z = spots["east_last"].pos
    room.skull((x, y, z), 11)
    room.put((x, y, z - 1), CARPET)
    room.put((x, y + 2, z), f"{LOOK.chain}[axis=y]")
    room.put((x, y + 1, z), f"{LOOK.chain}[axis=y]")
    room.fill([(1, y, 7), (1, y, 8)], GRATE)
    room.fill([(2, y, 7), (2, y, 8), (1, y, 9), (5, y, 4)], CARPET)
    return room
