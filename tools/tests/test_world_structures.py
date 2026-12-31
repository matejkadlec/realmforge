"""content/structures/ (RLM-858): our own names for world structures, as structure tags (architecture 15.6)."""

from __future__ import annotations

import json

import pytest

from realmforge_tools.generate import generate_all
from realmforge_tools.generate.world_structures import structure_tag
from realmforge_tools.problems import ValidationFailed
from realmforge_tools.project import RepoPaths
from realmforge_tools.schema.world_structure import WorldStructureDef
from realmforge_tools.validate import load_and_validate
from tests.conftest import write

TAGS = "mod/src/generated/resources/data/realmforge/tags/worldgen/structure"
MINE = """\
id: old_mine
name: {en_us: the Old Mine}
realm: overworld
structures: [minecraft:mineshaft_mesa, minecraft:mineshaft]
"""


def add_mod_structure(repo: RepoPaths, structure: str) -> None:
    """Puts another mod's structure into the pack snapshot (ADR 0088)."""
    path = repo.id_universe / "pack.json"
    pack = json.loads(path.read_text("utf-8"))
    pack["mods"]["towns"] = {
        "version": "1",
        "registries": {"minecraft:worldgen/structure": [structure]},
        "tags": {},
    }
    path.write_text(json.dumps(pack), "utf-8")


def problems_for(repo: RepoPaths) -> list[str]:
    with pytest.raises(ValidationFailed) as excinfo:
        load_and_validate(repo)
    return [str(p) for p in excinfo.value.problems]


def generate(repo: RepoPaths) -> dict[str, bytes]:
    content, _ = load_and_validate(repo)
    return {repo.rel(path): data for path, data in generate_all(content, repo).items()}


def test_the_ancient_city_is_an_entry() -> None:
    content, universe = load_and_validate(RepoPaths())
    entry = next(e.model for e in content.structures if e.model.id == "ancient_city")
    assert (entry.realm, entry.structures) == ("overworld", ["minecraft:ancient_city"])
    assert universe.contains_tag("minecraft:worldgen/structure", "realmforge:ancient_city")


def test_an_entry_becomes_a_structure_tag(repo: RepoPaths) -> None:
    add_mod_structure(repo, "towns:mine")
    write(
        repo.content / "structures" / "old_mine.yaml",
        MINE.replace("minecraft:mineshaft]", "minecraft:mineshaft, towns:mine]"),
    )
    assert json.loads(generate(repo)[f"{TAGS}/old_mine.json"]) == {
        "values": [
            "minecraft:mineshaft",
            "minecraft:mineshaft_mesa",
            {"id": "towns:mine", "required": False},
        ]
    }


def test_only_another_mods_entry_is_optional_in_a_tag() -> None:
    assert structure_tag(["#towns:all", "#realmforge:old_mine", "realmforge:hall"]) == {
        "values": ["#realmforge:old_mine", {"id": "#towns:all", "required": False}, "realmforge:hall"]
    }


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (
            MINE.replace("minecraft:mineshaft]", "minecraft:mineshift]"),
            "structures/old_mine.yaml: structures.1: unknown id 'minecraft:mineshift' in registry "
            "minecraft:worldgen/structure (did you mean: minecraft:mineshaft",
        ),
        (
            MINE.replace("minecraft:mineshaft]", "towns:mine]"),
            "structures.1: unknown id 'towns:mine'",
        ),
        (
            MINE.replace("minecraft:mineshaft]", "minecraft:ancient_city]"),
            "minecraft:ancient_city is content/structures/ancient_city.yaml already",
        ),
        (
            MINE.replace("realm: overworld", "realm: moon"),
            "structures/old_mine.yaml: realm: unknown realm 'moon' (content/realms/)",
        ),
        (MINE.replace("[minecraft:mineshaft_mesa, minecraft:mineshaft]", "[]"), "at least 1 item"),
        (MINE.replace("minecraft:mineshaft_mesa", "minecraft:mineshaft"), "duplicate entries"),
        (MINE.replace("minecraft:mineshaft]", "'#minecraft:mineshaft']"), "String should match pattern"),
        (MINE.replace("id: old_mine", "id: mine"), "old_mine"),
    ],
)
def test_validation_refuses_a_broken_entry(repo: RepoPaths, text: str, expected: str) -> None:
    write(repo.content / "structures" / "old_mine.yaml", text)
    found = problems_for(repo)
    assert any(expected in p for p in found), found


def test_a_floor_must_name_an_entry_that_exists(repo: RepoPaths) -> None:
    rules = repo.content / "dimensions" / "overworld.yaml"
    write(rules, rules.read_text("utf-8").replace("#realmforge:ancient_city", "#realmforge:ancient_cty"))
    assert any(
        "structure_floors.0.structure: unknown tag '#realmforge:ancient_cty'" in p for p in problems_for(repo)
    )


def test_the_name_is_required() -> None:
    with pytest.raises(ValueError, match="name"):
        WorldStructureDef.model_validate({"id": "a", "realm": "overworld", "structures": ["minecraft:igloo"]})
