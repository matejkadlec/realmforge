"""``content/mob_loot/`` -> ``data/<namespace>/loot_table/entities/<path>.json``, at the path of the mob's own loot table,
which it replaces because our data pack sits above the mod's (``ordering = "AFTER"`` in ``neoforge.mods.toml``)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from realmforge_tools.content import Content
from realmforge_tools.formats.jsonfmt import dump_json
from realmforge_tools.generate.container_loot import TIER_GEM
from realmforge_tools.generate.mobs import drop_pool
from realmforge_tools.project import RepoPaths
from realmforge_tools.schema.item import entity_loot_table
from realmforge_tools.schema.mob_loot import MobLootDef

PLAYER_KILL = {"condition": "minecraft:killed_by_player"}


def generate(content: Content, paths: RepoPaths) -> dict[Path, bytes]:
    data = paths.mod_generated / "resources" / "data"
    files: dict[Path, bytes] = {}
    for entry in content.mob_loot:
        namespace, path = entity_loot_table(entry.model.entity).split(":", 1)
        files[data / namespace / "loot_table" / f"{path}.json"] = dump_json(loot_table(entry.model))
    return files


def loot_table(mob: MobLootDef) -> dict[str, Any]:
    """One pool per drop, so each rolls on its own, and one for the gem; each only for a player's kill."""
    pools: list[dict[str, Any]] = [dict(drop_pool(drop.item, drop)) for drop in mob.loot]
    if mob.gem is not None:
        gem = {"type": TIER_GEM} | ({"rolls": mob.gem.rolls} if mob.gem.rolls > 1 else {})
        pools.append({"rolls": 1.0, "bonus_rolls": 0.0, "entries": [gem]})
    for pool in pools:
        pool["conditions"] = [PLAYER_KILL, *pool.get("conditions", [])]
    return {
        "type": "minecraft:entity",
        "pools": pools,
        "random_sequence": entity_loot_table(mob.entity),
    }
