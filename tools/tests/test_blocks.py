"""content/blocks/: simple full blocks with their block items (architecture 6.2)."""

from __future__ import annotations

import json

import pytest

from realmforge_tools.formats.png import decode_rgba
from realmforge_tools.generate import generate_all
from realmforge_tools.problems import ValidationFailed
from realmforge_tools.project import RepoPaths
from realmforge_tools.validate import load_and_validate
from tests.conftest import write

ASSETS = "mod/src/generated/resources/assets/realmforge"
DATA = "mod/src/generated/resources/data"
JAVA = "mod/src/generated/java/io/github/matejkadlec/realmforge/generated/GeneratedBlocks.java"
EXPECTATIONS = (
    "qa-mod/src/generated/java/io/github/matejkadlec/realmforge/qa/generated/GeneratedBlockExpectations.java"
)
BLOCK = (
    "id: test_rock\n"
    "name: {en_us: Test Rock}\n"
    "hardness: 4.5\n"
    "tool: pickaxe\n"
    "requires_tool: true\n"
    "tool_tier: iron\n"
    "sound: deepslate\n"
    "map_color: deepslate\n"
    "creative_tabs: [minecraft:building_blocks]\n"
)


def problems_for(repo: RepoPaths) -> list[str]:
    with pytest.raises(ValidationFailed) as excinfo:
        load_and_validate(repo)
    return [str(p) for p in excinfo.value.problems]


def generate(repo: RepoPaths) -> dict[str, bytes]:
    content, _ = load_and_validate(repo)
    return {repo.rel(path): data for path, data in generate_all(content, repo).items()}


def test_repository_blocks_are_undervaults_stones_bricks_ores_planks_soil_portal_materials_and_workstations() -> (
    None
):
    content, universe = load_and_validate(RepoPaths())
    hardness = {e.model.id: e.model.hardness for e in content.blocks if e.model.kind == "simple"}
    # Matěj, 2026-10-26 (RLM-450): the common stone twice deepslate's 3, the others between 3 and 6.
    stones = {"coreslate": 5, "mottlestone": 4.5, "siltstone": 4, "vaultstone": 6}
    # Matěj, 2026-10-20 and 2026-10-23 (RLM-394): Gatewright Bricks from 8 Overworld bricks, three of them ours, with
    # vanilla's brick hardness; no Realmforge Stone in between.
    materials = {"diorite_bricks": 1.5, "granite_bricks": 1.5, "andesite_bricks": 1.5}
    # RLM-619: every stone's Bricks, as hard as the stone (tests/test_brick_family.py).
    bricks = {
        block: hardness_of_stone
        for stone, hardness_of_stone in stones.items()
        for block in (
            f"{stone}_bricks",
            f"cracked_{stone}_bricks",
            f"chiseled_{stone}_bricks",
            f"mossy_{stone}_bricks",
        )
    }
    # RLM-241: the Ancient merchants' workstations, job sites that do nothing else (the agent's hardness, open until
    # the deferred playtest RLM-647).
    workstations = {"ancient_casting": 5, "ancient_workbench": 5}
    # Matěj, 2026-10-26 (RLM-450): the ores set in Vaultstone mine as fast as vanilla's (RLM-896).
    ores = {f"vaultstone_{ore}_ore": 3 for ore in ("iron", "gold", "emerald", "ruby", "sapphire", "topaz")}
    # Matěj, 2026-10-26 (RLM-450): Vaultwood twice as hard as oak (RLM-905; tests/test_block_shapes.py).
    wood = {"vaultwood_planks": 4}
    # Matěj, 2026-10-26 (RLM-450): twice vanilla's dirt (RLM-908; tests/test_grove_blocks.py).
    soil = {"vaultdirt": 1}
    assert hardness == stones | materials | bricks | workstations | ores | wood | soil
    assert universe.contains("minecraft:block", "realmforge:vaultstone")
    assert universe.contains("minecraft:item", "realmforge:vaultstone")


def test_a_block_becomes_its_registration_assets_loot_and_tags(repo: RepoPaths) -> None:
    write(repo.content / "blocks" / "test_rock.yaml", BLOCK)
    files = generate(repo)
    java = files[JAVA].decode()
    assert 'BLOCKS.registerSimpleBlock("test_rock", properties -> properties' in java
    assert ".strength(4.5F, 6.0F)" in java and ".sound(SoundType.DEEPSLATE)" in java
    assert ".mapColor(MapColor.DEEPSLATE)" in java and ".requiresCorrectToolForDrops()" in java
    assert "TEST_ROCK_ITEM = ITEMS.registerSimpleBlockItem(TEST_ROCK)" in java
    building_blocks = java.split('case "minecraft:building_blocks" -> {')[1].split("}")[0]
    assert "event.accept(TEST_ROCK_ITEM);" in building_blocks
    assert json.loads(files[f"{ASSETS}/blockstates/test_rock.json"]) == {
        "variants": {"": {"model": "realmforge:block/test_rock"}}
    }
    assert json.loads(files[f"{ASSETS}/models/block/test_rock.json"]) == {
        "parent": "minecraft:block/cube_all",
        "textures": {"all": "realmforge:block/test_rock"},
    }
    assert (
        json.loads(files[f"{ASSETS}/items/test_rock.json"])["model"]["model"] == "realmforge:block/test_rock"
    )
    loot = json.loads(files[f"{DATA}/realmforge/loot_table/blocks/test_rock.json"])
    assert loot["pools"][0]["entries"] == [{"type": "minecraft:item", "name": "realmforge:test_rock"}]
    assert loot["pools"][0]["conditions"] == [{"condition": "minecraft:survives_explosion"}]
    assert (
        "realmforge:test_rock"
        in json.loads(files[f"{DATA}/minecraft/tags/block/mineable/pickaxe.json"])["values"]
    )
    assert json.loads(files[f"{DATA}/minecraft/tags/block/needs_iron_tool.json"]) == {
        "values": ["realmforge:test_rock"]
    }
    assert json.loads(files[f"{ASSETS}/lang/en_us.json"])["block.realmforge.test_rock"] == "Test Rock"
    assert (
        '"realmforge:test_rock",\n                    "block.realmforge.test_rock",\n'
        in files[EXPECTATIONS].decode()
    )


def test_block_textures_are_opaque_and_differ_by_id(repo: RepoPaths) -> None:
    files = generate(repo)
    vaultstone = decode_rgba(files[f"{ASSETS}/textures/block/vaultstone.png"])
    coreslate = decode_rgba(files[f"{ASSETS}/textures/block/coreslate.png"])
    assert vaultstone[0] == coreslate[0] == 16
    assert all(pixel[3] == 255 for pixel in vaultstone[2])
    assert vaultstone[2] != coreslate[2]


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        (("tool: pickaxe\n", ""), "requires_tool and tool_tier need a tool"),
        (("requires_tool: true\n", ""), "a tool_tier only matters when requires_tool is true"),
        (("hardness: 4.5", "hardness: -2"), "Input should be greater than or equal to -1"),
        (("sound: deepslate", "sound: wool"), "Input should be 'stone'"),
        (("minecraft:building_blocks", "minecraft:building"), "unknown id 'minecraft:building'"),
    ],
)
def test_invalid_blocks_are_rejected(repo: RepoPaths, change: tuple[str, str], expected: str) -> None:
    write(repo.content / "blocks" / "test_rock.yaml", BLOCK.replace(*change))
    assert any(expected in p for p in problems_for(repo)), problems_for(repo)


def test_a_block_and_an_item_cannot_share_an_id(repo: RepoPaths) -> None:
    write(repo.content / "blocks" / "test_item.yaml", BLOCK.replace("test_rock", "test_item"))
    assert any(
        "the block's item would clash with the item in content/items/test_item.yaml" in p
        for p in problems_for(repo)
    )


PORTAL = "id: test_portal\nname: {en_us: Test Portal}\nkind: dungeon_portal\nhardness: 5\n"
EXIT = "id: test_exit\nname: {en_us: Test Exit}\nkind: dungeon_exit\nhardness: 1.5\n"


def test_a_block_kind_comes_from_its_feature_with_its_own_blockstate(repo: RepoPaths) -> None:
    (repo.content / "blocks" / "dungeon_exit.yaml").unlink()  # one exit at most
    write(repo.content / "blocks" / "test_rock.yaml", BLOCK)
    write(repo.content / "blocks" / "test_portal.yaml", PORTAL)
    write(repo.content / "blocks" / "test_exit.yaml", EXIT)
    files = generate(repo)
    java = files[JAVA].decode()
    assert "import io.github.matejkadlec.realmforge.world.BlockKinds;" in java
    assert 'BLOCKS.registerSimpleBlock("test_rock", properties -> properties' in java
    assert (
        'BLOCKS.registerBlock("test_portal",\n'
        '                    properties -> BlockKinds.create("dungeon_portal", properties),\n'
        "                    properties -> properties\n"
    ) in java
    assert 'properties -> BlockKinds.create("dungeon_exit", properties)' in java
    assert "TEST_PORTAL_ITEM = ITEMS.registerSimpleBlockItem(TEST_PORTAL)" in java

    assert json.loads(files[f"{ASSETS}/blockstates/test_portal.json"]) == {
        "variants": {
            "open=false": {"model": "realmforge:block/test_portal"},
            "open=true": {"model": "realmforge:block/test_portal_open"},
        }
    }
    assert json.loads(files[f"{ASSETS}/models/block/test_portal_open.json"]) == {
        "parent": "minecraft:block/cube_all",
        "textures": {"all": "realmforge:block/test_portal_open"},
    }
    assert (
        files[f"{ASSETS}/textures/block/test_portal.png"]
        != files[f"{ASSETS}/textures/block/test_portal_open.png"]
    )
    assert json.loads(files[f"{ASSETS}/blockstates/test_exit.json"]) == {
        "variants": {"": {"model": "realmforge:block/test_exit"}}
    }
    assert json.loads(files[f"{ASSETS}/models/block/test_exit.json"]) == {
        "parent": "minecraft:block/carpet",
        "textures": {"wool": "realmforge:block/test_exit"},
    }
    assert f"{DATA}/realmforge/loot_table/blocks/test_portal.json" in files


def test_a_boss_altar_has_a_lit_and_a_dark_look(repo: RepoPaths) -> None:
    (repo.content / "blocks" / "gatewright_altar.yaml").unlink()  # one altar at most
    altar = "name: {en_us: Test Altar}\nkind: boss_altar\nhardness: -1\n"
    write(repo.content / "blocks" / "test_altar.yaml", "id: test_altar\n" + altar)
    files = generate(repo)
    assert 'properties -> BlockKinds.create("boss_altar", properties)' in files[JAVA].decode()
    assert json.loads(files[f"{ASSETS}/blockstates/test_altar.json"]) == {
        "variants": {
            "lit=true": {"model": "realmforge:block/test_altar"},
            "lit=false": {"model": "realmforge:block/test_altar_dark"},
        }
    }
    for look in ("test_altar", "test_altar_dark"):
        assert json.loads(files[f"{ASSETS}/models/block/{look}.json"])["textures"] == {
            "all": f"realmforge:block/{look}"
        }
    write(repo.content / "blocks" / "second_altar.yaml", "id: second_altar\n" + altar)
    assert any("boss_altar" in problem for problem in problems_for(repo))


def test_simple_blocks_and_vanillas_shapes_need_no_block_kinds(repo: RepoPaths) -> None:
    for path in (repo.content / "blocks").glob("*.yaml"):
        vanillas_shape = "vaultwood" in path.name and path.stem != "vaultwood_leaves"
        if "kind:" in path.read_text(encoding="utf-8") and not vanillas_shape:
            path.unlink()
    # This feature names the pebbles, which went with the other kinds.
    (repo.content / "worldgen/configured_feature/match_pebbles_undervault.json").unlink()
    (repo.content / "worldgen/placed_feature/match_pebbles_undervault.json").unlink()
    biome = repo.content / "worldgen/biome/undervault.json"
    data = json.loads(biome.read_text(encoding="utf-8"))
    data["features"][10].remove("realmforge:match_pebbles_undervault")
    write(biome, json.dumps(data))
    write(repo.content / "blocks" / "test_rock.yaml", BLOCK)
    assert "BlockKinds" not in generate(repo)[JAVA].decode()


def test_the_game_uses_one_dungeon_exit(repo: RepoPaths) -> None:
    write(repo.content / "blocks" / "test_exit.yaml", EXIT)
    problems = problems_for(repo)
    assert any("test_exit.yaml" in p and "kind" in p and "one dungeon_exit block" in p for p in problems), (
        problems
    )


def test_an_unknown_kind_is_a_problem(repo: RepoPaths) -> None:
    write(repo.content / "blocks" / "test_rock.yaml", BLOCK + "kind: teleporter\n")
    assert any("test_rock.yaml" in p and "kind" in p for p in problems_for(repo))


def test_the_realm_portals_blocks_have_their_own_shapes_loot_and_items(repo: RepoPaths) -> None:
    files = generate(repo)
    java = files[JAVA].decode()
    # The portal block: no item, no loot table.
    assert 'properties -> BlockKinds.create("realm_portal", properties)' in java
    assert ".strength(-1.0F, 0.0F)" in java and ".noLootTable()" in java
    assert "REALM_PORTAL_ITEM" not in java
    assert f"{ASSETS}/items/realm_portal.json" not in files
    assert f"{DATA}/realmforge/loot_table/blocks/realm_portal.json" not in files
    # One model per animation (RLM-300) and axis, as vanilla's nether portal has one per axis.
    assert json.loads(files[f"{ASSETS}/blockstates/realm_portal.json"]) == {
        "variants": {
            "animation=swirl,axis=x": {"model": "realmforge:block/realm_portal_ns"},
            "animation=swirl,axis=z": {"model": "realmforge:block/realm_portal_ew"},
            "animation=stream,axis=x": {"model": "realmforge:block/realm_portal_stream_ns"},
            "animation=stream,axis=z": {"model": "realmforge:block/realm_portal_stream_ew"},
        }
    }
    for name in ("realm_portal", "realm_portal_stream"):
        model = json.loads(files[f"{ASSETS}/models/block/{name}_ns.json"])
        assert model["textures"] == {
            "particle": f"realmforge:block/{name}",
            "portal": f"realmforge:block/{name}",
        }
        pane = model["elements"][0]
        assert (pane["from"], pane["to"]) == ([0, 0, 6], [16, 16, 10])
        assert {face["tintindex"] for face in pane["faces"].values()} == {0}
        across = json.loads(files[f"{ASSETS}/models/block/{name}_ew.json"])["elements"][0]
        assert (across["from"], across["to"]) == ([6, 0, 0], [10, 16, 16])
        # See-through, so the game renders it translucent; animated, its frames under each other.
        width, height, pixels = decode_rgba(files[f"{ASSETS}/textures/block/{name}.png"])
        assert width == 16 and height % 16 == 0 and height > 16
        assert all(alpha < 255 for *_, alpha in pixels)
        assert "animation" in json.loads(files[f"{ASSETS}/textures/block/{name}.png.mcmeta"])
    assert '"realmforge:realm_portal",\n                    "block.realmforge.realm_portal",' in (
        files[EXPECTATIONS].decode()
    )
    # The frame's blocks: one model per look (RLM-301), whether generated or not, and only a block without the
    # generated flag drops itself.
    assert json.loads(files[f"{ASSETS}/blockstates/gatewright_bricks.json"]) == {
        "variants": {
            "look=washed": {"model": "realmforge:block/gatewright_bricks"},
            "look=stone": {"model": "realmforge:block/gatewright_bricks_stone"},
        }
    }
    assert json.loads(files[f"{ASSETS}/models/block/gatewright_bricks_stone.json"]) == {
        "parent": "minecraft:block/cube_all",
        "textures": {"all": "realmforge:block/gatewright_bricks_stone"},
    }
    assert json.loads(files[f"{ASSETS}/blockstates/gatewright_sealstone.json"]) == {
        "variants": {
            "look=washed": {"model": "realmforge:block/gatewright_sealstone"},
            "look=stone": {"model": "realmforge:block/gatewright_sealstone_stone"},
        }
    }
    # The sealstone shows the look's bricks on its sides and bottom, and the socket on its top.
    assert json.loads(files[f"{ASSETS}/models/block/gatewright_sealstone.json"]) == {
        "parent": "minecraft:block/cube_bottom_top",
        "textures": {
            "top": "realmforge:block/gatewright_sealstone_top",
            "side": "realmforge:block/gatewright_bricks",
            "bottom": "realmforge:block/gatewright_bricks",
        },
    }
    assert json.loads(files[f"{ASSETS}/models/block/gatewright_sealstone_stone.json"])["textures"] == {
        "top": "realmforge:block/gatewright_sealstone_top_stone",
        "side": "realmforge:block/gatewright_bricks_stone",
        "bottom": "realmforge:block/gatewright_bricks_stone",
    }
    for texture in (
        "gatewright_bricks",
        "gatewright_bricks_stone",
        "gatewright_sealstone_top",
        "gatewright_sealstone_top_stone",
    ):
        width, height, pixels = decode_rgba(files[f"{ASSETS}/textures/block/{texture}.png"])
        assert (width, height) == (16, 16) and all(alpha == 255 for *_, alpha in pixels), texture
    # The sealstone has no texture of its own name: its sides are the bricks'.
    assert f"{ASSETS}/textures/block/gatewright_sealstone.png" not in files
    for block in ("gatewright_bricks", "gatewright_sealstone"):
        pool = json.loads(files[f"{DATA}/realmforge/loot_table/blocks/{block}.json"])["pools"][0]
        assert {
            "block": f"realmforge:{block}",
            "condition": "minecraft:block_state_property",
            "properties": {"generated": "false"},
        } in pool["conditions"]
        assert f"{block.upper()}_ITEM = ITEMS.registerSimpleBlockItem" in java
        assert json.loads(files[f"{ASSETS}/items/{block}.json"]) == {
            "model": {"type": "minecraft:model", "model": f"realmforge:block/{block}"}
        }


def test_the_realm_portal_needs_all_three_kinds(repo: RepoPaths) -> None:
    (repo.content / "blocks" / "gatewright_sealstone.yaml").unlink()
    problems = problems_for(repo)
    assert any(
        "kind: the realm portal needs a block of each of" in p and "none is gatewright_sealstone" in p
        for p in problems
    ), problems


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        ("hardness: -0.5\n", "hardness is 0 or more, or -1"),
        ("hardness: -1\ntool: pickaxe\n", "a block nothing breaks needs no tool"),
    ],
)
def test_unbreakable_blocks_are_minus_one_and_need_no_tool(
    repo: RepoPaths, change: str, expected: str
) -> None:
    write(repo.content / "blocks" / "test_rock.yaml", "id: test_rock\nname: {en_us: Test Rock}\n" + change)
    assert any("test_rock.yaml" in p and expected in p for p in problems_for(repo))


def test_a_block_without_an_item_has_no_creative_tab(repo: RepoPaths) -> None:
    portal = repo.content / "blocks" / "realm_portal.yaml"
    portal.write_text(
        portal.read_text(encoding="utf-8") + "creative_tabs: [minecraft:functional_blocks]\n",
        encoding="utf-8",
    )
    assert any(
        "realm_portal.yaml" in p
        and "a realm_portal block has no item, so no creative_tabs and no recipe" in p
        for p in problems_for(repo)
    )


ORE = (
    "id: test_ore\n"
    "name: {en_us: Test Ore}\n"
    "hardness: 3\n"
    "tool: pickaxe\n"
    "requires_tool: true\n"
    "ore:\n"
    "  stone: realmforge:vaultstone\n"
    "  drops: minecraft:raw_iron\n"
    "  xp: [1, 4]\n"
    "  smelts_to: minecraft:iron_ingot\n"
    "  smelting_xp: 0.7\n"
    "tags: [minecraft:iron_ores, realmforge:test_ores]\n"
    "item_tags: [minecraft:iron_ores, 'c:test/ores']\n"
    "creative_tabs: [minecraft:natural_blocks]\n"
)


def test_repository_ores_are_vanillas_set_in_vaultstone() -> None:
    content, _ = load_and_validate(RepoPaths())
    ores = {e.model.id: e.model for e in content.blocks if e.model.ore is not None}
    # Vanilla's own numbers (Blocks.java, data/minecraft/recipe/<item>_from_smelting_<ore>.json).
    assert {
        id_: (block.ore.drops, block.ore.xp, block.ore.smelts_to, block.ore.smelting_xp)
        for id_, block in ores.items()
    } == {
        "vaultstone_iron_ore": ("minecraft:raw_iron", [0, 0], "minecraft:iron_ingot", 0.7),
        "vaultstone_gold_ore": ("minecraft:raw_gold", [0, 0], "minecraft:gold_ingot", 1.0),
        "vaultstone_emerald_ore": ("minecraft:emerald", [3, 7], "minecraft:emerald", 1.0),
        # The gem ores (RLM-898) give what vanilla's diamond ore does.
        "vaultstone_ruby_ore": ("realmforge:ruby", [3, 7], "realmforge:ruby", 1.0),
        "vaultstone_sapphire_ore": ("realmforge:sapphire", [3, 7], "realmforge:sapphire", 1.0),
        "vaultstone_topaz_ore": ("realmforge:topaz", [3, 7], "realmforge:topaz", 1.0),
    }
    for id_, block in ores.items():
        name = id_.removeprefix("vaultstone_")
        gem = name in ("ruby_ore", "sapphire_ore", "topaz_ore")
        tags = ["c:ores", f"realmforge:{name}s", "realmforge:gem_ores"] if gem else [f"minecraft:{name}s"]
        assert block.tags == block.item_tags == tags
        assert block.ore.stone == "realmforge:vaultstone" and block.ore.fortune
        # Any pickaxe mines them (Matěj, 2026-10-26, RLM-450), but a gem takes a diamond one (2026-12-31, RLM-892); they
        # bring no Bricks.
        assert block.tool_tier == ("diamond" if gem else None) and not block.is_stone


def test_an_ore_becomes_vanillas_ore_block_loot_recipes_and_tags(repo: RepoPaths) -> None:
    write(repo.content / "blocks" / "test_ore.yaml", ORE)
    files = generate(repo)
    java = files[JAVA].decode()
    assert (
        'BLOCKS.registerBlock("test_ore",\n'
        "                    properties -> new DropExperienceBlock(UniformInt.of(1, 4), properties),\n"
    ) in java
    for imported in (
        "world.level.block.DropExperienceBlock",
        "util.valueproviders.UniformInt",
        "util.valueproviders.ConstantInt",
    ):
        assert java.count(f"import net.minecraft.{imported};") == 1
    # The structure of vanilla's loot_table/blocks/iron_ore.json.
    silk_touch = {"enchantments": "minecraft:silk_touch", "levels": {"min": 1}}
    assert json.loads(files[f"{DATA}/realmforge/loot_table/blocks/test_ore.json"]) == {
        "type": "minecraft:block",
        "pools": [
            {
                "bonus_rolls": 0.0,
                "entries": [
                    {
                        "type": "minecraft:alternatives",
                        "children": [
                            {
                                "type": "minecraft:item",
                                "conditions": [
                                    {
                                        "condition": "minecraft:match_tool",
                                        "predicate": {"predicates": {"minecraft:enchantments": [silk_touch]}},
                                    }
                                ],
                                "name": "realmforge:test_ore",
                            },
                            {
                                "type": "minecraft:item",
                                "functions": [
                                    {
                                        "enchantment": "minecraft:fortune",
                                        "formula": "minecraft:ore_drops",
                                        "function": "minecraft:apply_bonus",
                                    },
                                    {"function": "minecraft:explosion_decay"},
                                ],
                                "name": "minecraft:raw_iron",
                            },
                        ],
                    }
                ],
                "rolls": 1.0,
            }
        ],
        "random_sequence": "realmforge:blocks/test_ore",
    }
    for kind, ticks in (("smelting", 200), ("blasting", 100)):
        recipe = f"{DATA}/realmforge/recipe/iron_ingot_from_{kind}_test_ore.json"
        assert json.loads(files[recipe]) == {
            "type": f"minecraft:{kind}",
            "category": "misc",
            "cookingtime": ticks,
            "experience": 0.7,
            "group": "iron_ingot",
            "ingredient": "realmforge:test_ore",
            "result": {"id": "minecraft:iron_ingot"},
        }

    def tag(path: str) -> list[str]:
        return json.loads(files[f"{DATA}/{path}.json"])["values"]

    # Two ores in one tag share its file, sorted; a tag of another namespace gets a file of its own there.
    both = ["realmforge:test_ore", "realmforge:vaultstone_iron_ore"]
    assert tag("minecraft/tags/block/iron_ores") == tag("minecraft/tags/item/iron_ores") == both
    assert tag("realmforge/tags/block/test_ores") == tag("c/tags/item/test/ores") == ["realmforge:test_ore"]
    assert f"{DATA}/realmforge/tags/item/test_ores.json" not in files
    assert "realmforge:test_ore" in tag("minecraft/tags/block/mineable/pickaxe")
    assert (
        'List.of("minecraft:mineable/pickaxe"), List.of("minecraft:iron_ores", "realmforge:test_ores"), '
        'List.of("minecraft:iron_ores", "c:test/ores"),\n'
        '                    "realmforge:blocks/test_ore", false, new OreExpectation("minecraft:raw_iron", true, 1, 4,\n'
        '                            "minecraft:iron_ingot", 0.7F))'
    ) in files[EXPECTATIONS].decode()


def test_an_ore_may_leave_out_fortune_experience_and_smelting(repo: RepoPaths) -> None:
    plain = ORE.replace("  xp: [1, 4]\n", "  fortune: false\n")
    plain = plain.replace("  smelts_to: minecraft:iron_ingot\n  smelting_xp: 0.7\n", "")
    write(repo.content / "blocks" / "test_ore.yaml", plain)
    files = generate(repo)
    assert (
        "new DropExperienceBlock(ConstantInt.of(0), properties)"
        in files[JAVA].decode().split('"test_ore"')[1]
    )
    pool = json.loads(files[f"{DATA}/realmforge/loot_table/blocks/test_ore.json"])["pools"][0]
    assert pool["entries"][0]["children"][1]["functions"] == [{"function": "minecraft:explosion_decay"}]
    assert not any("recipe/" in path and "test_ore" in path for path in files)


def test_a_block_without_ores_needs_no_ore_imports(repo: RepoPaths) -> None:
    for path in (repo.content / "blocks").glob("*_ore.yaml"):
        path.unlink()
    java = generate(repo)[JAVA].decode()
    assert "DropExperienceBlock" not in java and "valueproviders" not in java


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        (("realmforge:vaultstone", "realmforge:vaultston"), "ore.stone: unknown id 'realmforge:vaultston'"),
        (("minecraft:raw_iron", "minecraft:raw_irn"), "ore.drops: unknown id 'minecraft:raw_irn'"),
        (("minecraft:iron_ingot", "minecraft:iron_ingt"), "ore.smelts_to: unknown id 'minecraft:iron_ingt'"),
        (("[1, 4]", "[4, 1]"), "xp is [lowest, highest]"),
        (("[1, 4]", "[4]"), "at least 2 items"),
        (("[1, 4]", "[0, 11]"), "less than or equal to 10"),
        (("  smelting_xp: 0.7\n", ""), "smelts_to and smelting_xp come together"),
        (
            ("tags: [minecraft:iron_ores", "tags: [minecraft:iron_ore"),
            "tags.0: unknown tag '#minecraft:iron_ore'",
        ),
        (("item_tags: [minecraft:iron_ores", "item_tags: [minecraft:iron_ore"), "item_tags.0: unknown tag"),
        (("tags: [minecraft:iron_ores,", "tags: [realmforge:test_ores,"), "duplicate entries"),
        (("requires_tool: true\n", ""), "an ore needs tool: pickaxe and requires_tool: true"),
        (("tool: pickaxe\n", "tool: shovel\n"), "an ore needs tool: pickaxe and requires_tool: true"),
        (("hardness: 3\n", "hardness: 3\nbrick_family: true\n"), "an ore has no brick_family"),
        (("hardness: 3\n", "hardness: 3\nkind: dungeon_portal\n"), "only a simple block is an ore"),
    ],
)
def test_invalid_ores_are_rejected(repo: RepoPaths, change: tuple[str, str], expected: str) -> None:
    assert change[0] in ORE
    write(repo.content / "blocks" / "test_ore.yaml", ORE.replace(*change, 1))
    assert any("test_ore.yaml" in p and expected in p for p in problems_for(repo)), problems_for(repo)


def test_a_block_without_an_item_has_no_item_tags(repo: RepoPaths) -> None:
    portal = repo.content / "blocks" / "realm_portal.yaml"
    portal.write_text(
        portal.read_text(encoding="utf-8") + "item_tags: [minecraft:iron_ores]\n", encoding="utf-8"
    )
    assert any("a realm_portal block has no item, so no item_tags" in p for p in problems_for(repo))
