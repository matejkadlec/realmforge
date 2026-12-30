"""A custom stone's Bricks family (RLM-619): ``brick_family: true`` makes seven blocks, their models, loot, tags and
recipes, as vanilla 26.1.2 has them for Stone."""

from __future__ import annotations

import json
from typing import Any

import pytest

from realmforge_tools.formats.png import decode_rgba
from realmforge_tools.generate import generate_all
from realmforge_tools.problems import ValidationFailed
from realmforge_tools.project import RepoPaths
from realmforge_tools.schema.brick_family import FAMILY, FamilyBlockDef, member_id
from realmforge_tools.validate import load_and_validate
from tests.conftest import write

RESOURCES = "mod/src/generated/resources"
ASSETS = f"{RESOURCES}/assets/realmforge"
DATA = f"{RESOURCES}/data"
JAVA = "mod/src/generated/java/io/github/matejkadlec/realmforge/generated/GeneratedBlocks.java"
STONE = (
    "id: test_rock\n"
    "name: {en_us: Test Rock}\n"
    "hardness: 4.5\n"
    "blast_resistance: 7\n"
    "tool: pickaxe\n"
    "requires_tool: true\n"
    "sound: tuff\n"
    "map_color: color_light_gray\n"
    "brick_family: true\n"
    "creative_tabs: [minecraft:natural_blocks]\n"
)
ROCK, BRICKS = "realmforge:test_rock", "realmforge:test_rock_bricks"
SLAB = "realmforge:test_rock_brick_slab"


def problems_for(repo: RepoPaths) -> list[str]:
    with pytest.raises(ValidationFailed) as excinfo:
        load_and_validate(repo)
    return [str(p) for p in excinfo.value.problems]


@pytest.fixture
def files(repo: RepoPaths) -> dict[str, bytes]:
    write(repo.content / "blocks" / "test_rock.yaml", STONE)
    content, _ = load_and_validate(repo)
    return {repo.rel(path): data for path, data in generate_all(content, repo).items()}


def read(files: dict[str, bytes], path: str) -> Any:
    return json.loads(files[path])


def test_every_stone_of_the_repository_has_its_family() -> None:
    content, universe = load_and_validate(RepoPaths())
    stones = [entry.model for entry in content.blocks if entry.model.is_stone]
    assert [stone.id for stone in stones] == ["coreslate", "mottlestone", "siltstone", "vaultstone"]
    for stone in stones:
        for part in FAMILY:
            block = f"realmforge:{member_id(stone.id, part)}"
            assert universe.contains("minecraft:block", block) and universe.contains("minecraft:item", block)


def test_a_family_takes_its_stones_properties_and_vanillas_names(repo: RepoPaths) -> None:
    write(repo.content / "blocks" / "test_rock.yaml", STONE)
    content, _ = load_and_validate(repo)
    blocks = [entry.model for entry in content.blocks]
    at = [block.id for block in blocks].index("test_rock")
    family = blocks[at + 1 : at + 1 + len(FAMILY)]
    assert [(block.id, block.name.en_us) for block in family] == [
        ("test_rock_bricks", "Test Rock Bricks"),
        ("cracked_test_rock_bricks", "Cracked Test Rock Bricks"),
        ("test_rock_brick_stairs", "Test Rock Brick Stairs"),
        ("test_rock_brick_slab", "Test Rock Brick Slab"),
        ("test_rock_brick_wall", "Test Rock Brick Wall"),
        ("chiseled_test_rock_bricks", "Chiseled Test Rock Bricks"),
        ("mossy_test_rock_bricks", "Mossy Test Rock Bricks"),
    ]
    for block in family:
        assert isinstance(block, FamilyBlockDef)
        assert (block.hardness, block.blast_resistance, block.tool, block.requires_tool) == (
            4.5,
            7,
            "pickaxe",
            True,
        )
        assert (block.sound, block.map_color) == ("tuff", "color_light_gray")
        assert block.creative_tabs == ["minecraft:building_blocks"]


def test_the_shapes_are_vanillas_blocks_registered_after_their_bricks(files: dict[str, bytes]) -> None:
    java = files[JAVA].decode()
    assert "new StairBlock(TEST_ROCK_BRICKS.get().defaultBlockState(), properties)" in java
    assert java.index('"test_rock_bricks"') < java.index('"test_rock_brick_stairs"')
    slab = java.split('registerBlock("test_rock_brick_slab"')[1].split(";")[0]
    assert "SlabBlock::new" in slab and "forceSolidOn" not in slab
    wall = java.split('registerBlock("test_rock_brick_wall"')[1].split(";")[0]
    assert "WallBlock::new" in wall and ".forceSolidOn()" in wall


def test_the_shapes_show_the_bricks_as_vanillas_do(files: dict[str, bytes]) -> None:
    stairs = read(files, f"{ASSETS}/blockstates/test_rock_brick_stairs.json")["variants"]
    model = "realmforge:block/test_rock_brick_stairs"
    # Vanilla's stone_brick_stairs.json, one state of each kind of turn.
    assert len(stairs) == 40
    assert stairs["facing=east,half=bottom,shape=straight"] == {"model": model}
    assert stairs["facing=north,half=bottom,shape=inner_left"] == {
        "model": f"{model}_inner",
        "uvlock": True,
        "y": 180,
    }
    assert stairs["facing=east,half=bottom,shape=outer_left"] == {
        "model": f"{model}_outer",
        "uvlock": True,
        "y": 270,
    }
    assert stairs["facing=east,half=top,shape=inner_right"] == {
        "model": f"{model}_inner",
        "uvlock": True,
        "x": 180,
        "y": 90,
    }
    assert read(files, f"{ASSETS}/blockstates/test_rock_brick_slab.json") == {
        "variants": {
            "type=bottom": {"model": "realmforge:block/test_rock_brick_slab"},
            "type=double": {"model": "realmforge:block/test_rock_bricks"},
            "type=top": {"model": "realmforge:block/test_rock_brick_slab_top"},
        }
    }
    wall = read(files, f"{ASSETS}/blockstates/test_rock_brick_wall.json")["multipart"]
    assert len(wall) == 9 and wall[0]["when"] == {"up": "true"}
    assert read(files, f"{ASSETS}/models/block/test_rock_brick_wall_post.json") == {
        "parent": "minecraft:block/template_wall_post",
        "textures": {"wall": "realmforge:block/test_rock_bricks"},
    }
    item = read(files, f"{ASSETS}/items/test_rock_brick_wall.json")
    assert item["model"]["model"] == "realmforge:block/test_rock_brick_wall_inventory"
    # Every model a blockstate or an item names exists.
    for path in [p for p in files if p.startswith((f"{ASSETS}/blockstates/", f"{ASSETS}/items/"))]:
        if "test_rock" in path:
            for name in _models_named(read(files, path)):
                assert f"{ASSETS}/models/{name.removeprefix('realmforge:')}.json" in files, (path, name)


def _models_named(node: Any) -> list[str]:
    if isinstance(node, dict):
        own = [node["model"]] if isinstance(node.get("model"), str) else []
        return own + [name for value in node.values() for name in _models_named(value)]
    return [name for value in node for name in _models_named(value)] if isinstance(node, list) else []


def test_the_shapes_are_in_vanillas_tags(files: dict[str, bytes]) -> None:
    for shape, tag in (("slab", "slabs"), ("stairs", "stairs"), ("wall", "walls")):
        for registry in ("block", "item"):
            values = read(files, f"{DATA}/minecraft/tags/{registry}/{tag}.json")["values"]
            assert f"realmforge:test_rock_brick_{shape}" in values
    pickaxe = read(files, f"{DATA}/minecraft/tags/block/mineable/pickaxe.json")["values"]
    assert {f"realmforge:{member_id('test_rock', part)}" for part in FAMILY} <= set(pickaxe)


def test_a_double_slab_drops_two(files: dict[str, bytes]) -> None:
    loot = read(files, f"{DATA}/realmforge/loot_table/blocks/test_rock_brick_slab.json")
    double, decay = loot["pools"][0]["entries"][0]["functions"]
    assert double["count"] == 2 and double["conditions"][0]["properties"] == {"type": "double"}
    assert decay == {"function": "minecraft:explosion_decay"}


def test_the_family_has_every_recipe_vanillas_stone_bricks_have(files: dict[str, bytes]) -> None:
    folder = f"{DATA}/realmforge/recipe/"
    recipes = {
        path.removeprefix(folder).removesuffix(".json"): json.loads(data)
        for path, data in files.items()
        if path.startswith(folder) and "test_rock" in path
    }

    def shaped(pattern: list[str], ingredient: str, result: dict[str, Any], category: str) -> dict[str, Any]:
        return {
            "type": "minecraft:crafting_shaped",
            "category": category,
            "key": {"#": ingredient},
            "pattern": pattern,
            "result": result,
        }

    def cut(ingredient: str, result: dict[str, Any]) -> dict[str, Any]:
        return {"type": "minecraft:stonecutting", "ingredient": ingredient, "result": result}

    def mossy(moss: str) -> dict[str, Any]:
        return {
            "type": "minecraft:crafting_shapeless",
            "category": "building",
            "group": "mossy_test_rock_bricks",
            "ingredients": [BRICKS, moss],
            "result": {"id": "realmforge:mossy_test_rock_bricks"},
        }

    stairs, wall = "realmforge:test_rock_brick_stairs", "realmforge:test_rock_brick_wall"
    chiseled = "realmforge:chiseled_test_rock_bricks"
    assert recipes == {
        "test_rock_bricks": shaped(["##", "##"], ROCK, {"count": 4, "id": BRICKS}, "building"),
        "test_rock_bricks_from_test_rock_stonecutting": cut(ROCK, {"id": BRICKS}),
        "test_rock_brick_stairs": shaped(
            ["#  ", "## ", "###"], BRICKS, {"count": 4, "id": stairs}, "building"
        ),
        "test_rock_brick_stairs_from_test_rock_stonecutting": cut(ROCK, {"id": stairs}),
        "test_rock_brick_stairs_from_test_rock_bricks_stonecutting": cut(BRICKS, {"id": stairs}),
        "test_rock_brick_slab": shaped(["###"], BRICKS, {"count": 6, "id": SLAB}, "building"),
        "test_rock_brick_slab_from_test_rock_stonecutting": cut(ROCK, {"count": 2, "id": SLAB}),
        "test_rock_brick_slab_from_test_rock_bricks_stonecutting": cut(BRICKS, {"count": 2, "id": SLAB}),
        "test_rock_brick_wall": shaped(["###", "###"], BRICKS, {"count": 6, "id": wall}, "misc"),
        "test_rock_brick_wall_from_test_rock_stonecutting": cut(ROCK, {"id": wall}),
        "test_rock_brick_wall_from_test_rock_bricks_stonecutting": cut(BRICKS, {"id": wall}),
        "chiseled_test_rock_bricks": shaped(["#", "#"], SLAB, {"id": chiseled}, "building"),
        "chiseled_test_rock_bricks_from_test_rock_stonecutting": cut(ROCK, {"id": chiseled}),
        "chiseled_test_rock_bricks_from_test_rock_bricks_stonecutting": cut(BRICKS, {"id": chiseled}),
        "cracked_test_rock_bricks": {
            "type": "minecraft:smelting",
            "category": "blocks",
            "cookingtime": 200,
            "experience": 0.1,
            "ingredient": BRICKS,
            "result": {"id": "realmforge:cracked_test_rock_bricks"},
        },
        "mossy_test_rock_bricks_from_vine": mossy("minecraft:vine"),
        "mossy_test_rock_bricks_from_moss_block": mossy("minecraft:moss_block"),
    }


def test_the_placeholders_are_opaque_and_tell_the_variants_apart(files: dict[str, bytes]) -> None:
    names = (
        "test_rock",
        *(member_id("test_rock", part) for part in ("bricks", "cracked", "chiseled", "mossy")),
    )
    tiles = [decode_rgba(files[f"{ASSETS}/textures/block/{name}.png"]) for name in names]
    assert all(tile[:2] == (16, 16) and all(pixel[3] == 255 for pixel in tile[2]) for tile in tiles)
    assert len({tuple(tile[2]) for tile in tiles}) == len(names)


def test_a_custom_stone_without_its_bricks_is_refused(repo: RepoPaths) -> None:
    stone = repo.content / "blocks" / "test_rock.yaml"
    write(stone, STONE.replace("brick_family: true\n", ""))
    problems = problems_for(repo)
    assert any(
        "test_rock.yaml" in p and "a custom stone" in p and "needs its Bricks" in p for p in problems
    ), problems
    # A block of the terrain that is no stone, such as an ore, says so.
    write(stone, STONE.replace("brick_family: true", "brick_family: false"))
    _, universe = load_and_validate(repo)
    assert universe.contains("minecraft:block", ROCK) and not universe.contains("minecraft:block", BRICKS)


def test_only_a_simple_block_has_a_family(repo: RepoPaths) -> None:
    write(repo.content / "blocks" / "test_rock.yaml", STONE + "kind: dungeon_portal\n")
    assert any("only a simple block has a brick_family" in p for p in problems_for(repo))


def test_a_file_for_a_member_of_a_family_is_a_duplicate(repo: RepoPaths) -> None:
    write(repo.content / "blocks" / "test_rock.yaml", STONE)
    by_hand = STONE.replace("test_rock", "test_rock_bricks").replace(
        "brick_family: true", "brick_family: false"
    )
    write(repo.content / "blocks" / "test_rock_bricks.yaml", by_hand)
    assert any("duplicate block id 'test_rock_bricks'" in p for p in problems_for(repo)), problems_for(repo)
