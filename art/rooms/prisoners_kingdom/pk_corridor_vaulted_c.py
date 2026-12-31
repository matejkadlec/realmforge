"""Prisoner's Kingdom, look C, "The Bone Court", in the vaulted corridor: the ribs are ribs, and the ones who built it
are stacked in its corners. Shown beside ``pk_corridor_vaulted`` until Matěj chose the dungeon's look (RLM-814,
question 2)."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "pk_corridor_vaulted_c"
LOOK = load("prisoners_kingdom/_look_c").LOOK
TEMPLATE = load("templates/corridor_vaulted")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    spots = room.spots
    x, y, z = spots["west_first"].pos
    room.put((x, y, z), "minecraft:bone_block[axis=z]")
    room.put((x, y, z - 1), "minecraft:bone_block[axis=z]")
    room.skull((x, y + 1, z), 12)
    x, y, z = spots["east_last"].pos
    room.pot((x, y, z), "west", "skull", "mourner")
    room.skull((1, y, 9), 13)
    return room
