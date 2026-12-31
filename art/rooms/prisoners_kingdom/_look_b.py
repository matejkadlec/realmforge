"""Prisoner's Kingdom, look B, "The Drowned Keep": grey-green tuff that the water has stood in, and copper gone green.

A proposal beside ``_look.py``, shown in the corridor alone until Matěj chose (RLM-814, question 2).
"""

from __future__ import annotations

from realmforge_tools.rooms.kit import Family, Look, Mix, always, low

MOSS = "minecraft:mossy_cobblestone"
TUFF = ("minecraft:tuff_brick_stairs", "minecraft:tuff_brick_slab", "minecraft:tuff_brick_wall")

LOOK = Look(
    name="prisoners_kingdom_b",
    rock="minecraft:tuff",
    wall=Mix("minecraft:tuff_bricks", (MOSS, low(1, 3) * 0.75), seed=3, grain=2.4),
    wall_base=Mix(MOSS, ("minecraft:polished_tuff", always(0.35)), seed=4),
    wall_trim="minecraft:polished_tuff",
    floor="minecraft:polished_tuff",
    floor_alt="minecraft:tuff_bricks",
    floor_border="minecraft:chiseled_tuff_bricks",
    floor_worn=MOSS,
    threshold="minecraft:chiseled_tuff_bricks",
    ceiling="minecraft:tuff_bricks",
    pillar=Family("minecraft:polished_tuff", *TUFF),
    trim=Family(
        "minecraft:polished_tuff",
        "minecraft:polished_tuff_stairs",
        "minecraft:polished_tuff_slab",
        "minecraft:polished_tuff_wall",
    ),
    bars="minecraft:waxed_weathered_copper_bars",
    lantern="minecraft:waxed_weathered_copper_lantern",
    chain="minecraft:waxed_weathered_copper_chain",
    rubble=MOSS,
    accent="minecraft:chiseled_tuff_bricks",
    door=(5, 4),
)
