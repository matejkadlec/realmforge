"""Loot of mobs that are not ours (content/mob_loot/, RLM-985): validation, the generated loot table, and the load order
that lets our files replace another mod's."""

from __future__ import annotations

import json
import tomllib

import pytest
from pydantic import ValidationError

from realmforge_tools.content import load_content
from realmforge_tools.generate import mob_loot
from realmforge_tools.problems import ValidationFailed
from realmforge_tools.project import REPO_ROOT, RepoPaths
from realmforge_tools.schema.mob_loot import MobLootDef
from realmforge_tools.validate import load_and_validate
from tests.conftest import write

PLAYER_KILL = {"condition": "minecraft:killed_by_player"}
MODS_TOML = REPO_ROOT / "mod/src/main/templates/META-INF/neoforge.mods.toml"
LOOT = "loot: [{item: minecraft:stick}]"


def test_the_invoker_drops_emeralds_and_a_treasure_chests_gem() -> None:
    repo = RepoPaths()
    files = mob_loot.generate(load_content(repo), repo)
    path = repo.mod_generated / "resources/data/illagerinvasion/loot_table/entities/invoker.json"
    table = json.loads(files[path])
    emeralds, gem = table["pools"]
    assert emeralds["entries"][0]["name"] == "minecraft:emerald"
    assert gem["entries"] == [{"type": "realmforge:tier_gem", "rolls": 3}]
    assert gem["conditions"] == emeralds["conditions"] == [PLAYER_KILL]
    assert table["random_sequence"] == "illagerinvasion:entities/invoker"


def test_a_drops_chance_joins_the_player_kill() -> None:
    mob = MobLootDef.model_validate(
        {
            "id": "witch",
            "entity": "minecraft:witch",
            "loot": [{"item": "minecraft:stick", "chance_percent": 50}],
            "gem": {},
        }
    )
    drop, gem = mob_loot.loot_table(mob)["pools"]
    assert drop["conditions"] == [PLAYER_KILL, {"condition": "minecraft:random_chance", "chance": 0.5}]
    assert gem["entries"] == [{"type": "realmforge:tier_gem"}]


@pytest.mark.parametrize(
    ("entity", "loot", "message"),
    [
        ("realmforge:hewn_sentinel", LOOT, "realmforge:hewn_sentinel is ours"),
        ("illagerinvasion:nobody", LOOT, "illagerinvasion:nobody"),
        ("illagerinvasion:hatchet", LOOT, "has no loot table illagerinvasion:entities/hatchet"),
        ("illagerinvasion:invoker", LOOT, "already replaces the loot of illagerinvasion:invoker"),
        ("minecraft:witch", "loot: [{item: minecraft:nope}]", "minecraft:nope"),
    ],
)
def test_a_replaced_loot_is_checked(repo: RepoPaths, entity: str, loot: str, message: str) -> None:
    write(repo.content / "mob_loot/test.yaml", f"id: test\nentity: {entity}\n{loot}\n")
    with pytest.raises(ValidationFailed) as excinfo:
        load_and_validate(repo)
    assert any(message in str(problem) for problem in excinfo.value.problems), excinfo.value.problems


def test_a_replaced_loot_drops_something() -> None:
    with pytest.raises(ValidationError, match="loot or gem is required"):
        MobLootDef.model_validate({"id": "witch", "entity": "minecraft:witch"})


def test_our_data_loads_after_every_mod_whose_files_it_replaces() -> None:
    """FML sorts the mods' data packs by these edges; without one the other mod's file may win."""
    content = load_content(RepoPaths())
    named = [recipe for entry in content.recipe_removals for recipe in entry.model.recipes]
    named += [entry.model.entity for entry in content.mob_loot]
    dependencies = tomllib.loads(MODS_TOML.read_text(encoding="utf-8"))["dependencies"]["realmforge"]
    after = {dependency["modId"] for dependency in dependencies if dependency["ordering"] == "AFTER"}
    assert {name.split(":", 1)[0] for name in named} - {"minecraft"} <= after
