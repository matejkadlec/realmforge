"""What an item like the Wayfarer's Compass is made of (RLM-319): its needle's 32 pictures and the loot modifier of the
first loot container a player opens (architecture 13, 15.7)."""

from __future__ import annotations

import json

import pytest
from PIL import Image

from realmforge_tools.generate import generate_all
from realmforge_tools.problems import ValidationFailed
from realmforge_tools.project import RepoPaths
from realmforge_tools.schema.item import NEEDLE_FRAMES, ItemDef, needle_frames
from realmforge_tools.validate import load_and_validate
from tests.conftest import write

ASSETS = "mod/src/generated/resources/assets/realmforge"
MODIFIERS = "mod/src/generated/resources/data/realmforge/loot_modifiers/first_container"
POINTER = """\
id: pointer
name: {en_us: Pointer}
max_stack_size: 1
needle: true
first_container:
  except_tables: ["minecraft:chests/village/"]
  except_structures: ["minecraft:igloo", "#realmforge:village"]
"""


def generate(repo: RepoPaths) -> dict[str, bytes]:
    content, _ = load_and_validate(repo)
    return {repo.rel(path): data for path, data in generate_all(content, repo).items()}


def frame_at(model: dict, turn: float) -> str:
    """The model vanilla's range dispatch picks at ``turn``: the last entry whose threshold is not above the value."""
    value = turn * model["scale"]
    return [entry["model"]["model"] for entry in model["entries"] if entry["threshold"] <= value][-1]


def test_a_needle_turns_through_32_pictures(repo: RepoPaths) -> None:
    write(repo.content / "items" / "pointer.yaml", POINTER)
    files = generate(repo)
    model = json.loads(files[f"{ASSETS}/items/pointer.json"])["model"]
    assert (model["type"], model["property"], model["target"]) == (
        "minecraft:range_dispatch",
        "minecraft:compass",
        "lodestone",
    )
    # Straight ahead, a quarter turn clockwise, and just short of a full turn, which is straight ahead again.
    assert frame_at(model, 0.0) == "realmforge:item/pointer_00"
    assert frame_at(model, 0.25) == "realmforge:item/pointer_08"
    assert frame_at(model, 0.5) == "realmforge:item/pointer_16"
    assert frame_at(model, 0.97) == "realmforge:item/pointer_31"
    assert frame_at(model, 0.999) == "realmforge:item/pointer_00"
    for name in needle_frames("pointer"):
        assert json.loads(files[f"{ASSETS}/models/item/{name}.json"])["textures"] == {
            "layer0": f"realmforge:item/{name}"
        }
        assert f"{ASSETS}/textures/item/{name}.png" in files
    assert f"{ASSETS}/models/item/pointer.json" not in files


def test_the_compass_has_all_its_pictures() -> None:
    drawn = RepoPaths().root / "art" / "textures" / "item"
    pictures = {(drawn / f"{name}.png").read_bytes() for name in needle_frames("wayfarers_compass")}
    assert len(pictures) == NEEDLE_FRAMES


def test_the_compass_leaves_room_in_its_slot() -> None:
    """14 x 12 like vanilla's compass, never the whole slot (RLM-1046), and its hand never reaches out of the case."""
    drawn = RepoPaths().root / "art" / "textures" / "item"
    for name in needle_frames("wayfarers_compass"):
        with Image.open(drawn / f"{name}.png") as picture:
            assert picture.convert("RGBA").getchannel("A").getbbox() == (1, 2, 15, 14), name


def test_the_first_container_is_a_loot_modifier(repo: RepoPaths) -> None:
    write(repo.content / "items" / "pointer.yaml", POINTER)
    assert json.loads(generate(repo)[f"{MODIFIERS}/pointer.json"]) == {
        "type": "realmforge:first_container",
        "conditions": [],
        "item": "realmforge:pointer",
        "except_tables": ["minecraft:chests/village/"],
        "except_structures": ["#realmforge:village", "minecraft:igloo"],
    }


def test_what_the_first_container_leaves_out_exists(repo: RepoPaths) -> None:
    broken = POINTER.replace("chests/village/", "chests/hamlet/").replace(
        "#realmforge:village", "#realmforge:vilage"
    )
    write(repo.content / "items" / "pointer.yaml", broken)
    with pytest.raises(ValidationFailed) as excinfo:
        load_and_validate(repo)
    found = [str(problem) for problem in excinfo.value.problems]
    assert any("except_tables.0: no loot table starts with 'minecraft:chests/hamlet/'" in p for p in found), (
        found
    )
    assert any("except_structures.1: unknown tag '#realmforge:vilage'" in p for p in found), found


@pytest.mark.parametrize("missing", ["needle", "max_stack_size"])
def test_an_item_that_finds_places_points_at_one(missing: str) -> None:
    item = {
        "id": "finder",
        "name": {"en_us": "Finder"},
        "use": "find_places",
        "needle": True,
        "max_stack_size": 1,
    }
    ItemDef.model_validate(item)
    del item[missing]
    with pytest.raises(ValueError, match="has a needle and stacks to 1"):
        ItemDef.model_validate(item)
