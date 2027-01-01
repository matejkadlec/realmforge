"""Bosses (content/bosses/ and the boss archetype of content/mobs/): validation and generation (architecture 14.3;
W5a, RLM-490)."""

from __future__ import annotations

import json
import re

import pytest
from pydantic import ValidationError

from realmforge_tools.generate import generate_all
from realmforge_tools.problems import ValidationFailed
from realmforge_tools.project import RepoPaths
from realmforge_tools.schema.boss import BossDef
from realmforge_tools.schema.mob import MobDef
from realmforge_tools.validate import load_and_validate
from tests.conftest import drop_boss_ranks, drop_unused_mob_art, write

BOSS_DATA = "mod/src/generated/resources/data/realmforge/realmforge/boss"
BOSSES_TAG = "mod/src/generated/resources/data/c/tags/entity_type/bosses.json"
LANG = "mod/src/generated/resources/assets/realmforge/lang/en_us.json"
REGISTRATIONS = "mod/src/generated/java/io/github/matejkadlec/realmforge/generated/GeneratedMobs.java"
MOB_EXPECTATIONS = (
    "qa-mod/src/generated/java/io/github/matejkadlec/realmforge/qa/generated/GeneratedMobExpectations.java"
)
BOSS_EXPECTATIONS = (
    "qa-mod/src/generated/java/io/github/matejkadlec/realmforge/qa/generated/GeneratedBossExpectations.java"
)

BODY = """name: {en_us: Stone Colossus}
archetype: boss
size: {width: 1.6, height: 4.0}
attributes: {max_health: 300, attack_damage: 8, movement_speed: 0.22}
melee: {attack_interval_seconds: 2}
model: {build: golem, color: '#8C8577'}
"""

FIGHT = """entity: realmforge:stone_colossus
level: 12
arena: {radius: 20}
phases:
  - id: waking
    name: {en_us: Waking Stone}
    abilities: [{spell: realmforge:test_npc_target_bolt, cooldown_seconds: 4}]
  - id: fury
    name: {en_us: Stone Fury}
    enter_when: {type: realmforge:health_below, health_percent: 60}
    on_enter: [realmforge:test_titan_harden]
    abilities: [{spell: realmforge:test_npc_target_bolt}]
  - id: last_stand
    name: {en_us: Last Stand}
    enter_when: {type: realmforge:time_in_phase, after_seconds: 30}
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


def body(repo: RepoPaths, name: str = "stone_colossus", text: str = BODY) -> None:
    write(repo.content / "mobs" / f"{name}.yaml", f"id: {name}\n{text}")


def fight(repo: RepoPaths, name: str = "stone_colossus", text: str = FIGHT) -> None:
    write(repo.content / "bosses" / f"{name}.yaml", f"id: {name}\n{text}")


def boss_model(**fields: object) -> BossDef:
    data = {
        "id": "stone_colossus",
        "entity": "realmforge:stone_colossus",
        "level": 12,
        "arena": {"radius": 20},
        "phases": [
            {"id": "waking", "name": {"en_us": "Waking Stone"}},
            {
                "id": "fury",
                "name": {"en_us": "Stone Fury"},
                "enter_when": {"type": "realmforge:health_below", "health_percent": 60},
            },
        ],
        **fields,
    }
    return BossDef.model_validate(data)


def test_the_repository_has_the_test_bosses_astone_and_the_illusioner() -> None:
    content, _ = load_and_validate(RepoPaths())
    bosses = {entry.model.id: entry.model for entry in content.bosses}
    assert set(bosses) == {"astone", "illusioner", "test_oracle", "test_titan"}
    titan = bosses["test_titan"]
    assert titan.entity == "realmforge:test_titan"
    assert [phase.id for phase in titan.phases] == ["awakening", "fury", "frenzy"]
    archetypes = {entry.model.id: entry.model.archetype for entry in content.mobs}
    assert archetypes["test_titan"] == "boss"
    # RLM-821: the ranged one, whose second phase blinks.
    oracle = bosses["test_oracle"]
    assert oracle.phases[1].abilities[0].spell == "realmforge:test_oracle_blink"
    ranged = {entry.model.id: entry.model.ranged for entry in content.mobs if entry.model.ranged is not None}
    assert {mob: how.reach_blocks for mob, how in ranged.items()} == {"illusioner": 12, "test_oracle": 10}
    # W5b (RLM-491): Undervault's guardian, three phases by health, an on_enter spell for each later one.
    astone = bosses["astone"]
    assert astone.entity == "realmforge:astone"
    assert archetypes["astone"] == "boss"
    assert astone.level == 18
    assert [phase.id for phase in astone.phases] == ["weighing", "quaking", "breaking"]
    assert [phase.name.en_us for phase in astone.phases] == [
        "The Weighing",
        "Quaking Stone",
        "Breaking Point",
    ]
    assert [phase.on_enter for phase in astone.phases[1:]] == [
        ["realmforge:astone_shockwave"],
        ["realmforge:astone_cracked_stone"],
    ]


def test_the_illusioner_deceives_and_never_blinds() -> None:
    # RLM-827: Overworld's final boss, Illusioner, the Ominous Chief, in three phases; no Blindness, no Darkness.
    content, _ = load_and_validate(RepoPaths())
    boss = next(entry.model for entry in content.bosses if entry.model.id == "illusioner")
    assert (boss.level, boss.arena.radius, boss.phase_change_seconds) == (8, 12, 1.5)
    assert [phase.name.en_us for phase in boss.phases] == [
        "The Ominous Chief",
        "Mirror Images",
        "The Last Trick",
    ]
    enters = ["realmforge:illusioner_mirror_images", "realmforge:illusioner_blink"]
    assert [phase.on_enter for phase in boss.phases] == [[], enters, enters]
    cast = {ability.spell for phase in boss.phases for ability in phase.abilities}
    spells = {f"realmforge:{entry.model.id}": entry.model for entry in content.spells}
    assert cast == {spell for spell in spells if spell.startswith("realmforge:illusioner_")}
    assert all(spells[spell].npc_only for spell in cast)
    given = str([spells[spell].model_dump() for spell in cast])
    assert "blindness" not in given and "darkness" not in given
    mobs = {entry.model.id: entry.model for entry in content.mobs}
    body, image = mobs["illusioner"], mobs["illusioner_image"]
    assert [drop.item for drop in body.loot] == ["realmforge:stone_signet_shard"]
    # Nothing tells an image from him before a hit.
    assert (image.name, image.size, image.sounds, image.tags) == (
        body.name,
        body.size,
        body.sounds,
        body.tags,
    )
    assert image.attributes == body.attributes
    assert image.model.like == "realmforge:illusioner"
    assert body.tags == ["minecraft:illager"]
    assert not image.loot


@pytest.mark.parametrize(
    ("phases", "expected"),
    [
        (
            [
                {
                    "id": "a",
                    "name": {"en_us": "A"},
                    "enter_when": {"type": "realmforge:time_in_phase", "after_seconds": 1},
                }
            ],
            "the first phase (a) is where the fight starts",
        ),
        (
            [{"id": "a", "name": {"en_us": "A"}, "on_enter": ["realmforge:test_titan_harden"]}],
            "the first phase (a) begins at spawn",
        ),
        (
            [{"id": "a", "name": {"en_us": "A"}}, {"id": "b", "name": {"en_us": "B"}}],
            "phase b needs an enter_when",
        ),
        (
            [
                {"id": "a", "name": {"en_us": "A"}},
                {
                    "id": "a",
                    "name": {"en_us": "B"},
                    "enter_when": {"type": "realmforge:health_below", "health_percent": 50},
                },
            ],
            "one phase per id: a",
        ),
        (
            [
                {"id": "a", "name": {"en_us": "A"}},
                {
                    "id": "b",
                    "name": {"en_us": "B"},
                    "enter_when": {"type": "realmforge:health_below", "health_percent": 30},
                },
                {
                    "id": "c",
                    "name": {"en_us": "C"},
                    "enter_when": {"type": "realmforge:health_below", "health_percent": 70},
                },
            ],
            "health thresholds decrease phase by phase",
        ),
        (
            [
                {
                    "id": "a",
                    "name": {"en_us": "A"},
                    "abilities": [
                        {"spell": "realmforge:x"},
                        {"spell": "realmforge:x", "cooldown_seconds": 2},
                    ],
                }
            ],
            "one ability per spell: realmforge:x",
        ),
        (
            [
                {"id": "a", "name": {"en_us": "A"}},
                {
                    "id": "b",
                    "name": {"en_us": "B"},
                    "enter_when": {"type": "realmforge:time_in_phase", "after_seconds": 0},
                },
            ],
            "after_seconds is more than 0",
        ),
        ([], "at least 1 item"),
    ],
)
def test_invalid_phases_are_rejected(phases: list, expected: str) -> None:
    with pytest.raises(ValidationError, match=re.escape(expected)):
        boss_model(phases=phases)


@pytest.mark.parametrize(
    ("fields", "expected"),
    [
        ({"arena": {"radius": 2}}, "greater than or equal to 4"),
        ({"level": 0}, "greater than or equal to 1"),
        ({"bar_color": "orange"}, "pink"),
        ({"phase_change_seconds": 0.01}, "whole number of game ticks"),
    ],
)
def test_invalid_bosses_are_rejected(fields: dict, expected: str) -> None:
    with pytest.raises(ValidationError, match=re.escape(expected)):
        boss_model(**fields)


def test_a_health_threshold_is_a_share_below_100() -> None:
    phases = [
        {"id": "a", "name": {"en_us": "A"}},
        {
            "id": "b",
            "name": {"en_us": "B"},
            "enter_when": {"type": "realmforge:health_below", "health_percent": 100},
        },
    ]
    with pytest.raises(ValidationError, match="less than 100"):
        boss_model(phases=phases)


def test_a_boss_body_guards_its_arena() -> None:
    data = {
        "id": "stone_colossus",
        "name": {"en_us": "Stone Colossus"},
        "archetype": "boss",
        "size": {"width": 1.6, "height": 4.0},
        "attributes": {"max_health": 300, "attack_damage": 8, "movement_speed": 0.22},
        "melee": {"attack_interval_seconds": 2},
        "model": {"color": "#8C8577"},
    }
    assert MobDef.model_validate(data).archetype == "boss"
    with pytest.raises(ValidationError, match="a boss guards its arena"):
        MobDef.model_validate({**data, "idle": "stroll"})
    with pytest.raises(ValidationError, match="a boss guards its arena"):
        MobDef.model_validate({**data, "idle": "guard"})


def test_a_boss_runs_on_a_mob_of_archetype_boss(repo: RepoPaths) -> None:
    fight(repo, text=FIGHT.replace("realmforge:stone_colossus", "realmforge:hewn_sentinel"))
    assert_problem(repo, "realmforge:hewn_sentinel is a melee mob: a boss runs on a mob of archetype boss")


def test_a_boss_runs_on_one_of_our_mobs(repo: RepoPaths) -> None:
    fight(repo, text=FIGHT.replace("realmforge:stone_colossus", "minecraft:zombie"))
    assert_problem(repo, "minecraft:zombie is no mob of content/mobs/")


def test_a_boss_body_needs_its_fight(repo: RepoPaths) -> None:
    body(repo)
    assert_problem(repo, "no boss in content/bosses/ runs on realmforge:stone_colossus")


def test_one_boss_per_body(repo: RepoPaths) -> None:
    body(repo)
    fight(repo)
    fight(repo, "stone_colossus_again")
    assert_problem(repo, "realmforge:stone_colossus is already the body of content/bosses/")


def test_a_bosses_spells_must_exist(repo: RepoPaths) -> None:
    body(repo)
    fight(repo, text=FIGHT.replace("realmforge:test_titan_harden", "realmforge:no_such_spell"))
    assert_problem(repo, "phases.1.on_enter.0")


def test_a_bosses_immunities_name_status_effects_that_exist(repo: RepoPaths) -> None:
    body(repo)
    fight(
        repo,
        text=FIGHT.replace(
            "arena: {radius: 20}\n",
            "arena: {radius: 20}\nimmune_to: [realmforge:frozen, realmforge:no_such_effect]\n",
        ),
    )
    problems = problems_for(repo)
    assert any("immune_to.1" in problem for problem in problems), problems
    assert not any("immune_to.0" in problem for problem in problems), problems


def test_a_bosses_immunities_go_into_its_data(repo: RepoPaths) -> None:
    body(repo)
    fight(
        repo,
        text=FIGHT.replace("arena: {radius: 20}\n", "arena: {radius: 20}\nimmune_to: [realmforge:frozen]\n"),
    )
    data = json.loads(generate(repo)[f"{BOSS_DATA}/stone_colossus.json"])
    assert data["immune_to"] == ["realmforge:frozen"]


def test_a_boss_sounds_its_phase_change(repo: RepoPaths) -> None:
    body(repo)
    sound = "arena: {radius: 20}\nphase_change_sound: minecraft:entity.evoker.%s\n"
    fight(repo, text=FIGHT.replace("arena: {radius: 20}\n", sound % "celebrate"))
    data = json.loads(generate(repo)[f"{BOSS_DATA}/stone_colossus.json"])
    assert data["phase_change_sound"] == "minecraft:entity.evoker.celebrate"
    fight(repo, text=FIGHT.replace("arena: {radius: 20}\n", sound % "giggle"))
    assert_problem(repo, "phase_change_sound: unknown id 'minecraft:entity.evoker.giggle'")


def test_a_bosses_immunity_may_name_an_effect_tag(repo: RepoPaths) -> None:
    """RLM-601: #realmforge:bleeds makes a boss immune to Rend and Deep Wounds alike, and to any later bleed."""
    body(repo)
    fight(
        repo,
        text=FIGHT.replace(
            "arena: {radius: 20}\n",
            'arena: {radius: 20}\nimmune_to: [realmforge:frozen, "#realmforge:bleeds"]\n',
        ),
    )
    data = json.loads(generate(repo)[f"{BOSS_DATA}/stone_colossus.json"])
    assert data["immune_to"] == ["realmforge:frozen", "#realmforge:bleeds"]


@pytest.mark.parametrize(
    ("immune_to", "expected"),
    [
        (
            '"#realmforge:bleed"',
            "immune_to.0: unknown tag '#realmforge:bleed' in registry minecraft:mob_effect (did you "
            "mean: #realmforge:bleeds?)",
        ),
        ('"#realmforge:rend"', "immune_to.0: unknown tag '#realmforge:rend'"),
        ("[realmforge:rend, realmforge:rend]", "immune_to: named twice: realmforge:rend"),
    ],
)
def test_a_bosses_immunity_names_a_known_effect_or_tag_once(
    repo: RepoPaths, immune_to: str, expected: str
) -> None:
    body(repo)
    entries = immune_to if immune_to.startswith("[") else f"[{immune_to}]"
    fight(repo, text=FIGHT.replace("arena: {radius: 20}\n", f"arena: {{radius: 20}}\nimmune_to: {entries}\n"))
    assert_problem(repo, expected)


def test_a_boss_casts_no_ally_spell(repo: RepoPaths) -> None:
    body(repo)
    fight(
        repo,
        text=FIGHT.replace("realmforge:test_npc_target_bolt, cooldown", "realmforge:test_regrow, cooldown"),
    )
    assert_problem(repo, "realmforge:test_regrow targets realmforge:ally; a boss casts with")


@pytest.mark.parametrize(
    ("old", "new", "path"),
    [
        ("realmforge:test_titan_harden", "realmforge:test_frostbite", "phases.1.on_enter.0"),
        (
            "realmforge:test_npc_target_bolt, cooldown",
            "realmforge:test_frostbite, cooldown",
            "phases.0.abilities.0.spell",
        ),
    ],
)
def test_a_boss_casts_no_passive_spell(repo: RepoPaths, old: str, new: str, path: str) -> None:
    # RLM-554: a passive spell is never cast, so the boss would try it forever and it would never fire.
    body(repo)
    fight(repo, text=FIGHT.replace(old, new))
    assert_problem(repo, f"{path}: realmforge:test_frostbite is passive")


def test_a_boss_casts_no_aura(repo: RepoPaths) -> None:
    # RLM-595: only a player turns an aura on; a mob's cast of one is refused.
    body(repo)
    fight(
        repo,
        text=FIGHT.replace("realmforge:test_npc_target_bolt, cooldown", "realmforge:test_stance_a, cooldown"),
    )
    assert_problem(repo, "phases.0.abilities.0.spell: realmforge:test_stance_a is an aura")


def test_generation_writes_the_fight_the_body_and_the_expectations(repo: RepoPaths) -> None:
    body(repo)
    fight(repo)
    files = generate(repo)

    data = json.loads(files[f"{BOSS_DATA}/stone_colossus.json"])
    assert data["entity"] == "realmforge:stone_colossus"
    assert data["level"] == 12
    assert data["arena"] == {"radius": 20.0}
    assert data["bar_color"] == "red"
    assert data["phase_change_ticks"] == 60
    assert [phase["id"] for phase in data["phases"]] == ["waking", "fury", "last_stand"]
    assert "enter_when" not in data["phases"][0]
    assert data["phases"][0]["abilities"] == [
        {"spell": "realmforge:test_npc_target_bolt", "cooldown_ticks": 80}
    ]
    assert data["phases"][1]["enter_when"] == {"type": "realmforge:health_below", "health": 0.6}
    assert data["phases"][1]["on_enter"] == ["realmforge:test_titan_harden"]
    assert data["phases"][2]["enter_when"] == {"type": "realmforge:time_in_phase", "after_ticks": 600}
    assert data["phases"][1]["name"] == "boss.realmforge.stone_colossus.phases.1.name"

    lang = json.loads(files[LANG])
    assert lang["boss.realmforge.stone_colossus.phases.1.name"] == "Stone Fury"
    assert lang["entity.realmforge.stone_colossus"] == "Stone Colossus"
    assert lang["gui.realmforge.boss_bar_title"] == "%1$s — %2$s"

    assert "realmforge:stone_colossus" in json.loads(files[BOSSES_TAG])["values"]
    registrations = files[REGISTRATIONS].decode()
    assert 'Archetypes.create("boss", type, level, STONE_COLOSSUS_SPEC)' in registrations
    assert "EntityType<CustomMob>> STONE_COLOSSUS" in registrations
    assert "STONE_COLOSSUS_SPEC = new CustomMobSpec(CustomMobSpec.Idle.GUARD," in registrations
    assert ".clientTrackingRange(10)" in registrations

    mob_expectations = files[MOB_EXPECTATIONS].decode()
    assert '"c:bosses"' in mob_expectations
    expectations = files[BOSS_EXPECTATIONS].decode()
    assert '"realmforge:stone_colossus",\n                    "realmforge:stone_colossus",' in expectations
    assert '"realmforge:health_below", 0.6,' in expectations
    assert '"realmforge:time_in_phase", 600.0,' in expectations
    assert 'new AbilityExpectation("realmforge:test_npc_target_bolt", 80)' in expectations


def test_no_bosses_still_compile(repo: RepoPaths) -> None:
    for name in ("astone", "illusioner", "test_oracle", "test_titan"):
        (repo.content / "bosses" / f"{name}.yaml").unlink()
        (repo.content / "mobs" / f"{name}.yaml").unlink()
    # The bosses' kill XP ranks name their bodies; the decoy test's mob looks like the titan (RLM-822), and the
    # Illusioner's images like him (RLM-827).
    drop_boss_ranks(repo)
    (repo.content / "spells" / "illusioner_mirror_images.yaml").unlink()
    (repo.content / "mobs" / "illusioner_image.yaml").unlink()
    (repo.content / "spells" / "test_titan_decoy.yaml").unlink()
    (repo.content / "mobs" / "test_titan_image.yaml").unlink()
    drop_unused_mob_art(repo)
    files = generate(repo)
    assert "BOSSES = List.of();" in files[BOSS_EXPECTATIONS].decode()
    assert not any(path.startswith(BOSS_DATA) for path in files)
    assert BOSSES_TAG not in files


# RLM-821: a boss that fights from a distance

RANGED = BODY.replace("melee: {attack_interval_seconds: 2}", "ranged: {reach_blocks: 12}")


def test_a_ranged_boss_reaches_the_game(repo: RepoPaths) -> None:
    body(repo, text=RANGED.replace("reach_blocks: 12", "reach_blocks: 14"))
    fight(repo)
    files = generate(repo)
    registrations = files[REGISTRATIONS].decode()
    # The Illusioner, the test oracle and this one; the melee bosses have none.
    assert registrations.count("Optional.of(new CustomMobSpec.Ranged(14.0)),") == 1
    assert registrations.count("new CustomMobSpec.Ranged(") == 3


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (BODY + "ranged: {reach_blocks: 12}\n", "a boss names exactly one of melee and ranged"),
        (RANGED.replace("ranged: {reach_blocks: 12}\n", ""), "a boss names exactly one of melee and ranged"),
        (RANGED + "sounds: {attack: minecraft:entity.iron_golem.attack}\n", "a ranged one never swings"),
        (
            RANGED.replace("archetype: boss", "archetype: melee"),
            "ranged is only for archetype boss, not melee",
        ),
        (RANGED.replace("reach_blocks: 12", "reach_blocks: 3.5"), "ranged.reach_blocks"),
        (RANGED.replace("reach_blocks: 12", "reach_blocks: 32.5"), "ranged.reach_blocks"),
    ],
)
def test_a_boss_is_melee_or_ranged(repo: RepoPaths, text: str, expected: str) -> None:
    body(repo, text=text)
    fight(repo)
    assert any(expected in problem for problem in problems_for(repo)), problems_for(repo)
