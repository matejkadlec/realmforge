"""The Vaulttree of Undervault's groves (RLM-909): the block kinds ``leaves`` and ``sapling``, and the tree they belong to."""

from __future__ import annotations

import json
from typing import Any

import pytest

from realmforge_tools.art import approved
from realmforge_tools.formats.png import decode_rgba
from realmforge_tools.generate import generate_all
from realmforge_tools.generate.textures import placeholder_leaves_texture
from realmforge_tools.problems import ValidationFailed
from realmforge_tools.project import RepoPaths
from realmforge_tools.validate import load_and_validate
from tests.conftest import write

RESOURCES = "mod/src/generated/resources"
ASSETS = f"{RESOURCES}/assets/realmforge"
DATA = f"{RESOURCES}/data"
LEAVES, SAPLING = "realmforge:vaultwood_leaves", "realmforge:vaulttree_sapling"


@pytest.fixture(scope="module")
def files() -> dict[str, bytes]:
    repo = RepoPaths()
    content, _ = load_and_validate(repo)
    return {repo.rel(path): data for path, data in generate_all(content, repo).items()}


def read(files: dict[str, bytes], path: str) -> Any:
    return json.loads(files[path])


def test_leaves_are_twice_as_hard_as_oaks_and_neither_is_fuel(files: dict[str, bytes]) -> None:
    content, _ = load_and_validate(RepoPaths())
    blocks = {entry.model.id: entry.model for entry in content.blocks}
    # Oak's leaves 0.2 (Matěj, 2026-10-26, RLM-450).
    assert blocks["vaultwood_leaves"].hardness == 0.4
    assert blocks["vaulttree_sapling"].hardness == 0
    for registry in ("block", "item"):
        assert read(files, f"{DATA}/minecraft/tags/{registry}/leaves.json")["values"] == [LEAVES]
        assert read(files, f"{DATA}/minecraft/tags/{registry}/saplings.json")["values"] == [SAPLING]
    # Every sapling is fuel but one in this tag.
    assert SAPLING in read(files, f"{DATA}/minecraft/tags/item/non_flammable_wood.json")["values"]


def test_the_models_are_vanillas(files: dict[str, bytes]) -> None:
    assert read(files, f"{ASSETS}/models/block/vaultwood_leaves.json") == {
        "parent": "minecraft:block/leaves",
        "textures": {"all": "realmforge:block/vaultwood_leaves"},
    }
    assert read(files, f"{ASSETS}/items/vaultwood_leaves.json") == {
        "model": {"type": "minecraft:model", "model": "realmforge:block/vaultwood_leaves"}
    }
    assert read(files, f"{ASSETS}/models/block/vaulttree_sapling.json") == {
        "parent": "minecraft:block/cross",
        "textures": {"cross": "realmforge:block/vaulttree_sapling"},
    }
    assert read(files, f"{ASSETS}/models/item/vaulttree_sapling.json") == {
        "parent": "minecraft:item/generated",
        "textures": {"layer0": "realmforge:block/vaulttree_sapling"},
    }
    for block in ("vaultwood_leaves", "vaulttree_sapling"):
        assert read(files, f"{ASSETS}/blockstates/{block}.json") == {
            "variants": {"": {"model": f"realmforge:block/{block}"}}
        }


def test_both_textures_may_have_holes() -> None:
    for kind in ("leaves", "sapling"):
        assert [(t.suffix, t.see_through) for t in approved.BLOCK_TEXTURES[kind]] == [("", True)]
    data = placeholder_leaves_texture("realmforge:test")
    assert data == placeholder_leaves_texture("realmforge:test")
    width, height, pixels = decode_rgba(data)
    assert (width, height) == (16, 16)
    assert {alpha for *_, alpha in pixels} == {0, 255}
    assert 32 <= sum(alpha == 0 for *_, alpha in pixels) <= 96


def test_the_leaves_loot_is_oaks_without_the_apple(files: dict[str, bytes]) -> None:
    first, sticks = read(files, f"{DATA}/realmforge/loot_table/blocks/vaultwood_leaves.json")["pools"]
    whole, sapling = first["entries"][0]["children"]
    assert whole["name"] == LEAVES
    (condition,) = whole["conditions"]
    assert condition["condition"] == "minecraft:any_of"
    shears, silk_touch = condition["terms"]
    assert shears["predicate"] == {"items": "minecraft:shears"}
    assert "minecraft:silk_touch" in json.dumps(silk_touch)
    assert sapling["name"] == SAPLING
    assert sapling["conditions"][1] == {
        "chances": [0.05, 0.0625, 0.083333336, 0.1],
        "condition": "minecraft:table_bonus",
        "enchantment": "minecraft:fortune",
    }
    assert sticks["conditions"] == [{"condition": "minecraft:inverted", "term": condition}]
    (stick,) = sticks["entries"]
    assert stick["name"] == "minecraft:stick" and stick["conditions"][0]["chances"][0] == 0.02
    assert stick["functions"][0]["count"] == {"type": "minecraft:uniform", "max": 2.0, "min": 1.0}
    # The sapling drops itself, as vanilla's.
    (pool,) = read(files, f"{DATA}/realmforge/loot_table/blocks/vaulttree_sapling.json")["pools"]
    assert pool["entries"] == [{"type": "minecraft:item", "name": SAPLING}]


def test_the_sapling_registers_with_its_tree(files: dict[str, bytes]) -> None:
    java = files[
        "mod/src/generated/java/io/github/matejkadlec/realmforge/generated/GeneratedBlocks.java"
    ].decode()
    assert java.count("GroveBlocks.sapling(") == 1
    assert (
        f'properties -> GroveBlocks.sapling("{SAPLING}",\n'
        '                            "realmforge:vaulttree", properties)' in java
    )
    assert 'BlockKinds.create("leaves", properties)' in java


def test_the_tree_is_an_oak_a_log_taller(files: dict[str, bytes]) -> None:
    tree = read(files, f"{DATA}/realmforge/worldgen/configured_feature/vaulttree.json")
    config = tree["config"]
    assert tree["type"] == "minecraft:tree" and config["decorators"] == [] and config["ignore_vines"] is True
    assert config["trunk_placer"] == {
        "type": "minecraft:straight_trunk_placer",
        "base_height": 5,
        "height_rand_a": 2,
        "height_rand_b": 0,
    }
    assert config["trunk_provider"]["state"]["Name"] == "realmforge:vaultwood_log"
    assert config["foliage_provider"]["state"]["Name"] == LEAVES
    (rule,) = config["below_trunk_provider"]["rules"]
    assert rule["if_true"]["blocks"] == "realmforge:vaultgrass_block"
    assert rule["then"]["state"]["Name"] == "realmforge:vaultdirt"
    placed = read(files, f"{DATA}/realmforge/worldgen/placed_feature/vaulttree_checked.json")
    assert placed["feature"] == "realmforge:vaulttree"
    assert placed["placement"][0]["predicate"]["state"]["Name"] == SAPLING
    # It grows through the grove's plants, as oak through vanilla's.
    replaceable = read(files, f"{DATA}/minecraft/tags/block/replaceable_by_trees.json")["values"]
    assert replaceable == ["realmforge:stone_bush", "realmforge:stone_grass", "realmforge:tall_stone_grass"]


HEAD = "id: test_block\nname: {en_us: Test}\n"
TEST_LEAVES = HEAD + "kind: leaves\nhardness: 0.4\n"
TEST_SAPLING = HEAD + "kind: sapling\nhardness: 0\nblast_resistance: 0\n"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (TEST_LEAVES, "need sapling"),
        (TEST_LEAVES + "sapling: realmforge:stone_bush\n", "is of kind plant, and it has to be a sapling"),
        (TEST_LEAVES + "sapling: minecraft:oak_sapling\n", "is not a block of ours"),
        (HEAD + f"hardness: 1\nsapling: {SAPLING}\n", "need sapling"),
        (TEST_SAPLING, "needs tree"),
        (TEST_SAPLING + "tree: realmforge:no_tree\n", "is not a configured feature of content/worldgen/"),
        (TEST_SAPLING + "tree: minecraft:oak\n", "is not a configured feature of content/worldgen/"),
        (HEAD + "hardness: 1\ntree: realmforge:vaulttree\n", "needs tree"),
        (
            TEST_SAPLING.replace("hardness: 0", "hardness: 1", 1) + "tree: realmforge:vaulttree\n",
            "a sapling breaks instantly",
        ),
        (
            TEST_SAPLING + "tree: realmforge:vaulttree\nloose_drop: {item: minecraft:stick, count: [0, 2]}\n",
            "has a loose_drop, not a sapling",
        ),
    ],
)
def test_invalid_leaves_and_saplings_are_rejected(repo: RepoPaths, text: str, expected: str) -> None:
    write(repo.content / "blocks" / "test_block.yaml", text)
    with pytest.raises(ValidationFailed) as excinfo:
        load_and_validate(repo)
    found = [str(problem) for problem in excinfo.value.problems]
    assert any(expected in problem for problem in found), found
