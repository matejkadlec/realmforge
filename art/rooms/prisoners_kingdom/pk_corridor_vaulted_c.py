"""Prisoner's Kingdom, look C, "The Bone Court", in the vaulted corridor: the ribs are ribs, the ones who built it are
stacked in its corners, and somebody laid a runner for a king. Shown beside ``pk_corridor_vaulted`` until Matěj chose
the dungeon's look (RLM-814, question 2)."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, box, load, speck

NAME = "pk_corridor_vaulted_c"
LOOK = load("prisoners_kingdom/_look_c").LOOK
TEMPLATE = load("templates/corridor_vaulted")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    runner = [pos for pos in sorted(box((2, 1, 1), (4, 1, 11))) if pos[0] == 3 or speck(pos, 9) > 0.3]
    room.fill(runner, "minecraft:red_carpet", "air")
    spots = room.spots
    x, y, z = spots["west_first"].pos
    room.put((x, y, z), "minecraft:bone_block[axis=z]")
    room.put((x, y, z - 1), "minecraft:bone_block[axis=z]")
    room.skull((x, y + 1, z), 5)
    room.put((x, y + 1, z - 1), "minecraft:white_candle[candles=3,lit=true]")
    x, y, z = spots["east_last"].pos
    room.pot((x, y, z), "west", "skull", "mourner")
    room.skull((1, y, 9), 3)
    room.put((1, y, 8), "minecraft:white_candle[candles=2,lit=true]")
    return room
