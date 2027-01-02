"""The ground and the plants of Undervault's groves as block kinds (RLM-908): ``vaultgrass``, ``plant`` and
``double_plant``, with their models, placeholders and loot."""

from __future__ import annotations

import json
from typing import Any

import pytest

from realmforge_tools.art import approved
from realmforge_tools.formats.png import decode_rgba
from realmforge_tools.generate import generate_all
from realmforge_tools.generate.textures import placeholder_plant_texture
from realmforge_tools.problems import ValidationFailed
from realmforge_tools.project import RepoPaths
from realmforge_tools.rooms.block_states import is_full
from realmforge_tools.validate import load_and_validate
from tests.conftest import write

RESOURCES = "mod/src/generated/resources"
ASSETS = f"{RESOURCES}/assets/realmforge"
DATA = f"{RESOURCES}/data"
SHEARS = {"condition": "minecraft:match_tool", "predicate": {"items": "minecraft:shears"}}


@pytest.fixture(scope="module")
def files() -> dict[str, bytes]:
    repo = RepoPaths()
    content, _ = load_and_validate(repo)
    return {repo.rel(path): data for path, data in generate_all(content, repo).items()}


def read(files: dict[str, bytes], path: str) -> Any:
    return json.loads(files[path])


def loot(files: dict[str, bytes], block: str) -> list[dict[str, Any]]:
    return read(files, f"{DATA}/realmforge/loot_table/blocks/{block}.json")["pools"]


def test_the_soil_is_twice_as_hard_as_vanillas_and_no_dirt(files: dict[str, bytes]) -> None:
    content, _ = load_and_validate(RepoPaths())
    blocks = {entry.model.id: entry.model for entry in content.blocks}
    # Vanilla's grass block 0.6 and dirt 0.5 (Matěj, 2026-10-26, RLM-450).
    assert (blocks["vaultgrass_block"].hardness, blocks["vaultdirt"].hardness) == (1.2, 1.0)
    soil = ["realmforge:vaultdirt", "realmforge:vaultgrass_block"]
    assert read(files, f"{DATA}/realmforge/tags/block/grove_soil.json")["values"] == soil
    assert set(soil) <= set(read(files, f"{DATA}/minecraft/tags/block/mineable/shovel.json")["values"])
    for path, data in files.items():
        if "/data/minecraft/tags/block/" in path and "mineable" not in path:
            assert not set(soil) & set(json.loads(data)["values"]), path


def test_the_grass_block_has_three_faces_and_a_plant_is_a_cross(files: dict[str, bytes]) -> None:
    name = "realmforge:block/vaultgrass_block"
    assert read(files, f"{ASSETS}/models/block/vaultgrass_block.json") == {
        "parent": "minecraft:block/cube_bottom_top",
        "textures": {"top": f"{name}_top", "side": f"{name}_side", "bottom": f"{name}_bottom"},
    }
    for plant in ("stone_grass", "stone_bush", "tall_stone_grass_top", "tall_stone_grass_bottom"):
        assert read(files, f"{ASSETS}/models/block/{plant}.json") == {
            "parent": "minecraft:block/cross",
            "textures": {"cross": f"realmforge:block/{plant}"},
        }
    assert read(files, f"{ASSETS}/blockstates/tall_stone_grass.json")["variants"] == {
        "half=lower": {"model": "realmforge:block/tall_stone_grass_bottom"},
        "half=upper": {"model": "realmforge:block/tall_stone_grass_top"},
    }
    # In the hand a plant is its flat texture, a tall one its top, as vanilla's.
    for plant, suffix in {"stone_grass": "", "stone_bush": "", "tall_stone_grass": "_top"}.items():
        assert read(files, f"{ASSETS}/items/{plant}.json")["model"]["model"] == f"realmforge:item/{plant}"
        assert read(files, f"{ASSETS}/models/item/{plant}.json") == {
            "parent": "minecraft:item/generated",
            "textures": {"layer0": f"realmforge:block/{plant}{suffix}"},
        }


def test_a_plants_placeholder_is_blades_on_a_transparent_ground() -> None:
    for half in ("", "top", "bottom"):
        data = placeholder_plant_texture("realmforge:test", half)
        assert data == placeholder_plant_texture("realmforge:test", half)
        width, height, pixels = decode_rgba(data)
        assert (width, height) == (16, 16)
        assert {alpha for *_, alpha in pixels} == {0, 255}
        drawn = sum(alpha == 255 for *_, alpha in pixels)
        assert 16 <= drawn <= 128, half
    assert placeholder_plant_texture("realmforge:test") != placeholder_plant_texture("realmforge:other")

    # A tall plant's blades go on from its lower half into its upper one.
    def row(half: str, y: int) -> set[int]:
        pixels = decode_rgba(placeholder_plant_texture("realmforge:test", half))[2]
        return {x for x in range(16) if pixels[16 * y + x][3]}

    bottom = row("bottom", 0)
    assert row("top", 15) and all({x - 1, x, x + 1} & bottom for x in row("top", 15))
    # Every plant stands on the ground.
    assert row("", 15) and row("bottom", 15)


def test_only_the_plants_textures_may_have_holes() -> None:
    table = approved.BLOCK_TEXTURES
    assert [(t.suffix, t.see_through) for t in table["vaultgrass"]] == [
        ("_top", False),
        ("_side", False),
        ("_bottom", False),
    ]
    assert [(t.suffix, t.see_through) for t in table["plant"]] == [("", True)]
    assert [(t.suffix, t.see_through) for t in table["double_plant"]] == [("_top", True), ("_bottom", True)]


def test_loot_has_vanillas_shape(files: dict[str, bytes]) -> None:
    (pool,) = loot(files, "vaultgrass_block")
    silk, dirt = pool["entries"][0]["children"]
    assert silk["name"] == "realmforge:vaultgrass_block" and "silk_touch" in json.dumps(silk["conditions"])
    assert dirt["name"] == "realmforge:vaultdirt"
    assert dirt["conditions"] == [{"condition": "minecraft:survives_explosion"}]

    (pool,) = loot(files, "stone_grass")
    (sheared,) = pool["entries"][0]["children"]
    assert sheared == {"type": "minecraft:item", "conditions": [SHEARS], "name": "realmforge:stone_grass"}

    (pool,) = loot(files, "stone_bush")
    sheared, loose = pool["entries"][0]["children"]
    assert (sheared["name"], sheared["conditions"]) == ("realmforge:stone_bush", [SHEARS])
    assert loose["name"] == "minecraft:stick"
    assert loose["functions"][0]["count"] == {"type": "minecraft:uniform", "max": 2.0, "min": 0.0}

    lower, upper = loot(files, "tall_stone_grass")
    for pool, half, offset in ((lower, "lower", 1), (upper, "upper", -1)):
        here, there = pool["conditions"]
        assert here["properties"] == {"half": half} and there["offsetY"] == offset
        (sheared,) = pool["entries"][0]["children"]
        assert (sheared["name"], sheared["conditions"]) == ("realmforge:stone_grass", [SHEARS])
        assert sheared["functions"][0]["count"] == 2.0


def test_the_room_checks_know_which_of_them_is_a_cube() -> None:
    content, _ = load_and_validate(RepoPaths())
    for entry in content.blocks:
        if entry.model.kind in ("vaultgrass", "plant", "double_plant", "leaves", "sapling"):
            assert is_full(f"realmforge:{entry.model.id}") == (entry.model.kind == "vaultgrass")


PLANT = "id: test_plant\nname: {en_us: Test}\nkind: plant\nhardness: 0\nblast_resistance: 0\n"
TALL = PLANT.replace("kind: plant", "kind: double_plant").replace("test_plant", "test_tall")
CUBE = "id: test_cube\nname: {en_us: Test}\nhardness: 1\n"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (PLANT.replace("hardness: 0", "hardness: 1", 1), "a plant breaks instantly"),
        (PLANT.replace("blast_resistance: 0", "blast_resistance: 1"), "a plant breaks instantly"),
        (PLANT + "tool: hoe\n", "a plant breaks instantly"),
        (PLANT + "loose_drop: {item: minecraft:no_stick, count: [0, 2]}\n", "unknown"),
        (PLANT + "loose_drop: {item: minecraft:stick, count: [2, 1]}\n", "count is [lowest, highest]"),
        (PLANT + "loose_drop: {item: minecraft:stick, count: [0, 0]}\n", "count is [lowest, highest]"),
        (CUBE + "loose_drop: {item: minecraft:stick, count: [0, 2]}\n", "has a loose_drop, not a simple"),
        (TALL, "needs short_plant"),
        (PLANT + "short_plant: realmforge:stone_grass\n", "needs short_plant"),
        (TALL + "short_plant: realmforge:vaultdirt\n", "is of kind simple, and it has to be a plant"),
        (TALL + "short_plant: minecraft:short_grass\n", "is not a block of ours"),
        (CUBE + "kind: vaultgrass\n", "the game uses one vaultgrass block"),
    ],
)
def test_invalid_grove_blocks_are_rejected(repo: RepoPaths, text: str, expected: str) -> None:
    write(repo.content / "blocks" / f"{text.split()[1]}.yaml", text)
    with pytest.raises(ValidationFailed) as excinfo:
        load_and_validate(repo)
    found = [str(problem) for problem in excinfo.value.problems]
    assert any(expected in problem for problem in found), found


def test_the_grass_block_needs_its_dirt_and_grasses(repo: RepoPaths) -> None:
    (repo.content / "blocks" / "vaultdirt.yaml").unlink()
    with pytest.raises(ValidationFailed) as excinfo:
        load_and_validate(repo)
    assert any("needs the block vaultdirt of kind simple" in str(p) for p in excinfo.value.problems)
