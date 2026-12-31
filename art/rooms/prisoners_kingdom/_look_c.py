"""Prisoner's Kingdom, look C, "The Bone Court": pale calcite and diorite under ribs of bone, on a foot of old mud brick.

A proposal beside ``_look.py``, shown in the corridor alone until Matěj chose (RLM-814, question 2).
"""

from __future__ import annotations

from realmforge_tools.rooms.kit import Family, Look, Mix, always, low

MUD = "minecraft:mud_bricks"
DIORITE = ("minecraft:polished_diorite_stairs", "minecraft:polished_diorite_slab", "minecraft:diorite_wall")
MUD_SHAPES = ("minecraft:mud_brick_stairs", "minecraft:mud_brick_slab", "minecraft:mud_brick_wall")

LOOK = Look(
    name="prisoners_kingdom_c",
    rock="minecraft:calcite",
    wall=Mix("minecraft:calcite", (MUD, low(1, 3) * 0.6), seed=5, grain=2.4),
    wall_base=MUD,
    wall_trim="minecraft:polished_diorite",
    floor=MUD,
    floor_alt="minecraft:packed_mud",
    floor_border="minecraft:polished_diorite",
    floor_worn="minecraft:coarse_dirt",
    threshold="minecraft:polished_diorite",
    ceiling=Mix("minecraft:calcite", (MUD, always(0.1)), seed=6),
    pillar=Family("minecraft:bone_block", *DIORITE),
    trim=Family(MUD, *MUD_SHAPES),
    rib=Family("minecraft:bone_block", *DIORITE),
    bars="minecraft:iron_bars",
    lantern="minecraft:lantern",
    rubble=Mix("minecraft:calcite", ("minecraft:bone_block", always(0.35)), seed=7, grain=1),
    accent="minecraft:bone_block",
    door=(5, 4),
)
