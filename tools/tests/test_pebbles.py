"""Pebbles on a realm's floor (kind ``pebbles``, RLM-900): their seeded models, blockstate, item, loot and worldgen."""

from __future__ import annotations

import json
from typing import Any

import pytest

from realmforge_tools.generate import generate_all, pebbles
from realmforge_tools.problems import ValidationFailed
from realmforge_tools.project import RepoPaths
from realmforge_tools.rooms.block_states import is_full
from realmforge_tools.validate import load_and_validate
from tests.conftest import write

ASSETS = "mod/src/generated/resources/assets/realmforge"
DATA = "mod/src/generated/resources/data/realmforge"
STONES = {"vaultstone_pebbles": "vaultstone", "mottlestone_pebbles": "mottlestone"}
PEBBLES = """id: rubble
name: {en_us: Rubble}
kind: pebbles
texture_of: realmforge:vaultstone
hardness: 0
blast_resistance: 0
sound: stone
map_color: stone
creative_tabs: [minecraft:natural_blocks]
"""


@pytest.fixture(scope="module")
def files() -> dict[str, bytes]:
    repo = RepoPaths()
    content, _ = load_and_validate(repo)
    return {repo.rel(path): data for path, data in generate_all(content, repo).items()}


def read(files: dict[str, bytes], path: str) -> Any:
    return json.loads(files[path])


@pytest.mark.parametrize(("block", "stone"), STONES.items())
def test_six_models_of_one_to_three_small_stones(files: dict[str, bytes], block: str, stone: str) -> None:
    counts = []
    for number in range(1, 7):
        model = read(files, f"{ASSETS}/models/block/{block}_{number}.json")
        assert set(model["textures"].values()) == {f"realmforge:block/{stone}"}
        counts.append(len(model["elements"]))
        boxes = []
        for element in model["elements"]:
            (x0, y0, z0), (x1, y1, z1) = element["from"], element["to"]
            assert (y0, y1) == (0, 1)
            shorter, longer = sorted((x1 - x0, z1 - z0))
            assert 2 <= shorter <= 4 and 3 <= longer <= 5
            # A free pixel to the block's edge, and to every other stone.
            assert min(x0, z0) >= 1 and max(x1, z1) <= 15
            for ox0, oz0, ox1, oz1 in boxes:
                assert x1 < ox0 or ox1 < x0 or z1 < oz0 or oz1 < z0
            boxes.append((x0, z0, x1, z1))
            # One pixel of the tile for each pixel of a face, and no face nobody sees.
            sizes = {"up": (x1 - x0, z1 - z0)}
            sizes |= dict.fromkeys(("north", "south"), (x1 - x0, 1)) | dict.fromkeys(
                ("west", "east"), (z1 - z0, 1)
            )
            assert set(element["faces"]) == set(sizes)
            for side, face in element["faces"].items():
                u0, v0, u1, v1 = face["uv"]
                assert (u1 - u0, v1 - v0) == sizes[side], side
                assert min(face["uv"]) >= 0 and max(face["uv"]) <= 16
    assert counts == [1, 1, 2, 2, 3, 3]


@pytest.mark.parametrize("block", STONES)
def test_the_blockstate_has_every_model_in_four_turns(files: dict[str, bytes], block: str) -> None:
    variants = read(files, f"{ASSETS}/blockstates/{block}.json")["variants"]
    assert list(variants) == [""]
    assert {(each["model"], each.get("y", 0)) for each in variants[""]} == {
        (f"realmforge:block/{block}_{number}", turn) for number in range(1, 7) for turn in (0, 90, 180, 270)
    }
    assert len(variants[""]) == 24


def test_the_stones_are_the_same_every_time_and_differ_by_block() -> None:
    first = pebbles.models("rubble", "vaultstone")
    assert first == pebbles.models("rubble", "vaultstone")
    assert len({str(pebbles.stones(f"seed {n}", 3)) for n in range(20)}) == 20
    other = pebbles.models("debris", "vaultstone")
    assert first["models/block/rubble_1.json"] != other["models/block/debris_1.json"]


@pytest.mark.parametrize("block", STONES)
def test_the_item_is_flat_and_the_block_drops_itself(files: dict[str, bytes], block: str) -> None:
    assert read(files, f"{ASSETS}/models/item/{block}.json") == {
        "parent": "minecraft:item/generated",
        "textures": {"layer0": f"realmforge:item/{block}"},
    }
    assert f"{ASSETS}/textures/item/{block}.png" in files
    assert f"{ASSETS}/textures/block/{block}.png" not in files
    (pool,) = read(files, f"{DATA}/loot_table/blocks/{block}.json")["pools"]
    assert [entry["name"] for entry in pool["entries"]] == [f"realmforge:{block}"]
    assert not is_full(f"realmforge:{block}")


def test_undervaults_last_step_lays_each_on_its_stone_and_then_matches_them(files: dict[str, bytes]) -> None:
    steps = read(files, f"{DATA}/worldgen/biome/undervault.json")["features"]
    assert steps[10] == [
        "realmforge:pebbles_vaultstone_undervault",
        "realmforge:pebbles_mottlestone_undervault",
        "realmforge:match_pebbles_undervault",
    ]
    for block, stone in STONES.items():
        name = f"pebbles_{stone}_undervault"
        config = read(files, f"{DATA}/worldgen/configured_feature/{name}.json")["config"]
        assert config["to_place"]["state"]["Name"] == f"realmforge:{block}"
        placement = read(files, f"{DATA}/worldgen/placed_feature/{name}.json")["placement"]
        (predicate,) = (
            each["predicate"] for each in placement if each["type"].endswith("block_predicate_filter")
        )
        assert predicate["predicates"][1]["blocks"] == f"realmforge:{stone}"
    config = read(files, f"{DATA}/worldgen/configured_feature/match_pebbles_undervault.json")["config"]
    assert config["pebbles"] == {
        f"realmforge:{stone}": f"realmforge:{block}" for block, stone in STONES.items()
    }


def test_valid_pebbles_load(repo: RepoPaths) -> None:
    write(repo.content / "blocks/rubble.yaml", PEBBLES)
    load_and_validate(repo)


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("texture_of: realmforge:vaultstone\n", "", "texture_of"),
        ("realmforge:vaultstone", "realmforge:vaultwood_planks_gone", "vaultwood_planks_gone"),
        ("realmforge:vaultstone", "realmforge:stone_grass", "stone_grass"),
        ("hardness: 0\n", "hardness: 1\n", "pebbles break instantly"),
        ("blast_resistance: 0\n", "blast_resistance: 0\ntool: pickaxe\n", "pebbles break instantly"),
    ],
)
def test_wrong_pebbles_are_refused(repo: RepoPaths, old: str, new: str, message: str) -> None:
    write(repo.content / "blocks/rubble.yaml", PEBBLES.replace(old, new, 1))
    with pytest.raises(ValidationFailed, match=message):
        load_and_validate(repo)


def test_match_pebbles_names_blocks_that_exist(repo: RepoPaths) -> None:
    path = repo.content / "worldgen/configured_feature/match_pebbles_undervault.json"
    write(path, path.read_text().replace("realmforge:mottlestone_pebbles", "realmforge:mottlestone_rocks"))
    with pytest.raises(ValidationFailed, match="mottlestone_rocks"):
        load_and_validate(repo)
