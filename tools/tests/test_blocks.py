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


def test_repository_blocks_are_undervaults_stones_their_bricks_the_portal_materials_and_workstations() -> (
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
    assert hardness == stones | materials | bricks | workstations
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


def test_simple_blocks_alone_need_no_block_kinds(repo: RepoPaths) -> None:
    for path in (repo.content / "blocks").glob("*.yaml"):
        if "kind:" in path.read_text(encoding="utf-8"):
            path.unlink()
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
