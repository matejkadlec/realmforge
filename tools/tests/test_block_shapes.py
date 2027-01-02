"""Vanilla's shapes as block kinds: a log (``pillar``), a slab, stairs, a fence and a fence gate (RLM-905), a door, a
trapdoor, a button and a pressure plate (RLM-906), a sign, a hanging sign and a shelf (RLM-907), with the Vaultwood
blocks made of them."""

from __future__ import annotations

import json
import shutil
from dataclasses import replace
from typing import Any

import pytest

from realmforge_tools.art import approved
from realmforge_tools.art.palette import DEFAULT_PALETTE
from realmforge_tools.formats.png import decode_rgba, encode_rgba
from realmforge_tools.generate import generate_all
from realmforge_tools.problems import ValidationFailed
from realmforge_tools.project import REPO_ROOT, RepoPaths
from realmforge_tools.validate import load_and_validate
from tests.conftest import write

RESOURCES = "mod/src/generated/resources"
ASSETS = f"{RESOURCES}/assets/realmforge"
DATA = f"{RESOURCES}/data"
JAVA_DIR = "mod/src/generated/java/io/github/matejkadlec/realmforge/generated"
LOGS = {"vaultwood_log", "vaultwood", "stripped_vaultwood_log", "stripped_vaultwood"}
MADE = {"vaultwood_planks", "vaultwood_slab", "vaultwood_stairs", "vaultwood_fence", "vaultwood_fence_gate"}
# The pieces' hardness and blast resistance: oak's (Blocks.java) is half as hard and as blast resistant.
PIECES = {
    "vaultwood_door": (6, 3),
    "vaultwood_trapdoor": (6, 3),
    "vaultwood_button": (1, 0.5),
    "vaultwood_pressure_plate": (1, 0.5),
    "vaultwood_sign": (2, 1),
    "vaultwood_hanging_sign": (2, 1),
    "vaultwood_shelf": (4, 3),
}


def block(id_: str, kind: str, extra: str = "") -> str:
    return f"id: {id_}\nname: {{en_us: Test}}\nkind: {kind}\nhardness: 4\ntool: axe\nsound: wood\n{extra}"


# A wood whose planks come after its stairs in the alphabet.
WOOD = {
    "test_log": block("test_log", "pillar", "strips_to: realmforge:test_bare_log\n"),
    "test_bare_log": block("test_bare_log", "pillar"),
    "test_bark": block("test_bark", "pillar", "texture_of: realmforge:test_log\n"),
    "test_zplanks": block("test_zplanks", "simple"),
    "test_slab": block("test_slab", "slab", "texture_of: realmforge:test_zplanks\n"),
    "test_stairs": block("test_stairs", "stairs", "texture_of: realmforge:test_zplanks\n"),
    "test_fence": block("test_fence", "fence", "texture_of: realmforge:test_zplanks\n"),
    "test_gate": block("test_gate", "fence_gate", "texture_of: realmforge:test_zplanks\nset: test_wood\n"),
    "test_door": block("test_door", "door", "set: test_wood\n"),
    "test_trapdoor": block("test_trapdoor", "trapdoor", "set: test_wood\n"),
    "test_button": block("test_button", "button", "texture_of: realmforge:test_zplanks\nset: test_wood\n"),
    "test_plate": block(
        "test_plate", "pressure_plate", "texture_of: realmforge:test_zplanks\nset: test_wood\n"
    ),
    "test_sign": block("test_sign", "sign", "particles_of: realmforge:test_zplanks\nset: test_wood\n"),
    "test_hanging_sign": block(
        "test_hanging_sign", "hanging_sign", "particles_of: realmforge:test_bare_log\nset: test_wood\n"
    ),
    "test_shelf": block("test_shelf", "shelf", "particles_of: realmforge:test_bare_log\n"),
}


def write_wood(repo: RepoPaths, **changed: str) -> None:
    for id_, text in (WOOD | changed).items():
        write(repo.content / "blocks" / f"{id_}.yaml", text)


def problems_for(repo: RepoPaths) -> list[str]:
    with pytest.raises(ValidationFailed) as excinfo:
        load_and_validate(repo)
    return [str(p) for p in excinfo.value.problems]


@pytest.fixture
def files(repo: RepoPaths) -> dict[str, bytes]:
    write_wood(repo)
    content, _ = load_and_validate(repo)
    return {repo.rel(path): data for path, data in generate_all(content, repo).items()}


def read(files: dict[str, bytes], path: str) -> Any:
    return json.loads(files[path])


def model(files: dict[str, bytes], name: str) -> tuple[str, set[str]]:
    data = read(files, f"{ASSETS}/models/block/{name}.json")
    return data["parent"].removeprefix("minecraft:block/"), set(data["textures"].values())


def test_vaultwood_is_twice_as_hard_as_oak_and_never_burns() -> None:
    content, universe = load_and_validate(RepoPaths())
    # The leaves are no wood: test_grove_trees.py.
    wood_blocks = (e.model for e in content.blocks if "vaultwood" in e.model.id and e.model.kind != "leaves")
    blocks = {block.id: block for block in wood_blocks}
    assert blocks.keys() == LOGS | MADE | PIECES.keys()
    for id_, wood in blocks.items():
        # Vanilla's oak: hardness 2, blast resistance 2 (logs) or 3 (Blocks.java).
        strength = PIECES.get(id_, (4, 2 if id_ in LOGS else 3))
        assert (wood.hardness, wood.blast_resistance) == strength, id_
        sound = "shelf" if id_ == "vaultwood_shelf" else "wood"
        assert (wood.tool, wood.requires_tool, wood.sound) == ("axe", False, sound), id_
        # Matěj, 2026-12-31 (RLM-892): like the Nether's wood.
        assert "minecraft:non_flammable_wood" in wood.item_tags, id_
        assert "minecraft:logs_that_burn" not in wood.tags + wood.item_tags, id_
        if id_ in LOGS:
            assert {"realmforge:vaultwood_logs", "minecraft:logs"} <= set(wood.tags) & set(wood.item_tags)
    assert universe.contains_tag("minecraft:item", "realmforge:vaultwood_logs")


def test_a_pillar_lies_along_its_axis_and_has_a_side_and_ends(files: dict[str, bytes]) -> None:
    lying = "realmforge:block/test_log_horizontal"
    assert read(files, f"{ASSETS}/blockstates/test_log.json") == {
        "variants": {
            "axis=x": {"model": lying, "x": 90, "y": 90},
            "axis=y": {"model": "realmforge:block/test_log"},
            "axis=z": {"model": lying, "x": 90},
        }
    }
    own = {"end": "realmforge:block/test_log_top", "side": "realmforge:block/test_log"}
    for name, parent in (("test_log", "cube_column"), ("test_log_horizontal", "cube_column_horizontal")):
        assert read(files, f"{ASSETS}/models/block/{name}.json") == {
            "parent": f"minecraft:block/{parent}",
            "textures": own,
        }
    for name in ("test_log", "test_log_top"):
        width, height, pixels = decode_rgba(files[f"{ASSETS}/textures/block/{name}.png"])
        assert (width, height) == (16, 16) and all(alpha == 255 for *_, alpha in pixels)
    # Bark shows the log's side on all six faces and has no texture of its own.
    assert model(files, "test_bark") == ("cube_column", {"realmforge:block/test_log"})
    assert f"{ASSETS}/models/block/test_bark_horizontal.json" not in files
    assert not any("textures/block/test_bark" in path for path in files)
    assert read(files, f"{DATA}/neoforge/data_maps/block/strippables.json")["values"][
        "realmforge:test_log"
    ] == {"stripped_block": "realmforge:test_bare_log"}


def test_shapes_show_the_block_they_are_made_of(files: dict[str, bytes]) -> None:
    planks = {"realmforge:block/test_zplanks"}
    parents = {
        "test_slab": "slab",
        "test_slab_top": "slab_top",
        "test_stairs": "stairs",
        "test_stairs_inner": "inner_stairs",
        "test_stairs_outer": "outer_stairs",
        "test_fence_post": "fence_post",
        "test_fence_side": "fence_side",
        "test_fence_inventory": "fence_inventory",
        "test_gate": "template_fence_gate",
        "test_gate_open": "template_fence_gate_open",
        "test_gate_wall": "template_fence_gate_wall",
        "test_gate_wall_open": "template_fence_gate_wall_open",
    }
    for name, parent in parents.items():
        assert model(files, name) == (parent, planks), name
    for id_ in ("test_slab", "test_stairs", "test_fence", "test_gate"):
        assert not any(f"textures/block/{id_}" in path for path in files), id_
        suffix = "_inventory" if id_ == "test_fence" else ""
        item = read(files, f"{ASSETS}/items/{id_}.json")["model"]["model"]
        assert item == f"realmforge:block/{id_}{suffix}"
    slab = read(files, f"{ASSETS}/blockstates/test_slab.json")["variants"]
    assert slab["type=double"] == {"model": "realmforge:block/test_zplanks"}
    assert len(read(files, f"{ASSETS}/blockstates/test_stairs.json")["variants"]) == 40


def test_a_fence_has_arms_and_a_gate_turns(files: dict[str, bytes]) -> None:
    side = {"model": "realmforge:block/test_fence_side", "uvlock": True}
    assert read(files, f"{ASSETS}/blockstates/test_fence.json") == {
        "multipart": [
            {"apply": {"model": "realmforge:block/test_fence_post"}},
            {"apply": side, "when": {"north": "true"}},
            {"apply": side | {"y": 90}, "when": {"east": "true"}},
            {"apply": side | {"y": 180}, "when": {"south": "true"}},
            {"apply": side | {"y": 270}, "when": {"west": "true"}},
        ]
    }
    gate = read(files, f"{ASSETS}/blockstates/test_gate.json")["variants"]
    assert len(gate) == 16
    assert gate["facing=south,in_wall=false,open=false"] == {
        "model": "realmforge:block/test_gate",
        "uvlock": True,
    }
    for facing, turn in {"west": 90, "north": 180, "east": 270}.items():
        assert gate[f"facing={facing},in_wall=true,open=true"] == {
            "model": "realmforge:block/test_gate_wall_open",
            "uvlock": True,
            "y": turn,
        }


def test_shapes_are_vanillas_classes_in_vanillas_tags(files: dict[str, bytes]) -> None:
    java = files[f"{JAVA_DIR}/GeneratedBlocks.java"].decode()
    for id_, factory in {
        "test_log": "RotatedPillarBlock::new",
        "test_slab": "SlabBlock::new",
        "test_stairs": "properties -> new StairBlock(TEST_ZPLANKS.get().defaultBlockState(), properties)",
        "test_fence": "FenceBlock::new",
        "test_gate": "properties -> new FenceGateBlock(GeneratedWoodTypes.TEST_WOOD, properties)",
    }.items():
        assert f'BLOCKS.registerBlock("{id_}",\n                    {factory},\n' in java
    # Java reads the planks' state for the stairs, so the planks are there first.
    assert java.index('registerSimpleBlock("test_zplanks"') < java.index('registerBlock("test_stairs"')
    gate = java.split('registerBlock("test_gate"')[1].split(";")[0]
    assert ".forceSolidOn()" in gate and ".instrument(NoteBlockInstrument.BASS)" in gate
    assert "ignitedByLava" not in java
    woods = files[f"{JAVA_DIR}/GeneratedWoodTypes.java"].decode()
    assert 'WoodType TEST_WOOD = register("realmforge:test_wood");' in woods
    for id_, tag in {
        "test_slab": "slabs",
        "test_stairs": "stairs",
        "test_fence": "fences",
        "test_gate": "fence_gates",
    }.items():
        for registry in ("block", "item"):
            assert (
                f"realmforge:{id_}" in read(files, f"{DATA}/minecraft/tags/{registry}/{tag}.json")["values"]
            )
    double = read(files, f"{DATA}/realmforge/loot_table/blocks/test_slab.json")["pools"][0]["entries"][0]
    assert double["functions"][0]["count"] == 2.0


def test_a_door_has_two_halves_and_a_flat_item(files: dict[str, bytes]) -> None:
    halves = {"realmforge:block/test_door_top", "realmforge:block/test_door_bottom"}
    for half in ("bottom", "top"):
        for side in ("left", "left_open", "right", "right_open"):
            assert model(files, f"test_door_{half}_{side}") == (f"door_{half}_{side}", halves)
    variants = read(files, f"{ASSETS}/blockstates/test_door.json")["variants"]
    assert len(variants) == 32
    assert variants["facing=east,half=lower,hinge=left,open=false"] == {
        "model": "realmforge:block/test_door_bottom_left"
    }
    assert variants["facing=north,half=upper,hinge=left,open=true"] == {
        "model": "realmforge:block/test_door_top_left_open"
    }
    assert variants["facing=east,half=upper,hinge=right,open=true"] == {
        "model": "realmforge:block/test_door_top_right_open",
        "y": 270,
    }
    icon = read(files, f"{ASSETS}/items/test_door.json")["model"]["model"]
    assert icon == "realmforge:item/test_door"
    assert f"{ASSETS}/textures/item/test_door.png" in files
    assert f"{ASSETS}/textures/block/test_door.png" not in files
    entry = read(files, f"{DATA}/realmforge/loot_table/blocks/test_door.json")["pools"][0]["entries"][0]
    assert entry["conditions"][0]["properties"] == {"half": "lower"}


def test_a_trapdoor_button_and_plate_move(files: dict[str, bytes]) -> None:
    trapdoor = read(files, f"{ASSETS}/blockstates/test_trapdoor.json")["variants"]
    assert len(trapdoor) == 16
    # Oak's, unlike spruce's, is not turned while it is closed.
    assert trapdoor["facing=south,half=top,open=false"] == {"model": "realmforge:block/test_trapdoor_top"}
    assert trapdoor["facing=south,half=top,open=true"] == {
        "model": "realmforge:block/test_trapdoor_open",
        "y": 180,
    }
    button = read(files, f"{ASSETS}/blockstates/test_button.json")["variants"]
    assert len(button) == 24
    assert button["face=wall,facing=east,powered=true"] == {
        "model": "realmforge:block/test_button_pressed",
        "uvlock": True,
        "x": 90,
        "y": 90,
    }
    assert button["face=ceiling,facing=south,powered=false"] == {
        "model": "realmforge:block/test_button",
        "x": 180,
    }
    plate = read(files, f"{ASSETS}/blockstates/test_plate.json")["variants"]
    assert plate["powered=true"] == {"model": "realmforge:block/test_plate_down"}
    planks = {"realmforge:block/test_zplanks"}
    assert model(files, "test_plate") == ("pressure_plate_up", planks)
    assert model(files, "test_button_inventory") == ("button_inventory", planks)
    for id_, shown in (("test_trapdoor", "_bottom"), ("test_button", "_inventory"), ("test_plate", "")):
        item = read(files, f"{ASSETS}/items/{id_}.json")["model"]["model"]
        assert item == f"realmforge:block/{id_}{shown}"


def test_a_sign_is_two_blocks_with_one_item(files: dict[str, bytes]) -> None:
    java = files[f"{JAVA_DIR}/GeneratedBlocks.java"].decode()
    for id_, on_wall, particle, kind in (
        ("test_sign", "test_wall_sign", "test_zplanks", "signs"),
        ("test_hanging_sign", "test_wall_hanging_sign", "test_bare_log", "hanging_signs"),
    ):
        # The block entity draws the sign; the model is only what flies off when it breaks.
        assert read(files, f"{ASSETS}/models/block/{id_}.json") == {
            "textures": {"particle": f"realmforge:block/{particle}"}
        }
        for block_id in (id_, on_wall):
            assert read(files, f"{ASSETS}/blockstates/{block_id}.json") == {
                "variants": {"": {"model": f"realmforge:block/{id_}"}}
            }
        assert f'BLOCKS.registerBlock("{on_wall}"' in java
        assert f'ITEMS.registerItem("{on_wall}"' not in java
        assert f".overrideLootTable({id_.upper()}.get().getLootTable())" in java
        assert f"{DATA}/realmforge/loot_table/blocks/{on_wall}.json" not in files
        assert f"realmforge:{id_}" in read(files, f"{DATA}/minecraft/tags/item/{kind}.json")["values"]
        assert (
            f"realmforge:{on_wall}" in read(files, f"{DATA}/minecraft/tags/block/mineable/axe.json")["values"]
        )
    for tag, id_ in {
        "standing_signs": "test_sign",
        "wall_signs": "test_wall_sign",
        "ceiling_hanging_signs": "test_hanging_sign",
        "wall_hanging_signs": "test_wall_hanging_sign",
    }.items():
        assert f"realmforge:{id_}" in read(files, f"{DATA}/minecraft/tags/block/{tag}.json")["values"]
    added = java.split("void addToBlockEntityTypes")[1]
    assert "BlockEntityType.SIGN, TEST_SIGN.get(), TEST_WALL_SIGN.get()" in added
    assert "TEST_SHELF.get()" in added
    sizes = {
        "entity/signs/test_wood": (64, 32),
        "entity/signs/hanging/test_wood": (64, 32),
        "gui/hanging_signs/test_wood": (16, 16),
        "block/test_shelf": (32, 32),
        "item/test_sign": (16, 16),
        "item/test_hanging_sign": (16, 16),
    }
    for path, size in sizes.items():
        assert decode_rgba(files[f"{ASSETS}/textures/{path}.png"])[:2] == size, path


def test_a_shelf_joins_its_powered_neighbours(files: dict[str, bytes]) -> None:
    parts = read(files, f"{ASSETS}/blockstates/test_shelf.json")["multipart"]
    assert len(parts) == 4 + 5 * 4
    assert {
        "apply": {"model": "realmforge:block/test_shelf_center", "y": 90},
        "when": {"AND": [{"facing": "east"}, {"powered": "true"}, {"side_chain": "center"}]},
    } in parts
    assert read(files, f"{ASSETS}/models/block/test_shelf.json") == {
        "parent": "minecraft:block/template_shelf_body",
        "textures": {
            "all": "realmforge:block/test_shelf",
            "particle": "realmforge:block/test_bare_log",
        },
    }


def test_a_signs_wall_block_clashes_with_no_other(repo: RepoPaths) -> None:
    write_wood(repo, test_wall_sign=block("test_wall_sign", "simple"))
    assert any("would clash with the block test_wall_sign" in p for p in problems_for(repo))


def test_doors_shelves_and_signs_take_their_pictures(repo: RepoPaths) -> None:
    palette = repo.root / DEFAULT_PALETTE
    palette.parent.mkdir(parents=True)
    shutil.copy(REPO_ROOT / DEFAULT_PALETTE, palette)
    write_wood(repo)
    content, _ = load_and_validate(repo)
    colour = (*min(color.rgb for color in approved.palette(repo).colors), 255)
    pictures = {
        "block/test_door_top": (16, 16, "block/test_door_top"),
        "block/test_door_bottom": (16, 16, "block/test_door_bottom"),
        "block/test_trapdoor": (16, 16, "block/test_trapdoor"),
        "item/test_door": (16, 16, "item/test_door"),
        "sign/test_wood": (64, 32, "entity/signs/test_wood"),
        "hanging_sign/test_wood": (64, 32, "entity/signs/hanging/test_wood"),
        "hanging_sign_gui/test_wood": (16, 16, "gui/hanging_signs/test_wood"),
    }
    textures = repo.root / "art" / "textures"

    def draw(name: str, width: int, height: int, holes: int = 0) -> None:
        path = textures / f"{name}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(
            encode_rgba(width, height, [(0, 0, 0, 0)] * holes + [colour] * (width * height - holes))
        )

    # All of these may have holes.
    for name, (width, height, _) in pictures.items():
        draw(name, width, height, holes=5)
    draw("block/test_shelf", 32, 32)
    assert approved.problems(repo, content) == []
    files = {repo.rel(path): data for path, data in generate_all(content, repo).items()}
    for _, _, path in pictures.values():
        assert set(decode_rgba(files[f"{ASSETS}/textures/{path}.png"])[2]) == {(0, 0, 0, 0), colour}, path

    def problem(name: str, width: int, height: int, holes: int = 0) -> str:
        draw(name, width, height, holes)
        (found,) = approved.problems(repo, content)
        (textures / f"{name}.png").unlink()
        return str(found)

    assert "transparent pixels" in problem("block/test_shelf", 32, 32, holes=1)
    assert "is 16 x 16; this texture is 32 x 32" in problem("block/test_shelf", 16, 16)
    assert "is 32 x 32; this texture is 16 x 16" in problem("block/test_trapdoor", 32, 32)
    assert "is 16 x 16; this texture is 64 x 32" in problem("sign/test_wood", 16, 16)
    assert "test_door_bottom and test_door_top, not one tile" in problem("block/test_door", 16, 16)
    assert "sign" in problem("sign/no_wood", 64, 32)


def test_a_recipe_takes_our_tag_and_a_recipe_book_group(files: dict[str, bytes]) -> None:
    assert read(files, f"{DATA}/realmforge/recipe/vaultwood_planks.json") == {
        "type": "minecraft:crafting_shapeless",
        "category": "building",
        "group": "planks",
        "ingredients": ["#realmforge:vaultwood_logs"],
        "result": {"count": 4, "id": "realmforge:vaultwood_planks"},
    }
    assert "group" not in read(files, f"{DATA}/realmforge/recipe/diorite_bricks.json")
    for registry in ("block", "item"):
        tag = read(files, f"{DATA}/realmforge/tags/{registry}/vaultwood_logs.json")["values"]
        assert set(tag) == {f"realmforge:{id_}" for id_ in LOGS}


def test_without_a_wood_there_are_no_wood_types_and_no_strippables(repo: RepoPaths) -> None:
    for path in (repo.content / "blocks").glob("*vaultwood*.yaml"):
        path.unlink()
    content, _ = load_and_validate(repo)
    files = {repo.rel(path): data for path, data in generate_all(content, repo).items()}
    assert not any("GeneratedWoodTypes" in path or "strippables" in path for path in files)
    java = files[f"{JAVA_DIR}/GeneratedBlocks.java"].decode()
    assert "NoteBlockInstrument" not in java and "FenceBlock" not in java


@pytest.mark.parametrize(
    ("id_", "change", "expected"),
    [
        ("test_slab", ("texture_of: realmforge:test_zplanks\n", ""), "a slab needs texture_of"),
        (
            "test_fence",
            ("test_zplanks", "no_planks"),
            "texture_of: realmforge:no_planks is not a block of ours",
        ),
        ("test_fence", ("realmforge:test_zplanks", "minecraft:oak_planks"), "is not a block of ours"),
        ("test_slab", ("test_zplanks", "test_log"), "is of kind pillar, and it has to be a simple"),
        ("test_bark", ("test_log", "test_zplanks"), "is of kind simple, and it has to be a pillar"),
        ("test_bark", ("test_log", "test_bark"), "realmforge:test_bark is the block itself"),
        ("test_bark", ("test_log", "vaultwood"), "name realmforge:vaultwood_log, which it shows"),
        (
            "test_log",
            ("test_bare_log", "test_zplanks"),
            "strips_to: realmforge:test_zplanks is of kind simple",
        ),
        ("test_log", ("realmforge:test_bare_log", "minecraft:oak_log"), "is not a block of ours"),
        ("test_zplanks", ("sound: wood\n", "strips_to: realmforge:test_log\n"), "only a pillar strips_to"),
        ("test_zplanks", ("sound: wood\n", "texture_of: realmforge:test_log\n"), "has a texture of its own"),
        ("test_zplanks", ("sound: wood\n", "set: test_wood\n"), "a simple has no set"),
        ("test_gate", ("set: test_wood\n", ""), "a fence_gate needs set"),
        ("test_gate", ("set: test_wood", "set: Test Wood"), "String should match pattern"),
        ("test_gate", ("sound: wood\n", ""), "a fence_gate sounds as its wood does"),
        ("test_door", ("set: test_wood\n", ""), "a door needs set"),
        (
            "test_door",
            ("set: test_wood\n", "set: test_wood\ntexture_of: realmforge:test_zplanks\n"),
            "of its own",
        ),
        (
            "test_shelf",
            ("realmforge:test_bare_log\n", "realmforge:test_bare_log\nset: test_wood\n"),
            "has no set",
        ),
        ("test_button", ("texture_of: realmforge:test_zplanks\n", ""), "a button needs texture_of"),
        ("test_sign", ("particles_of: realmforge:test_zplanks\n", ""), "a sign needs particles_of"),
        (
            "test_sign",
            ("test_zplanks", "no_planks"),
            "particles_of: realmforge:no_planks is not a block of ours",
        ),
        ("test_sign", ("test_zplanks", "test_slab"), "is of kind slab, and it has to be a simple or pillar"),
        (
            "test_door",
            ("set: test_wood\n", "set: test_wood\nparticles_of: realmforge:test_zplanks\n"),
            "particles_of",
        ),
        ("test_sign", ("id: test_sign", "id: test_board"), "a sign's id ends with _sign"),
    ],
)
def test_invalid_shapes_are_rejected(
    repo: RepoPaths, id_: str, change: tuple[str, str], expected: str
) -> None:
    text = WOOD[id_]
    at = text.rindex(change[0])
    write_wood(repo, **{id_: text[:at] + change[1] + text[at + len(change[0]) :]})
    problems = problems_for(repo)
    assert any(f"{id_}.yaml" in p and expected in p for p in problems), problems


def test_an_unknown_tag_of_ours_in_a_recipe_is_a_problem(repo: RepoPaths) -> None:
    write_wood(repo, test_zplanks=WOOD["test_zplanks"] + "recipe: {ingredients: ['#realmforge:test_logs']}\n")
    assert any("unknown tag '#realmforge:test_logs'" in p for p in problems_for(repo))


def test_a_logs_side_and_ends_take_approved_tiles(repo: RepoPaths, monkeypatch: pytest.MonkeyPatch) -> None:
    palette = repo.root / DEFAULT_PALETTE
    palette.parent.mkdir(parents=True)
    shutil.copy(REPO_ROOT / DEFAULT_PALETTE, palette)
    write_wood(repo)
    content, _ = load_and_validate(repo)
    colours = sorted(color.rgb for color in approved.palette(repo).colors)
    folder = repo.root / "art" / "textures" / "block"
    folder.mkdir(parents=True, exist_ok=True)
    tiles = {"test_log": colours[0], "test_log_top": colours[1]}
    for name, rgb in tiles.items():
        (folder / f"{name}.png").write_bytes(encode_rgba(16, 16, [(*rgb, 255)] * 256))
    assert approved.problems(repo, content) == []
    files = {repo.rel(path): data for path, data in generate_all(content, repo).items()}
    for name, rgb in tiles.items():
        assert set(decode_rgba(files[f"{ASSETS}/textures/block/{name}.png"])[2]) == {(*rgb, 255)}

    # A block that shows another one's texture takes none.
    bark = folder / "test_bark.png"
    bark.write_bytes((folder / "test_log.png").read_bytes())
    assert ["takes no tile" in str(p) for p in approved.problems(repo, content)] == [True]
    bark.unlink()

    # Only a texture the table calls see-through may have holes.
    (folder / "test_log_top.png").write_bytes(
        encode_rgba(16, 16, [(0, 0, 0, 0)] + [(*colours[1], 255)] * 255)
    )
    assert ["transparent pixels" in str(p) for p in approved.problems(repo, content)] == [True]
    side, top = approved.BLOCK_TEXTURES["pillar"]
    monkeypatch.setitem(approved.BLOCK_TEXTURES, "pillar", (side, replace(top, see_through=True)))
    assert approved.problems(repo, content) == []
