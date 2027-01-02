"""content/worldgen/: validated and copied unchanged (architecture 15.1)."""

from __future__ import annotations

import re

import pytest

from realmforge_tools.generate import generate_all
from realmforge_tools.problems import ValidationFailed
from realmforge_tools.project import RepoPaths
from realmforge_tools.schema.worldgen import OWN_TYPES, WORLDGEN_REGISTRIES
from realmforge_tools.validate import load_and_validate
from tests.conftest import write

DATA = "mod/src/generated/resources/data/realmforge"
DIMENSION = '{\n  "type": "minecraft:overworld",\n  "generator": {"type": "minecraft:debug"}\n}\n'


def problems_for(repo: RepoPaths) -> list[str]:
    with pytest.raises(ValidationFailed) as excinfo:
        load_and_validate(repo)
    return [str(p) for p in excinfo.value.problems]


def generate(repo: RepoPaths) -> dict[str, bytes]:
    content, _ = load_and_validate(repo)
    return {repo.rel(path): data for path, data in generate_all(content, repo).items()}


def test_files_are_copied_byte_for_byte_into_their_registry_folders(repo: RepoPaths) -> None:
    write(repo.content / "worldgen" / "dimension" / "shadowlands.json", DIMENSION)
    biome = '{"has_precipitation": false}  \n'
    write(repo.content / "worldgen" / "biome" / "ashen_waste.json", biome)
    files = generate(repo)
    assert files[f"{DATA}/dimension/shadowlands.json"] == DIMENSION.encode()
    assert files[f"{DATA}/worldgen/biome/ashen_waste.json"] == biome.encode()


def test_every_vanilla_datapack_worldgen_registry_has_a_directory(repo: RepoPaths) -> None:
    # The data-driven worldgen registries of 26.1.2 (RegistryDataLoader.WORLDGEN_REGISTRIES); the rest of the
    # minecraft:worldgen/* registries in the ID universe are static type registries (feature, carver, ...).
    datapack = {
        "biome",
        "configured_carver",
        "configured_feature",
        "placed_feature",
        "structure",
        "structure_set",
        "processor_list",
        "template_pool",
        "noise_settings",
        "noise",
        "density_function",
        "world_preset",
        "flat_level_generator_preset",
        "multi_noise_biome_source_parameter_list",
    }
    assert {d for d, r in WORLDGEN_REGISTRIES.items() if r.startswith("minecraft:worldgen/")} == datapack
    write(repo.content / "worldgen" / "world_preset" / "realms.json", "{}")
    assert f"{DATA}/worldgen/world_preset/realms.json" in generate(repo)


def test_worldgen_ids_join_the_universe(repo: RepoPaths) -> None:
    write(repo.content / "worldgen" / "dimension_type" / "dusk.json", "{}")
    write(
        repo.content / "worldgen" / "dimension" / "shadowlands.json",
        DIMENSION.replace("minecraft:overworld", "realmforge:dusk"),
    )
    content, universe = load_and_validate(repo)
    assert {"shadowlands", "dusk"} <= {f.id for f in content.worldgen}
    assert universe.contains("minecraft:dimension", "realmforge:shadowlands")
    assert universe.contains("minecraft:dimension_type", "realmforge:dusk")


def test_dimension_may_use_the_core_mods_dimension_type(repo: RepoPaths) -> None:
    write(repo.mod_resources / "data" / "realmforge" / "dimension_type" / "instances.json", "{}")
    write(
        repo.content / "worldgen" / "dimension" / "a.json",
        DIMENSION.replace("minecraft:overworld", "realmforge:instances"),
    )
    load_and_validate(repo)


def test_unknown_dimension_type_is_reported_with_suggestion(repo: RepoPaths) -> None:
    write(repo.content / "worldgen" / "dimension" / "a.json", DIMENSION.replace("overworld", "overwold"))
    (problem,) = problems_for(repo)
    assert "worldgen/dimension/a.json: type: unknown id 'minecraft:overwold'" in problem
    assert "did you mean: minecraft:overworld" in problem


def test_dimension_needs_a_type(repo: RepoPaths) -> None:
    write(repo.content / "worldgen" / "dimension" / "a.json", '{"generator": {}}')
    assert any("worldgen/dimension/a.json: type: a dimension needs a type" in p for p in problems_for(repo))


def test_clash_with_the_core_mods_resources_is_reported(repo: RepoPaths) -> None:
    write(repo.mod_resources / "data" / "realmforge" / "dimension" / "instances.json", "{}")
    write(repo.content / "worldgen" / "dimension" / "instances.json", DIMENSION)
    assert any(
        "realmforge:instances already exists in the core mod's resources" in p for p in problems_for(repo)
    )


@pytest.mark.parametrize(
    ("rel", "text", "expected"),
    [
        ("worldgen/biomes/a.json", "{}", "unknown worldgen location"),
        ("worldgen/a.json", "{}", "unknown worldgen location"),
        ("worldgen/biome/nested/a.json", "{}", "unknown worldgen location"),
        ("worldgen/biome/a.yaml", "{}", "only .json files are allowed"),
        ("worldgen/biome/Bad.json", "{}", "is not a lowercase snake_case id"),
        ("worldgen/biome/a.json", "{", "invalid JSON"),
        ("worldgen/biome/a.json", "[]", "expected a JSON object"),
    ],
)
def test_bad_worldgen_files_are_reported(repo: RepoPaths, rel: str, text: str, expected: str) -> None:
    write(repo.content / rel, text)
    assert any(expected in p for p in problems_for(repo)), problems_for(repo)


OUTCROP = """{"type": "realmforge:floor_outcrop", "config": {"diameter": [6, 10], "edge_height": 2,
  "peak_height": [3, 4], "stones": ["minecraft:stone", "minecraft:tuff"]}}"""
PILLARS = """{"type": "minecraft:add", "argument1": 1.0, "argument2": {"type": "realmforge:free_pillars",
  "noise": "minecraft:cave_layer", "clear_of": {"type": "constant", "argument": 0.0}}}"""
ROUTER = (
    '{"noise_router": {"final_density": {"type": "max", "argument1": "minecraft:zero", "argument2": %s}}}'
)


def test_our_own_feature_and_density_function_types_are_known(repo: RepoPaths) -> None:
    worldgen = repo.content / "worldgen"
    write(worldgen / "configured_feature" / "outcrop.json", OUTCROP)
    write(worldgen / "placed_feature" / "outcrop.json", '{"feature": "realmforge:outcrop", "placement": []}')
    write(
        worldgen / "biome" / "cave.json", '{"features": [[], ["realmforge:outcrop", "minecraft:ore_dirt"]]}'
    )
    write(worldgen / "density_function" / "pillars.json", PILLARS)
    write(worldgen / "noise_settings" / "cave.json", ROUTER % PILLARS)
    load_and_validate(repo)


def test_our_own_types_are_the_ones_the_core_mod_registers() -> None:
    source = RepoPaths().root / (
        "mod/src/main/java/io/github/matejkadlec/realmforge/world/WorldgenTypes.java"
    )
    registered: dict[str, set[str]] = {}
    for register, name in re.findall(r'(\w+)\.register\("(\w+)"', source.read_text(encoding="utf-8")):
        registered.setdefault(register, set()).add(f"realmforge:{name}")
    assert registered == {
        "FEATURES": OWN_TYPES["minecraft:worldgen/feature"],
        "DENSITY_FUNCTIONS": OWN_TYPES["minecraft:worldgen/density_function_type"],
    }


@pytest.mark.parametrize(
    ("rel", "text", "expected"),
    [
        (
            "configured_feature/a.json",
            OUTCROP.replace("outcrop", "outcorp"),
            "type: unknown id 'realmforge:floor_outcorp'",
        ),
        ("configured_feature/a.json", '{"type": "minecraft:oer"}', "type: unknown id 'minecraft:oer'"),
        (
            "configured_feature/a.json",
            OUTCROP.replace(":tuff", ":tufff"),
            "config.stones.1: unknown id 'minecraft:tufff'",
        ),
        ("placed_feature/a.json", '{"feature": "realmforge:gone"}', "feature: unknown id 'realmforge:gone'"),
        ("biome/a.json", '{"features": [[], ["realmforge:gone"]]}', "features.1.0: unknown id"),
        (
            "density_function/a.json",
            PILLARS.replace("free_pillars", "free_pilars"),
            "argument2.type: unknown id 'realmforge:free_pilars'",
        ),
        (
            "noise_settings/a.json",
            ROUTER % PILLARS.replace("cave_layer", "cave_lair"),
            "noise_router.final_density.argument2.argument2.noise: unknown id 'minecraft:cave_lair'",
        ),
    ],
)
def test_unknown_worldgen_references_are_reported(
    repo: RepoPaths, rel: str, text: str, expected: str
) -> None:
    write(repo.content / "worldgen" / rel, text)
    (problem,) = problems_for(repo)
    assert f"worldgen/{rel}: {expected}" in problem
