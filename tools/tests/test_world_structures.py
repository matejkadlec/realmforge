"""content/structures/ (RLM-858): our own names for world structures, as structure tags (architecture 15.6), and the
groups, titles and registries the Wayfarer's Compass takes from them (RLM-319, architecture 15.7)."""

from __future__ import annotations

import json

import pytest

from realmforge_tools.generate import generate_all
from realmforge_tools.generate.world_structures import structure_tag
from realmforge_tools.problems import ValidationFailed
from realmforge_tools.project import RepoPaths
from realmforge_tools.schema.world_structure import WorldStructureDef, title_of
from realmforge_tools.validate import load_and_validate
from tests.conftest import write

TAGS = "mod/src/generated/resources/data/realmforge/tags/worldgen/structure"
MINE = """\
id: old_mine
name: {en_us: the Old Mine}
realm: overworld
group: mines
structures: [minecraft:end_city, minecraft:fortress]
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
        MINE.replace("minecraft:fortress]", "minecraft:fortress, towns:mine]"),
    )
    assert json.loads(generate(repo)[f"{TAGS}/old_mine.json"]) == {
        "values": [
            "minecraft:end_city",
            "minecraft:fortress",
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
            MINE.replace("minecraft:fortress]", "minecraft:fortres]"),
            "structures/old_mine.yaml: structures.1: unknown id 'minecraft:fortres' in registry "
            "minecraft:worldgen/structure (did you mean: minecraft:fortress",
        ),
        (
            MINE.replace("minecraft:fortress]", "towns:mine]"),
            "structures.1: unknown id 'towns:mine'",
        ),
        (
            MINE.replace("minecraft:fortress]", "minecraft:ancient_city]"),
            "minecraft:ancient_city is content/structures/ancient_city.yaml already",
        ),
        (
            MINE.replace("realm: overworld", "realm: moon"),
            "structures/old_mine.yaml: realm: unknown realm 'moon' (content/realms/)",
        ),
        (MINE.replace("[minecraft:end_city, minecraft:fortress]", "[]"), "at least 1 item"),
        (MINE.replace("minecraft:end_city", "minecraft:fortress"), "duplicate entries"),
        (MINE.replace("minecraft:fortress]", "'#minecraft:fortress']"), "String should match pattern"),
        (MINE.replace("id: old_mine", "id: mine"), "old_mine"),
        (
            MINE.replace("group: mines", "group: moons"),
            "structures/old_mine.yaml: group: unknown group 'moons' (content/structure_groups/)",
        ),
        (
            MINE.replace("the Old Mine", "a Mineshaft"),
            "structures/old_mine.yaml: title: content/structures/mineshaft.yaml is called 'Mineshaft' too",
        ),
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
        WorldStructureDef.model_validate(
            {"id": "a", "realm": "overworld", "group": "mines", "structures": ["minecraft:igloo"]}
        )


# Structures of the pack that no compass needs to find: the Nether's and the End's, which no realm of ours holds yet, and
# what no structure set of their mod places.
NOT_IN_OUR_REALMS = {
    *(f"minecraft:{path}" for path in ("bastion_remnant", "end_city", "fortress", "nether_fossil")),
    "minecraft:ruined_portal_nether",
    "betterdungeons:small_nether_dungeon",
    *(
        f"nova_structures:{path}"
        for path in (
            *("end_castle", "end_lighthouse", "end_ship", "hamlet", "nether_keep", "nether_port"),
            *(f"nether_skeleton_tower_{kind}" for kind in ("crimson", "fort", "soul", "warped")),
            *("piglin_camp", "piglin_camp_collony", "piglin_donjon", "piglin_outstation", "sealing_halls"),
            # In no structure set: Dungeons and Taverns builds them from other structures or not at all.
            *("bogged_camp", "parched_camp", "remnant_lava_chicken", "stray_camp"),
        )
    ),
}


def test_every_structure_of_the_pack_has_a_place_the_compass_finds() -> None:
    """A structure a mod update adds or renames fails here until it gets an entry, so the Wayfarer's Compass never misses
    one (RLM-319). What Structurify switches off generates nowhere, so it has none."""
    content, universe = load_and_validate(RepoPaths())
    config = json.loads((RepoPaths().root / "pack" / "config" / "structurify.json").read_text("utf-8"))
    off = {entry["name"] for entry in config["structures"] if entry.get("is_disabled")}
    places = {structure for entry in content.structures for structure in entry.model.structures}
    assert universe.registries["minecraft:worldgen/structure"] == places | off | NOT_IN_OUR_REALMS
    assert not places & (off | NOT_IN_OUR_REALMS)


def test_every_group_has_a_place() -> None:
    content, _ = load_and_validate(RepoPaths())
    assert {e.model.id for e in content.structure_groups} == {e.model.group for e in content.structures}


@pytest.mark.parametrize(
    ("name", "title"),
    [
        ("the Catacombs", "Catacombs"),
        ("an Ancient City", "Ancient City"),
        ("a Witch's Hut", "Witch's Hut"),
        ("Theed", "Theed"),
        ("the", "The"),
    ],
)
def test_a_title_is_the_name_without_its_article(name: str, title: str) -> None:
    assert title_of(name) == title


def test_places_and_groups_are_registry_entries(repo: RepoPaths) -> None:
    write(repo.content / "structures" / "old_mine.yaml", MINE)
    files = generate(repo)
    data = "mod/src/generated/resources/data/realmforge/realmforge"
    assert json.loads(files[f"{data}/world_structure/old_mine.json"]) == {
        "name": "world_structure.realmforge.old_mine.name",
        "realm": "overworld",
        "group": "mines",
        "title": "world_structure.realmforge.old_mine.title",
    }
    assert json.loads(files[f"{data}/structure_group/mines.json"])["name"] == (
        "structure_group.realmforge.mines.name"
    )
    lang = json.loads(files["mod/src/generated/resources/assets/realmforge/lang/en_us.json"])
    assert lang["world_structure.realmforge.old_mine.title"] == "Old Mine"


def test_two_groups_never_share_an_order(repo: RepoPaths) -> None:
    write(
        repo.content / "structure_groups" / "pits.yaml",
        "id: pits\nname: {en_us: Pits}\norder: 1\nicon: minecraft:no_such_item\n",
    )
    found = problems_for(repo)
    assert any("structure_groups/pits.yaml: order: " in p and "has order 1 too" in p for p in found), found
    assert any("structure_groups/pits.yaml: icon: unknown id 'minecraft:no_such_item'" in p for p in found)
