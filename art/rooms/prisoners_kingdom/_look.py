"""Prisoner's Kingdom, "The Old Gaol": a prison of brick on granite, held up by dark timber, dry and dusty.

Brick is the colour of every wall and vault, mud where the brick was patched and where the damp of the ground got into it.
Granite is what must not give way: the walls' feet, the door frames, the piers. The beams are oak gone black. The floor
was laid in tiles for a better house and has been walked down to the dirt.
"""

from __future__ import annotations

from realmforge_tools.rooms.kit import Family, Look, Mix, always, low

BRICKS = "minecraft:bricks"

LOOK = Look(
    name="prisoners_kingdom",
    rock="minecraft:packed_mud",
    wall=Mix(
        BRICKS,
        ("minecraft:mud_bricks", low(1, 3.5) * 0.65),
        ("minecraft:packed_mud", always(0.24)),
        seed=1,
        grain=2.2,
    ),
    wall_base="minecraft:granite",
    wall_trim="minecraft:polished_granite",
    floor="minecraft:polished_granite",
    floor_alt="minecraft:terracotta",
    floor_border="minecraft:brown_terracotta",
    floor_worn="minecraft:coarse_dirt",
    threshold="minecraft:brown_terracotta",
    ceiling=BRICKS,
    pillar=Family(
        "minecraft:polished_granite", "minecraft:brick_stairs", "minecraft:brick_slab", "minecraft:brick_wall"
    ),
    trim=Family(
        "minecraft:polished_granite",
        "minecraft:polished_granite_stairs",
        "minecraft:polished_granite_slab",
        "minecraft:granite_wall",
    ),
    rib=Family(
        "minecraft:dark_oak_log",
        "minecraft:dark_oak_stairs",
        "minecraft:dark_oak_slab",
        "minecraft:dark_oak_fence",
    ),
    bars="minecraft:iron_bars",
    lantern="minecraft:lantern",
    rail="minecraft:waxed_exposed_copper_trapdoor",
    rubble=Mix(BRICKS, ("minecraft:coarse_dirt", always(0.4)), seed=2, grain=1),
    accent="minecraft:chiseled_tuff_bricks",
    door=(5, 4),
)
