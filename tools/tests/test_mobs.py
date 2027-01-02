"""Custom mobs (content/mobs/): validation and generation (architecture 14.2; W3, RLM-33)."""

from __future__ import annotations

import json
import math
import re
import struct

import pytest

from realmforge_tools.art.mob_models import BONES
from realmforge_tools.formats.png import Rgba, decode_rgba
from realmforge_tools.generate import generate_all
from realmforge_tools.generate.mobs import (
    MOSS_CLUMP,
    SLAM_SECONDS,
    TEXTURE_SIZES,
    WHITE,
    PlaceholderModel,
    animations,
    placeholder_model,
    placeholder_texture,
)
from realmforge_tools.problems import ValidationFailed
from realmforge_tools.project import RepoPaths
from realmforge_tools.schema.mob import TRASH_LOOT, MobDef
from realmforge_tools.validate import load_and_validate
from tests.conftest import drop_mob_ranks, drop_unused_mob_art, write

LANG = "mod/src/generated/resources/assets/realmforge/lang/en_us.json"
ASSETS = "mod/src/generated/resources/assets/realmforge"
LOOT = "mod/src/generated/resources/data/realmforge/loot_table/entities"
TAGS = "mod/src/generated/resources/data/realmforge/tags/entity_type"
REGISTRATIONS = "mod/src/generated/java/io/github/matejkadlec/realmforge/generated/GeneratedMobs.java"
EXPECTATIONS = (
    "qa-mod/src/generated/java/io/github/matejkadlec/realmforge/qa/generated/GeneratedMobExpectations.java"
)

MELEE = """name: {en_us: Hewn Brute}
archetype: melee
size: {width: 0.9, height: 2.2}
attributes: {max_health: 30, attack_damage: 5, movement_speed: 0.2}
model: {color: '#8C8577'}
"""

VARIANTS = """variants:
  - {id: sapphire, accent: '#2F64D6', loot: [{item: minecraft:diamond, chance_percent: 20, looting_chance_percent: 5}]}
  - {id: ruby, accent: '#C42638', weight: 2}
"""


def problems_for(repo: RepoPaths) -> list[str]:
    with pytest.raises(ValidationFailed) as excinfo:
        load_and_validate(repo)
    return [str(p) for p in excinfo.value.problems]


def assert_problem(repo: RepoPaths, expected: str) -> None:
    problems = problems_for(repo)
    assert any(expected in p for p in problems), problems


def generate(repo: RepoPaths) -> dict[str, bytes]:
    content, _ = load_and_validate(repo)
    return {repo.rel(path): data for path, data in generate_all(content, repo).items()}


def mob(repo: RepoPaths, name: str, body: str) -> None:
    write(repo.content / "mobs" / f"{name}.yaml", f"id: {name}\n{body}")


def mob_model(**fields: object) -> MobDef:
    data = {
        "id": "hewn_brute",
        "name": {"en_us": "Hewn Brute"},
        "archetype": "melee",
        "size": {"width": 0.9, "height": 2.2},
        "attributes": {"max_health": 30, "attack_damage": 5, "movement_speed": 0.2},
        "model": {"color": "#8C8577"},
        **fields,
    }
    return MobDef.model_validate(data)


def test_repository_mobs_are_the_hewn_and_the_rubble_slime() -> None:
    content, universe = load_and_validate(RepoPaths())
    # The bosses' bodies, the test titan and Astone, have their own tests (test_bosses.py), and so has a mob that looks
    # like another (below).
    mobs = {
        entry.model.id: entry.model
        for entry in content.mobs
        if entry.model.archetype != "boss" and entry.model.model.like is None
    }
    assert {mob_id: model.archetype for mob_id, model in mobs.items()} == {
        "boulder_lurker": "melee",
        "hewn_chanter": "caster",
        "hewn_hound": "melee",
        "hewn_sentinel": "melee",
        "rubble_slime": "slime",
        "test_boulder": "melee",
        "test_brawler": "melee",
        "test_hound": "melee",
        "test_hurler": "melee",
    }
    # The GameTests' mobs with abilities (RLM-931, RLM-1009) or on four legs (RLM-933), no creatures of Undervault.
    for name in [name for name in mobs if name.startswith("test_")]:
        del mobs[name]
    assert all(model.tags == ["realmforge:stone_creatures"] for model in mobs.values())
    # RLM-350: as big as vanilla's slime in every size.
    slime = mobs.pop("rubble_slime")
    assert (slime.size.width, slime.size.height) == (0.52, 0.52)
    # The low, light and fast Hewn (RLM-935), without loot until RLM-988.
    hound = mobs.pop("hewn_hound")
    assert (hound.size.height, hound.attributes.armor, hound.loot) == (1.3, 0, [])
    # The boulder that lies in wait (RLM-936), the slowest of them.
    lurker = mobs.pop("boulder_lurker")
    assert (lurker.idle, lurker.attributes.movement_speed) == ("lurk", 0.2)
    assert [drop.item for drop in lurker.loot] == ["realmforge:mottlestone", "realmforge:magic_stone_dust"]
    # Matěj's playtest, 2026-10-23: about 3 blocks tall, Undervault's stone creatures, Sentinels of three gems.
    assert all(model.size.height == 3 for model in mobs.values())
    assert [variant.id for variant in mobs["hewn_sentinel"].variants] == ["sapphire", "ruby", "topaz"]
    assert universe.contains("minecraft:sound_event", "realmforge:entity.hewn_sentinel.step")


@pytest.mark.parametrize(
    ("fields", "expected"),
    [
        ({"archetype": "caster"}, "a caster names its spells"),
        (
            {"caster": {"spells": ["realmforge:stoneform"], "kiting": {"step_blocks": 2}}},
            "caster is only for archetype caster, not melee",
        ),
        (
            {
                "archetype": "caster",
                "caster": {"spells": ["realmforge:stoneform"]},
                "melee": {"attack_interval_seconds": 1.5},
            },
            "melee is only for archetypes melee and boss, not caster",
        ),
        (
            {
                "archetype": "caster",
                "caster": {"spells": ["realmforge:stoneform"]},
                "sounds": {"attack": "realmforge:entity.hewn_sentinel.attack"},
            },
            "sounds.attack is only for archetypes melee and boss: a caster never swings",
        ),
        ({"archetype": "summoner"}, "Input should be 'melee', 'caster', 'boss' or 'slime'"),
        ({"size": {"width": 0.1, "height": 2}}, "Input should be greater than or equal to 0.3"),
        ({"attributes": {"max_health": 0, "attack_damage": 1, "movement_speed": 0.2}}, "greater than 0"),
        (
            {
                "loot": [
                    {"item": "minecraft:iron_ingot"},
                    {"item": "minecraft:iron_ingot", "chance_percent": 5},
                ]
            },
            "one drop per item: minecraft:iron_ingot",
        ),
        (
            {"loot": [{"item": "minecraft:iron_ingot", "count": {"min": 3, "max": 2}}]},
            "min \\(3\\) is more than max",
        ),
        ({"loot": [{"item": "minecraft:iron_ingot", "chance_percent": 0}]}, "greater than 0"),
        (
            {"loot": [{"item": "minecraft:iron_ingot", "looting_chance_percent": 5}]},
            "looting_chance_percent raises a chance below 100 percent",
        ),
        ({"idle": "wander"}, "Input should be 'stroll', 'guard' or 'lurk'"),
        ({"melee": {"attack_interval_seconds": 0.1}}, "attack_interval_seconds is 0.25 to 5 seconds"),
        ({"melee": {"knock_up_blocks": 4}}, "less than or equal to 3"),
        ({"variants": [{"id": "ruby", "accent": "#C42638"}]}, "a mob of one kind needs no variants"),
        (
            {"variants": [{"id": "ruby", "accent": "#C42638"}, {"id": "ruby", "accent": "#C42639"}]},
            "one variant per id: ruby",
        ),
        (
            {
                "loot": [{"item": "minecraft:diamond"}],
                "variants": [
                    {"id": "ruby", "accent": "#C42638", "loot": [{"item": "minecraft:diamond"}]},
                    {"id": "topaz", "accent": "#E3A92B"},
                ],
            },
            "one drop per item: minecraft:diamond",
        ),
        ({"model": {"color": "#8C8577", "eyes": "gem"}}, "gem eyes take their pupils from the variants"),
        ({"model": {"color": "#8C8577", "build": "giant"}}, "Input should be 'humanoid', 'slim', 'golem'"),
        ({"sounds": {"step": "quiet"}}, "sounds.step"),
    ],
)
def test_invalid_mobs_are_rejected(fields: dict, expected: str) -> None:
    with pytest.raises(ValueError, match=expected):
        mob_model(**fields)


def test_a_mob_drops_no_trash(repo: RepoPaths) -> None:
    assert "minecraft:iron_nugget" in TRASH_LOOT
    mob(repo, "hewn_brute", MELEE + "loot:\n  - {item: minecraft:iron_nugget, count: {min: 1, max: 3}}\n")
    assert_problem(repo, "loot.0.item: minecraft:iron_nugget is trash loot")


def test_a_variants_loot_is_checked_too(repo: RepoPaths) -> None:
    mob(
        repo,
        "hewn_brute",
        MELEE
        + "variants:\n  - {id: a, accent: '#000000', loot: [{item: minecraft:iron_ingots}]}\n"
        + "  - {id: b, accent: '#FFFFFF'}\n",
    )
    assert_problem(repo, "variants.0.loot.0.item: unknown id 'minecraft:iron_ingots'")


def test_loot_items_must_exist(repo: RepoPaths) -> None:
    mob(repo, "hewn_brute", MELEE + "loot:\n  - {item: minecraft:iron_ingots}\n")
    assert_problem(repo, "loot.0.item: unknown id 'minecraft:iron_ingots'")


def test_sounds_must_exist(repo: RepoPaths) -> None:
    mob(repo, "hewn_brute", MELEE + "sounds: {hurt: minecraft:block.stone.hurt}\n")
    assert_problem(repo, "sounds.hurt: unknown id 'minecraft:block.stone.hurt'")


def test_a_mob_may_walk_silently(repo: RepoPaths) -> None:
    mob(repo, "hewn_brute", MELEE + "sounds: {step: silent, hurt: realmforge:entity.hewn_sentinel.hurt}\n")
    registrations = generate(repo)[REGISTRATIONS].decode()
    assert 'CustomMobSpec.id("realmforge:entity.hewn_sentinel.hurt")' in registrations
    assert "Optional.empty(), true,\n" in registrations


def test_a_mob_may_ignore_armor_and_drain_magic_shields(repo: RepoPaths) -> None:
    # RLM-580: Astone's hits ignore 15 % of a player's armor and drain 15 % more of a magic shield.
    stats = (
        "movement_speed: 0.2, armor_shred_percent: 25, magic_shield_damage_percent: 40, "
        "armor_wear_reduction_percent: 60}"
    )
    mob(repo, "hewn_brute", MELEE.replace("movement_speed: 0.2}", stats))
    registrations = generate(repo)[REGISTRATIONS].decode()
    assert ".add(GeneratedStats.ARMOR_SHRED, 0.25)" in registrations
    assert ".add(GeneratedStats.MAGIC_SHIELD_DAMAGE, 0.4)" in registrations
    assert ".add(GeneratedStats.ARMOR_WEAR_REDUCTION, 0.6)" in registrations
    mob(repo, "hewn_brute", MELEE.replace("movement_speed: 0.2}", stats.replace("25,", "120,")))
    assert_problem(repo, "armor_shred_percent")


def test_a_mob_may_resist_spells(repo: RepoPaths) -> None:
    # RLM-616: Astone takes 10 % less from magic spells; the stat stops at 75 %.
    mob(
        repo,
        "hewn_brute",
        MELEE.replace("movement_speed: 0.2}", "movement_speed: 0.2, spell_resistance_percent: 10}"),
    )
    assert ".add(GeneratedStats.SPELL_RESISTANCE, 0.1)" in generate(repo)[REGISTRATIONS].decode()
    mob(
        repo,
        "hewn_brute",
        MELEE.replace("movement_speed: 0.2}", "movement_speed: 0.2, spell_resistance_percent: 80}"),
    )
    assert_problem(repo, "spell_resistance_percent")


def test_astone_resists_spells_by_ten_percent() -> None:
    content, _ = load_and_validate(RepoPaths())
    astone = next(entry.model for entry in content.mobs if entry.model.id == "astone")
    assert astone.attributes.spell_resistance_percent == 10


def test_death_particles_name_a_block(repo: RepoPaths) -> None:
    mob(repo, "hewn_brute", MELEE + "death_particles: realmforge:vaultstones\n")
    assert_problem(repo, "death_particles: unknown id 'realmforge:vaultstones'")


def test_a_mob_joins_our_tags_and_vanillas(repo: RepoPaths) -> None:
    mob(repo, "hewn_brute", MELEE + "tags: [minecraft:undead, realmforge:brutes]\n")
    files = generate(repo)
    tag = json.loads(files["mod/src/generated/resources/data/minecraft/tags/entity_type/undead.json"])
    assert tag == {"values": ["realmforge:hewn_brute"]}


@pytest.mark.parametrize(
    ("tag", "expected"),
    [
        ("minecraft:illagers", "minecraft:illagers is no entity type tag of vanilla's"),
        (
            "c:bosses",
            "c:bosses: a mob joins our own entity type tags (realmforge:) or vanilla's (minecraft:)",
        ),
    ],
)
def test_a_mob_joins_no_other_tag(repo: RepoPaths, tag: str, expected: str) -> None:
    mob(repo, "hewn_brute", MELEE + f"tags: [{tag}]\n")
    assert_problem(repo, f"tags.0: {expected}")


def caster(spell: str, step: float = 2) -> str:
    return MELEE.replace("archetype: melee", "archetype: caster") + (
        f"caster: {{spells: [{spell}], kiting: {{step_blocks: {step}}}}}\n"
    )


def test_a_casters_spells_must_exist(repo: RepoPaths) -> None:
    mob(repo, "hewn_brute", caster("realmforge:stone_song"))
    assert_problem(repo, "caster.spells.0: unknown id 'realmforge:stone_song'")


def test_a_caster_casts_only_at_enemies(repo: RepoPaths) -> None:
    mob(repo, "hewn_brute", caster("realmforge:test_mend"))
    assert_problem(repo, "caster.spells.0: realmforge:test_mend targets realmforge:")


def test_a_casters_spells_reach_past_one_kiting_step(repo: RepoPaths) -> None:
    write(
        repo.content / "spells" / "test_poke.yaml",
        "id: test_poke\nname: {en_us: Poke}\ndescription: {en_us: Pokes.}\nschool: realmforge:arcane\n"
        "scales_with: spell_power\ntargeting: {type: realmforge:current_target, range: 2}\ncast: {type: instant}\n"
        "npc_only: true\neffects:\n  - {type: realmforge:damage, amount: 1}\n",
    )
    mob(repo, "hewn_brute", caster("realmforge:test_poke", step=3))
    assert_problem(
        repo, "realmforge:test_poke reaches 2 blocks, no farther than one 3-block step of its kiting"
    )


def test_a_mob_cannot_take_a_hand_written_entitys_name(repo: RepoPaths) -> None:
    mob(repo, "spell_projectile", MELEE)
    assert_problem(repo, "already names an entity type spell_projectile: both would be entity.realmforge.")


def test_generation_writes_registrations_loot_and_assets(repo: RepoPaths) -> None:
    mob(
        repo,
        "hewn_brute",
        MELEE
        + "idle: guard\nmelee: {attack_interval_seconds: 1.5, knock_up_blocks: 0.5}\n"
        + "sounds: {death: minecraft:block.stone.break}\ndeath_particles: realmforge:vaultstone\n"
        + "tags: [realmforge:stone_creatures]\nloot:\n"
        + "  - {item: minecraft:iron_ingot, count: {min: 1, max: 2}, chance_percent: 40, looting_count: 1}\n"
        + "  - {item: minecraft:raw_gold}\n",
    )
    files = generate(repo)

    registrations = files[REGISTRATIONS].decode()
    assert "EntityType<MeleeMob>> HEWN_BRUTE" in registrations
    assert "new MeleeMob(type, level, HEWN_BRUTE_SPEC)" in registrations
    assert "builder.sized(0.9F, 2.2F)" in registrations
    assert "CustomMobSpec.Idle.GUARD" in registrations
    assert 'CustomMobSpec.id("minecraft:block.stone.break")' in registrations
    assert 'CustomMobSpec.id("realmforge:vaultstone")' in registrations
    assert "new CustomMobSpec.Melee(30, 0.5,\n                    List.of())" in registrations
    assert ".add(Attributes.MAX_HEALTH, 30.0)" in registrations
    assert ".add(Attributes.ARMOR, 0.0)" in registrations

    loot = json.loads(files[f"{LOOT}/hewn_brute.json"])
    assert loot["type"] == "minecraft:entity"
    assert loot["random_sequence"] == "realmforge:entities/hewn_brute"
    ingots, gold = loot["pools"]
    assert ingots["entries"][0]["functions"] == [
        {
            "function": "minecraft:set_count",
            "count": {"type": "minecraft:uniform", "min": 1.0, "max": 2.0},
            "add": False,
        },
        {
            "function": "minecraft:enchanted_count_increase",
            "enchantment": "minecraft:looting",
            "count": {"type": "minecraft:uniform", "min": 0.0, "max": 1.0},
        },
    ]
    assert ingots["conditions"] == [{"condition": "minecraft:random_chance", "chance": 0.4}]
    assert gold["entries"] == [{"type": "minecraft:item", "name": "minecraft:raw_gold"}]
    assert "conditions" not in gold
    assert "realmforge:hewn_brute" in json.loads(files[f"{TAGS}/stone_creatures.json"])["values"]

    assert json.loads(files[LANG])["entity.realmforge.hewn_brute"] == "Hewn Brute"
    expectations = files[EXPECTATIONS].decode()
    assert '"realmforge:hewn_brute"' in expectations
    assert 'new DropExpectation("minecraft:iron_ingot", 1, 2, 0.4, 1, 0.0)' in expectations

    texture = files[f"{ASSETS}/textures/entity/hewn_brute.png"]
    assert struct.unpack(">II", texture[16:24]) == (64, 64)
    animation = json.loads(files[f"{ASSETS}/geckolib/animations/entity/hewn_brute.animation.json"])
    assert set(animation["animations"]) == {
        "misc.idle",
        "move.walk",
        "attack.swing",
        "attack.cast",
        "attack.slam",
    }
    geometry = json.loads(files[f"{ASSETS}/geckolib/models/entity/hewn_brute.geo.json"])[
        "minecraft:geometry"
    ][0]
    assert geometry["description"]["identifier"] == "geometry.realmforge.hewn_brute"
    assert [bone["name"] for bone in geometry["bones"]] == list(BONES)


def test_variants_get_their_texture_and_loot_table(repo: RepoPaths) -> None:
    mob(
        repo,
        "hewn_brute",
        MELEE.replace("model: {color: '#8C8577'}", "model: {color: '#8C8577', build: golem, eyes: gem}")
        + "loot: [{item: minecraft:iron_ingot}]\n"
        + VARIANTS,
    )
    files = generate(repo)
    assert f"{ASSETS}/textures/entity/hewn_brute.png" not in files
    assert f"{ASSETS}/textures/entity/hewn_brute_sapphire.png" in files
    assert (
        files[f"{ASSETS}/textures/entity/hewn_brute_sapphire.png"]
        != files[f"{ASSETS}/textures/entity/hewn_brute_ruby.png"]
    )
    sapphire = json.loads(files[f"{LOOT}/hewn_brute/sapphire.json"])
    assert sapphire["random_sequence"] == "realmforge:entities/hewn_brute/sapphire"
    iron, diamond = sapphire["pools"]
    assert iron["entries"] == [{"type": "minecraft:item", "name": "minecraft:iron_ingot"}]
    assert diamond["conditions"] == [
        {
            "condition": "minecraft:random_chance_with_enchanted_bonus",
            "enchantment": "minecraft:looting",
            "unenchanted_chance": 0.2,
            "enchanted_chance": {"type": "minecraft:linear", "base": 0.25, "per_level_above_first": 0.05},
        }
    ]
    ruby = json.loads(files[f"{LOOT}/hewn_brute/ruby.json"])
    assert len(ruby["pools"]) == 1
    # The type's own table keeps the drops every variant shares.
    assert len(json.loads(files[f"{LOOT}/hewn_brute.json"])["pools"]) == 1
    registrations = files[REGISTRATIONS].decode()
    assert 'new CustomMobSpec.Variant("sapphire", 1), new CustomMobSpec.Variant("ruby", 2)' in registrations
    expectations = files[EXPECTATIONS].decode()
    assert 'new VariantExpectation("ruby", 2, "realmforge:entities/hewn_brute/ruby",' in expectations


def test_a_caster_kites(repo: RepoPaths) -> None:
    mob(repo, "hewn_brute", caster("realmforge:stoneform"))
    registrations = generate(repo)[REGISTRATIONS].decode()
    assert "List.of(GeneratedSpells.STONEFORM), Optional.of(new KiteRules(2.0, 1.5))" in registrations


def test_a_caster_may_help_its_kin_beside_a_spell_at_an_enemy(repo: RepoPaths) -> None:
    """RLM-754: Stone Ward is an area round its caster that helps creatures of a tag."""
    mob(repo, "hewn_brute", caster("realmforge:stone_ward, realmforge:stoneform"))
    registrations = generate(repo)[REGISTRATIONS].decode()
    assert "List.of(GeneratedSpells.STONE_WARD, GeneratedSpells.STONEFORM)" in registrations
    mob(repo, "hewn_brute", caster("realmforge:stone_ward"))
    assert_problem(repo, "caster.spells: every spell helps its kin: a caster needs one that targets an enemy")


def test_a_mob_enrages_with_an_effect(repo: RepoPaths) -> None:
    mob(repo, "hewn_brute", MELEE + "enrage: {effect: realmforge:enraged, below_health_percent: 30}\n")
    files = generate(repo)
    registrations = files[REGISTRATIONS].decode()
    assert 'Optional.of(CustomMobSpec.Enrage.of("realmforge:enraged", 0.3, 1))' in registrations
    assert '"realmforge:enraged", 0.3, 1,' in files[EXPECTATIONS].decode()
    mob(
        repo,
        "hewn_brute",
        MELEE + "enrage: {effect: realmforge:enraged, level: 2, below_health_percent: 30}\n",
    )
    assert 'Enrage.of("realmforge:enraged", 0.3, 2)' in generate(repo)[REGISTRATIONS].decode()
    mob(repo, "hewn_brute", MELEE + "enrage: {effect: realmforge:furious, below_health_percent: 30}\n")
    assert_problem(repo, "enrage.effect: unknown id 'realmforge:furious'")


def test_a_boss_does_not_enrage() -> None:
    with pytest.raises(ValueError, match="a boss has phases instead of enrage"):
        mob_model(archetype="boss", enrage={"effect": "realmforge:enraged", "below_health_percent": 30})


@pytest.mark.parametrize("build", ["humanoid", "slim", "golem"])
@pytest.mark.parametrize(
    "size", [{"width": 0.3, "height": 0.3}, {"width": 0.9, "height": 2.2}, {"width": 4, "height": 6}]
)
def test_the_placeholder_model_fills_the_hitbox_and_fits_its_texture(size: dict, build: str) -> None:
    model = placeholder_model(mob_model(size=size, model={"color": "#8C8577", "build": build}))
    top = max(cube.origin[1] + cube.size[1] for cube in model.cubes)
    assert top == round(size["height"] * 16)
    assert model.texture_size in TEXTURE_SIZES
    for cube in model.cubes:
        width, height, depth = cube.size
        assert min(cube.size) >= 1
        assert cube.uv[0] + 2 * (width + depth) <= model.texture_size
        assert cube.uv[1] + depth + height <= model.texture_size
    for eye_size in ((1, 1), (1, 2), (2, 3)):
        for x, y in model.eye_corners(*eye_size):
            assert x >= 0 and x + eye_size[0] <= model.texture_size
            assert y >= 0 and y + eye_size[1] <= model.texture_size


def test_a_golem_has_shells_and_moss_and_long_arms() -> None:
    model = placeholder_model(
        mob_model(size={"width": 1.2, "height": 3}, model={"color": "#8C8577", "build": "golem"})
    )
    materials = [cube.material for cube in model.cubes]
    assert materials.count("shell") == 2
    assert materials.count("moss") == 7
    arm = next(cube for cube in model.cubes if cube.bone == "left_arm")
    body = next(cube for cube in model.cubes if cube.bone == "body" and cube.material == "surface")
    # As thick as a player's arm, and as long as an iron golem's: well past the body.
    assert arm.size[0] == 4 and arm.size[1] > body.size[1]


def test_arm_thickness_thickens_the_arms_and_keeps_their_length() -> None:
    # Astone's arms (Matěj's playtest, 2026-10-29): 4 pixels looked tiny on a 5-block colossus, so 8.
    def arm(thickness: int | None) -> tuple[int, int, int]:
        model = {"color": "#8C8577", "build": "golem", "arm_thickness": thickness}
        built = placeholder_model(mob_model(size={"width": 2, "height": 5}, model=model))
        return next(cube for cube in built.cubes if cube.bone == "left_arm").size

    assert arm(None) == (4, 52, 4)
    assert arm(8) == (8, 52, 8)
    for wrong in (1, 13):
        with pytest.raises(ValueError, match="arm_thickness"):
            mob_model(model={"color": "#8C8577", "arm_thickness": wrong})


def test_the_hands_are_at_the_end_of_the_raised_arms() -> None:
    """The hands hold a forming projectile at the end of the arms in the cast pose, 30 degrees above level: half the
    arm's thickness back from its end (Matěj's playtest of Astone, 2026-10-29: not two thirds along the arm)."""
    model = placeholder_model(
        mob_model(
            size={"width": 2, "height": 5},
            model={"color": "#8C8577", "build": "golem", "arm_thickness": 8},
        )
    )
    # The pivot is 57 pixels up; the arm reaches 51 below it, 47 to the middle of its last 8 pixels.
    assert model.hands() == (round(47 * math.sin(math.radians(120)) / 16, 4), round((57 + 47 * 0.5) / 16, 4))
    ahead, up = model.hands()
    assert ahead > 2 / 2 + 0.75, "beyond the old fixed point, a little in front of the hitbox"
    assert up > 4.25 + 0.4, "above the old fixed point, a little above the eyes"


def test_the_spec_and_the_expectations_carry_the_hands(repo: RepoPaths) -> None:
    mob(repo, "hewn_brute", caster("realmforge:stoneform"))
    files = generate(repo)
    ahead, up = placeholder_model(mob_model(model={"color": "#8C8577"})).hands()
    assert (
        f"new CustomMobSpec.Hands({ahead!r}, {up!r}), CustomMobSpec.Rig.BIPED)"
        in files[REGISTRATIONS].decode()
    )
    assert f'{ahead!r}, {up!r}, "biped",' in files[EXPECTATIONS].decode()


def test_the_slam_animation_beats_the_fists_once_a_slam() -> None:
    slam = animations(mob_model())["animations"]["attack.slam"]
    assert slam["loop"] is True
    assert slam["animation_length"] == SLAM_SECONDS == 0.75
    for arm in ("left_arm", "right_arm"):
        keyframes = slam["bones"][arm]["rotation"]
        pitches = [rotation[0] for rotation in keyframes.values()]
        # Up over the head, then down in front of the legs, where it starts again.
        assert min(pitches) <= -150 and max(pitches) >= -20
        assert keyframes["0.0"] == keyframes[f"{SLAM_SECONDS:g}"]


def test_a_slim_mob_is_no_wider_than_its_hitbox() -> None:
    model = placeholder_model(
        mob_model(size={"width": 0.7, "height": 3}, model={"color": "#8C8577", "build": "slim"})
    )
    half_width = max(max(abs(cube.origin[0]), abs(cube.origin[0] + cube.size[0])) for cube in model.cubes)
    assert half_width <= 0.7 * 16 / 2 + 1
    legs = next(cube for cube in model.cubes if cube.bone == "left_leg")
    assert legs.size[1] > 3 * 16 / 2


def test_the_cast_animation_holds_the_hands_in_front_of_the_forehead() -> None:
    cast = animations(mob_model())["animations"]["attack.cast"]["bones"]
    for arm in ("left_arm", "right_arm"):
        pitches = [rotation[0] for rotation in cast[arm]["rotation"].values()]
        # Forward and up toward the head (-90 is straight ahead, -180 straight up), about 15 degrees higher than the
        # first version (Matěj's playtest, 2026-10-24), and still not above the head.
        assert all(-130 <= pitch <= -115 for pitch in pitches), pitches


@pytest.mark.parametrize(
    ("melee", "seconds"),
    [
        ({}, 0.5),
        ({"melee": {"attack_interval_seconds": 1.5}}, 0.75),
        # The Hewn Sentinel's (RLM-921): half of 25 ticks, in whole ticks.
        ({"melee": {"attack_interval_seconds": 1.25}}, 0.6),
    ],
)
def test_the_attack_swing_lasts_half_the_attack_interval(melee: dict, seconds: float) -> None:
    # Matěj's playtest, 2026-10-24: a heavy stone swing, not vanilla's quick one; the hits stay as often.
    swing = animations(mob_model(**melee))["animations"]["attack.swing"]
    assert swing["animation_length"] == seconds
    assert max(float(time) for time in swing["bones"]["right_arm"]["rotation"]) == seconds


def sentinel_texture(variant: str) -> tuple[MobDef, PlaceholderModel, dict[tuple[int, int], Rgba]]:
    """The placeholder the Hewn Sentinel had until its own art (RLM-743), which any mob of mossy bricks still gets."""
    sentinel = mob_model(
        id="hewn_sentinel",
        size={"width": 1.2, "height": 3},
        model={"build": "golem", "surface": "mossy_bricks", "eyes": "gem", "color": "#8A8A84"},
        variants=[
            {"id": "sapphire", "accent": "#2F64D6"},
            {"id": "ruby", "accent": "#C42638"},
            {"id": "topaz", "accent": "#E3A92B"},
        ],
    )
    model = placeholder_model(sentinel)
    chosen = next(entry for entry in sentinel.variants if entry.id == variant)
    width, _, pixels = decode_rgba(placeholder_texture(sentinel, model, chosen))
    return sentinel, model, {(n % width, n // width): pixel for n, pixel in enumerate(pixels) if pixel[3]}


def green(pixel: Rgba) -> bool:
    return pixel[1] > pixel[0] and pixel[1] > pixel[2]


@pytest.mark.parametrize("variant", ["sapphire", "ruby", "topaz"])
def test_a_sentinels_eyes_are_matejs_edit(variant: str) -> None:
    # Each eye 2 x 3: a white column outside, the gem's column inside, two lighter pixels above a darker one.
    _, model, pixels = sentinel_texture(variant)
    for n, (x, y) in enumerate(model.eye_corners(2, 3)):
        white, gem = (x, x + 1) if n == 0 else (x + 1, x)
        assert all(pixels[(white, y + dy)][:3] == WHITE for dy in range(3))
        top, middle, bottom = (pixels[(gem, y + dy)] for dy in range(3))
        assert top == middle and sum(bottom[:3]) < sum(top[:3])


@pytest.mark.parametrize("variant", ["sapphire", "ruby", "topaz"])
def test_a_sentinels_moss_grows_in_clumps(variant: str) -> None:
    # Matěj's playtest, 2026-10-24: moss as on mossy stone bricks, never a lone green pixel.
    _, _, pixels = sentinel_texture(variant)
    left = {at for at, pixel in pixels.items() if green(pixel)}
    while left:
        clump, edge = set(), [left.pop()]
        while edge:
            x, y = edge.pop()
            clump.add((x, y))
            for near in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if near in left:
                    left.remove(near)
                    edge.append(near)
        assert len(clump) >= MOSS_CLUMP, sorted(clump)


@pytest.mark.parametrize("variant", ["sapphire", "ruby", "topaz"])
def test_a_sentinels_stone_has_many_shades_and_no_black(variant: str) -> None:
    # About ten shades of grey as vanilla's stone bricks, and grey mortar and dark grey cracks, never black.
    _, _, pixels = sentinel_texture(variant)
    stone = {pixel for pixel in pixels.values() if not green(pixel) and pixel[:3] != WHITE}
    assert len(stone) >= 10
    assert min(max(pixel[:3]) for pixel in stone) >= 48


def test_no_mobs_still_compile(repo: RepoPaths) -> None:
    # A boss runs on a mob, so the bosses go too.
    for file in [*(repo.content / "mobs").glob("*.yaml"), *(repo.content / "bosses").glob("*.yaml")]:
        file.unlink()
    drop_unused_mob_art(repo)
    # Stoneform, the Hound's pounce, the Lurker's roll and Astone's boulder spare the Hewn's tag, and Stone Ward helps it,
    # which no mob would fill; the summon
    # tests bring Hewn Sentinels and the titan's image, and the Illusioner his own; the kill XP ranks name them.
    for name in (
        "stoneform",
        "stone_ward",
        "hound_pounce",
        "lurker_roll",
        "astone_boulder",
        "test_titan_summon",
        "test_sentinel_decoy",
        "test_titan_decoy",
        "illusioner_mirror_images",
    ):
        (repo.content / "spells" / f"{name}.yaml").unlink()
    drop_mob_ranks(repo)
    files = generate(repo)
    registrations = files[REGISTRATIONS].decode()
    assert "ALL =\n            List.of();" in registrations
    assert "MOBS = List.of();" in files[EXPECTATIONS].decode()
    assert not any(path.startswith(LOOT) or path.startswith(TAGS) for path in files)


# RLM-931: a melee mob's abilities


def ability(**fields: object) -> dict[str, object]:
    return {"abilities": [{"spell": "realmforge:test_stomp", **fields}]}


def brawler(repo: RepoPaths, *abilities: str) -> None:
    listed = "".join(f"\n    - {{{one}}}" for one in abilities)
    mob(repo, "hewn_brute", f"{MELEE}melee:\n  abilities:{listed}\n")


def abilities_in(files: dict[str, bytes]) -> str:
    registrations = files[REGISTRATIONS].decode()
    spec = registrations[registrations.index("HEWN_BRUTE_SPEC =") :]
    return spec[
        spec.index("new CustomMobSpec.Melee(") : spec.index("Optional.empty(),\n            List.of()")
    ]


def test_a_melee_mobs_abilities_reach_the_game(repo: RepoPaths) -> None:
    brawler(
        repo,
        "spell: realmforge:test_stomp, min_range: 0.5, max_range: 2.5, cooldown_seconds: 6",
        "spell: realmforge:test_npc_target_bolt, min_range: 4",
    )
    files = generate(repo)
    content, _ = load_and_validate(repo)
    bolt = next(e.model for e in content.spells if e.model.id == "test_npc_target_bolt")
    made = abilities_in(files)
    assert "new CustomMobSpec.Ability(GeneratedSpells.TEST_STOMP, 0.5, 2.5, 120)" in made
    # Without max_range it casts as far as the spell reaches, and without a cooldown only the spell's own holds.
    reach = float(bolt.targeting.range)
    assert f"new CustomMobSpec.Ability(GeneratedSpells.TEST_NPC_TARGET_BOLT, 4.0, {reach}, 0)" in made
    expectations = files[EXPECTATIONS].decode()
    assert 'new AbilityExpectation("realmforge:test_stomp", 0.5, 2.5, 120)' in expectations


def test_an_area_round_the_mob_reaches_its_radius(repo: RepoPaths) -> None:
    brawler(repo, "spell: realmforge:test_stomp")
    assert "GeneratedSpells.TEST_STOMP, 0.0, 3.0, 0)" in abilities_in(generate(repo))


@pytest.mark.parametrize(
    ("fields", "expected"),
    [
        (
            {
                "archetype": "caster",
                "caster": {"spells": ["realmforge:stoneform"]},
                "melee": ability(),
            },
            "melee.abilities is only for archetype melee, not caster",
        ),
        (
            {"archetype": "boss", "melee": ability()},
            "melee.abilities is only for archetype melee, not boss: a boss's abilities are its phases'",
        ),
        (
            {"melee": {"abilities": ability()["abilities"] * 2}},
            "one ability per spell: realmforge:test_stomp",
        ),
        (
            {"melee": {"abilities": [{"spell": f"realmforge:spell_{n}"} for n in range(4)]}},
            "melee.abilities\n  List should have at most 3 items",
        ),
    ],
)
def test_abilities_a_mob_cannot_have(fields: dict, expected: str) -> None:
    with pytest.raises(ValueError, match=re.escape(expected)):
        mob_model(**fields)


@pytest.mark.parametrize(
    ("one", "expected"),
    [
        ("spell: realmforge:nothing", "melee.abilities.0.spell: "),
        (
            "spell: realmforge:frostbolt",
            "melee.abilities.0.spell: realmforge:frostbolt is a player's spell: a mob's ability is npc_only: true",
        ),
        ("spell: realmforge:shatter", "melee.abilities.0.spell: realmforge:shatter is passive"),
        ("spell: realmforge:battle_stance", "melee.abilities.0.spell: realmforge:battle_stance is an aura"),
        (
            "spell: realmforge:test_npc_random_bolt",
            "melee.abilities.0.spell: realmforge:test_npc_random_bolt targets realmforge:random_player; a melee mob "
            "casts with realmforge:current_target, realmforge:ground_point, realmforge:self",
        ),
        (
            "spell: realmforge:test_stomp, min_range: 2, max_range: 2",
            "melee.abilities.0.min_range: min_range 2 is not below max_range 2",
        ),
        (
            "spell: realmforge:test_stomp, min_range: 3",
            "melee.abilities.0.min_range: min_range 3 is not below max_range 3",
        ),
        (
            "spell: realmforge:test_stomp, max_range: 4",
            "melee.abilities.0.max_range: max_range 4 is farther than realmforge:test_stomp reaches (3 blocks)",
        ),
        (
            "spell: realmforge:test_titan_harden",
            "melee.abilities.0.max_range: realmforge:test_titan_harden acts on the mob itself and reaches no target",
        ),
    ],
)
def test_abilities_a_mob_cannot_cast(repo: RepoPaths, one: str, expected: str) -> None:
    brawler(repo, one)
    assert_problem(repo, expected)


def test_a_mob_may_cast_a_spell_on_itself_within_a_named_range(repo: RepoPaths) -> None:
    brawler(repo, "spell: realmforge:test_titan_harden, max_range: 12")
    assert "GeneratedSpells.TEST_TITAN_HARDEN, 0.0, 12.0, 0)" in abilities_in(generate(repo))


# RLM-822: a mob that looks like another

LIKE = MELEE.replace("{color: '#8C8577'}", "{like: realmforge:%s}")


def test_a_mob_like_another_has_its_look_and_no_files_of_its_own(repo: RepoPaths) -> None:
    mob(repo, "hewn_brute", MELEE)
    before = generate(repo)
    mob(repo, "hewn_double", LIKE % "hewn_brute")
    files = generate(repo)
    new = {path for path in files if path not in before}
    assert new == {f"{LOOT}/hewn_double.json"}
    for look in (
        "geckolib/models/entity/hewn_brute.geo.json",
        "geckolib/animations/entity/hewn_brute.animation.json",
        "textures/entity/hewn_brute.png",
    ):
        assert files[f"{ASSETS}/{look}"] == before[f"{ASSETS}/{look}"]
    registrations = files[REGISTRATIONS].decode()
    # The client draws it with the other's model, animations and textures, which it finds by this id.
    assert (
        'Map.entry(Identifier.parse("realmforge:hewn_double"), Identifier.parse("realmforge:hewn_brute"))'
        in registrations
    )
    hands = [line for line in registrations.splitlines() if "CustomMobSpec.Hands(" in line]
    brute, double = (
        registrations.split(f"{name}_SPEC = ")[1].split(";")[0].split("Hands(")[1]
        for name in ("HEWN_BRUTE", "HEWN_DOUBLE")
    )
    assert hands and brute == double


def test_a_mob_like_one_with_art_or_variants(repo: RepoPaths) -> None:
    sentinel = next(e.model for e in load_and_validate(repo)[0].mobs if e.model.id == "hewn_sentinel")
    size = f"size: {{width: {sentinel.size.width:g}, height: {sentinel.size.height:g}}}"
    body = (LIKE % "hewn_sentinel").replace("size: {width: 0.9, height: 2.2}", size)
    mob(repo, "hewn_double", body)
    assert_problem(repo, "model.like: realmforge:hewn_sentinel has the variants sapphire, ruby, topaz")
    mob(repo, "hewn_double", body + "variants: [{id: ruby}, {id: topaz}, {id: sapphire}]\n")
    files = generate(repo)
    assert f"{LOOT}/hewn_double/ruby.json" in files
    assert not any(path.startswith(ASSETS) and "hewn_double" in path for path in files)


@pytest.mark.parametrize(
    ("like", "size", "expected"),
    [
        ("glass_brute", None, "realmforge:glass_brute is no mob of content/mobs/"),
        ("hewn_twin", None, "realmforge:hewn_twin looks like realmforge:hewn_brute itself"),
        ("hewn_double", None, "realmforge:hewn_double looks like realmforge:hewn_double itself"),
        ("hewn_brute", "size: {width: 0.9, height: 2.3}", "realmforge:hewn_brute is 0.9 x 2.2 blocks"),
    ],
)
def test_whom_a_mob_may_look_like(repo: RepoPaths, like: str, size: str | None, expected: str) -> None:
    mob(repo, "hewn_brute", MELEE)
    mob(repo, "hewn_twin", LIKE % "hewn_brute")
    load_and_validate(repo)
    body = LIKE % like
    mob(repo, "hewn_double", body.replace("size: {width: 0.9, height: 2.2}", size) if size else body)
    assert_problem(repo, f"model.like: {expected}")


@pytest.mark.parametrize(
    ("fields", "expected"),
    [
        ({"model": {"like": "realmforge:astone", "color": "#8C8577"}}, "only like in its model, no color"),
        (
            {"model": {"like": "realmforge:astone", "art": {"hand_height": 12}}},
            "only like in its model, no art",
        ),
        (
            {
                "model": {"like": "realmforge:astone"},
                "variants": [{"id": "ruby", "accent": "#C42638"}, {"id": "topaz"}],
            },
            "variant ruby: accent colours the placeholder's",
        ),
    ],
)
def test_a_mob_like_another_describes_no_look(fields: dict, expected: str) -> None:
    with pytest.raises(ValueError, match=expected):
        mob_model(**fields)


def test_a_mobs_attack_sound_must_exist_and_reaches_the_game(repo: RepoPaths) -> None:
    # RLM-621: a melee mob's sound as it swings for a hit.
    mob(repo, "hewn_brute", MELEE + "sounds: {attack: minecraft:entity.iron_golem.attack}\n")
    mobs_java = next(v for k, v in generate(repo).items() if k.endswith("GeneratedMobs.java")).decode()
    assert 'CustomMobSpec.id("minecraft:entity.iron_golem.attack")' in mobs_java
    mob(repo, "hewn_brute", MELEE + "sounds: {attack: minecraft:no.such.swing}\n")
    assert_problem(repo, "sounds.attack: unknown id 'minecraft:no.such.swing'")


SLIME = """name: {en_us: Pebble Slime}
archetype: slime
size: {width: 0.52, height: 0.52}
attributes: {max_health: 20, attack_damage: 4, movement_speed: 0.5}
sounds: {jump: realmforge:entity.rubble_slime.jump}
death_particles: realmforge:vaultstone
loot: [{item: minecraft:diamond, chance_percent: 50, looting_count: 1}, {item: minecraft:emerald}]
model: {art: {}}
"""


def slime(repo: RepoPaths) -> None:
    """A slime of a test's own, with the Rubble Slime's model and texture."""
    mob(repo, "pebble_slime", SLIME)
    art = repo.root / "art/models/entity"
    for suffix in (".geo.json", ".png"):
        (art / f"pebble_slime{suffix}").write_bytes((art / f"rubble_slime{suffix}").read_bytes())


def test_only_the_smallest_slime_drops_its_loot(repo: RepoPaths) -> None:
    slime(repo)
    table = json.loads(generate(repo)[f"{LOOT}/pebble_slime.json"])
    smallest = {
        "condition": "minecraft:entity_properties",
        "entity": "this",
        "predicate": {"type_specific": {"type": "minecraft:slime", "size": 1}},
    }
    assert len(table["pools"]) == 2
    assert all(pool["conditions"][0] == smallest for pool in table["pools"])
    assert table["pools"][0]["conditions"][1:] == [{"condition": "minecraft:random_chance", "chance": 0.5}]


def test_a_slime_is_registered_apart_from_the_other_mobs(repo: RepoPaths) -> None:
    slime(repo)
    files = generate(repo)
    registrations = files[REGISTRATIONS].decode()
    assert "DeferredHolder<EntityType<?>, EntityType<SlimeMob>> PEBBLE_SLIME" in registrations
    every, slimes = (registrations.split(f" {name} =")[1].split(";")[0] for name in ("ALL", "SLIMES"))
    assert "PEBBLE_SLIME" in slimes and "PEBBLE_SLIME" not in every
    assert "HEWN_SENTINEL" in every and "HEWN_SENTINEL" not in slimes
    assert "realmforge:pebble_slime" in files[EXPECTATIONS].decode()


def test_a_slimes_pieces_part_as_it_jumps_and_meet_again_as_it_lands() -> None:
    written = json.loads(
        generate_all(load_and_validate(RepoPaths())[0], RepoPaths())[
            RepoPaths().root / f"{ASSETS}/geckolib/animations/entity/rubble_slime.animation.json"
        ]
    )["animations"]
    assert set(written) == {"misc.idle", "move.jump", "move.land"}
    pieces = set(written["misc.idle"]["bones"])
    assert "body" not in pieces and len(pieces) == 12
    jump, land = written["move.jump"]["bones"], written["move.land"]["bones"]
    assert set(jump) == set(land) == pieces
    for piece in pieces:
        parted = jump[piece]["position"]
        assert any(list(parted.values())[-1]), (piece, "stays apart in the air")
        assert not any(list(land[piece]["position"].values())[-1]), (
            piece,
            "is back in place once it has landed",
        )


@pytest.mark.parametrize(
    ("fields", "expected"),
    [
        ({"idle": "stroll"}, "a slime moves and hits as vanilla's: it has no idle"),
        ({"melee": {"knock_up_blocks": 1}}, "it has no melee"),
        ({"sounds": {"step": "silent"}}, "it has no sounds.step"),
        ({"model": {"color": "#8C8577"}}, "a slime has a model of its own"),
        ({"model": {"art": {"hand_height": 6}}}, "a slime has no hands"),
        ({"death_particles": None}, "a slime names its death_particles"),
    ],
)
def test_what_a_slime_does_not_have(fields: dict, expected: str) -> None:
    data = {
        "archetype": "slime",
        "death_particles": "realmforge:vaultstone",
        "model": {"art": {}},
        **fields,
    }
    with pytest.raises(ValueError, match=re.escape(expected)):
        mob_model(**data)


def test_only_a_slime_jumps_lands_and_splits() -> None:
    with pytest.raises(ValueError, match=r"sounds.split is only for archetype slime, not melee"):
        mob_model(sounds={"split": "realmforge:entity.rubble_slime.split"})
