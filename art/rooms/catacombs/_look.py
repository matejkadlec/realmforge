"""The catacombs under Undervault: Matěj's own stones, as in the treasury and the seal chamber (RLM-750).

Pale vaultstone walls, raw at the foot; dark deepslate for whatever carries or crosses them; siltstone and mottlestone
underfoot between bands of coreslate. The light is soul fire. Nothing here is barred: what an iron grille closes
elsewhere stands behind a screen of stone (``docs/lore/practices.md``).
"""

from __future__ import annotations

from realmforge_tools.rooms.kit import BRICK, POLISHED, Look, Mix, low, shaped

VAULTSTONE = "realmforge:vaultstone"
BRICKS = "realmforge:vaultstone_bricks"

LOOK = Look(
    name="catacombs",
    rock=VAULTSTONE,
    wall=Mix(BRICKS, (VAULTSTONE, low(1, 2.8) * 0.6), seed=11),
    wall_base=VAULTSTONE,
    wall_trim="minecraft:polished_deepslate",
    floor="realmforge:siltstone",
    floor_alt="realmforge:mottlestone",
    floor_border="realmforge:coreslate",
    floor_worn="minecraft:cobbled_deepslate",
    threshold="realmforge:coreslate",
    ceiling="minecraft:deepslate_tiles",
    pillar=shaped("minecraft:polished_deepslate", BRICK),
    trim=BRICK,
    rib=shaped(BRICKS, POLISHED),
    bars="minecraft:deepslate_brick_wall",
    lantern="minecraft:soul_lantern",
    rubble=Mix(VAULTSTONE, ("minecraft:cobbled_deepslate", low(1, 3) * 0.6), seed=12, grain=1),
    accent="realmforge:gatewright_bricks[generated=false,look=stone]",
    door=(5, 4),
)
