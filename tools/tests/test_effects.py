"""Status effects (content/effects/): validation and generation (architecture 11.4; C3c, RLM-26)."""

from __future__ import annotations

import json
import struct

import pytest

from realmforge_tools.generate import generate_all
from realmforge_tools.problems import ValidationFailed
from realmforge_tools.project import RepoPaths
from realmforge_tools.schema.effect import EffectDef, modifier_id
from realmforge_tools.validate import load_and_validate
from tests.conftest import drop_class_kits, drop_mob_ranks, drop_unused_mob_art, write

LANG = "mod/src/generated/resources/assets/realmforge/lang/en_us.json"
ICONS = "mod/src/generated/resources/assets/realmforge/textures/mob_effect"
REGISTRATIONS = "mod/src/generated/java/io/github/matejkadlec/realmforge/generated/GeneratedEffects.java"
EXPECTATIONS = (
    "qa-mod/src/generated/java/io/github/matejkadlec/realmforge/qa/generated/GeneratedEffectExpectations.java"
)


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


def effect(repo: RepoPaths, name: str, body: str) -> None:
    write(repo.content / "effects" / f"{name}.yaml", f"id: {name}\nname: {{en_us: Frostbite}}\n{body}")


def effect_model(**fields: object) -> EffectDef:
    data = {
        "id": "frostbite",
        "name": {"en_us": "Frostbite"},
        "category": "harmful",
        "color": "#7FBFFF",
        "periodic": {"type": "damage", "school": "realmforge:frost", "amount": 1, "interval_seconds": 1},
        **fields,
    }
    return EffectDef.model_validate(data)


def test_repository_effects_are_the_engine_tests() -> None:
    content, _ = load_and_validate(RepoPaths())
    assert {entry.model.id for entry in content.effects} == {
        "battle_shout",
        "burning",
        "cracked_stone",
        "dampened",
        "deep_wounds",
        "disarmed",
        "disarmed_immunity",
        "enraged",
        "frozen",
        "frozen_immunity",
        "ice_barrier",
        "icy_veins",
        "petrified",
        "petrified_immunity",
        "rallied",
        "rend",
        "silenced",
        "silenced_immunity",
        "stone_ward",
        "stun_immunity",
        "stunned",
        "test_burning",
        "test_regrowth",
        "test_sapped",
        "weight_of_stone",
    }


@pytest.mark.parametrize(
    ("fields", "expected"),
    [
        ({"periodic": None}, "an effect gives modifiers, periodic damage or healing, stacks, an immunity"),
        ({"category": "cursed"}, "Input should be 'beneficial', 'harmful' or 'neutral'"),
        ({"color": "blue"}, "String should match pattern"),
        (
            {
                "periodic": {
                    "type": "damage",
                    "school": "realmforge:frost",
                    "amount": 0,
                    "interval_seconds": 1,
                }
            },
            "Input should be greater than 0",
        ),
        (
            {
                "periodic": {
                    "type": "damage",
                    "school": "realmforge:frost",
                    "amount": 1,
                    "interval_seconds": 0.1,
                }
            },
            "interval_seconds is from 0.25 to 10 seconds",
        ),
        (
            {"periodic": {"type": "drain", "school": "realmforge:frost", "amount": 1, "interval_seconds": 1}},
            "Input should be 'damage' or 'heal'",
        ),
        (
            {
                "modifiers": [
                    {"attribute": "minecraft:movement_speed", "operation": "add_value", "amount": -0.01},
                    {
                        "attribute": "minecraft:movement_speed",
                        "operation": "add_multiplied_total",
                        "amount_percent": -10,
                    },
                ]
            },
            "one modifier per attribute: minecraft:movement_speed",
        ),
        (
            {
                "modifiers": [
                    {
                        "attribute": "minecraft:movement_speed",
                        "operation": "add_multiplied_total",
                        "amount": 1,
                    }
                ]
            },
            "add_multiplied_total multiplies: write the amount as amount_percent",
        ),
    ],
)
def test_invalid_effects_are_rejected(fields: dict, expected: str) -> None:
    with pytest.raises(ValueError, match=expected):
        effect_model(**fields)


def test_the_school_must_exist(repo: RepoPaths) -> None:
    effect(
        repo,
        "frostbite",
        "category: harmful\ncolor: '#7FBFFF'\n"
        "periodic: {type: damage, school: realmforge:ice, amount: 1, interval_seconds: 1}\n",
    )
    assert_problem(repo, "periodic.school: unknown id 'realmforge:ice'")


def test_only_magic_ticks_add_spell_power(repo: RepoPaths) -> None:
    effect(
        repo,
        "bleeding",
        "category: harmful\ncolor: '#AA0000'\n"
        "periodic: {type: damage, school: realmforge:physical, amount: 1, spell_power_percent: 5, "
        "interval_seconds: 0.5}\n",
    )
    assert_problem(
        repo, "periodic.spell_power_percent: realmforge:physical is a physical school, and only magic scales"
    )


def test_modifiers_name_attributes_in_their_unit(repo: RepoPaths) -> None:
    effect(
        repo,
        "frostbite",
        "category: harmful\ncolor: '#7FBFFF'\nmodifiers:\n"
        "  - {attribute: minecraft:speediness, operation: add_value, amount: 1}\n"
        "  - {attribute: realmforge:crit_chance, operation: add_value, amount: 0.1}\n"
        "  - {attribute: realmforge:strength, operation: add_value, amount_percent: 10}\n",
    )
    problems = problems_for(repo)
    assert any("modifiers.0.attribute: unknown id 'minecraft:speediness'" in p for p in problems), problems
    assert any("realmforge:crit_chance is a share: write the amount as amount_percent" in p for p in problems)
    assert any("realmforge:strength counts points: add_value takes amount" in p for p in problems)


def test_effects_join_the_mob_effect_registry(repo: RepoPaths) -> None:
    _, universe = load_and_validate(repo)
    assert universe.contains("minecraft:mob_effect", "realmforge:test_burning")


def test_a_text_group_may_not_be_named_effect(repo: RepoPaths) -> None:
    write(repo.content / "texts" / "effect.yaml", "id: effect\ntexts:\n  test_burning: {en_us: Clash}\n")
    assert_problem(repo, "'effect' is the translation key prefix of content/effects/")


def test_registrations(repo: RepoPaths) -> None:
    java = generate(repo)[REGISTRATIONS].decode()
    assert (
        "    public static final DeferredHolder<MobEffect, MobEffect> TEST_BURNING =\n"
        '            EFFECTS.register("test_burning", () -> new StatusEffect(MobEffectCategory.HARMFUL, 0xFF7F1F,\n'
        '                    Optional.of(Periodic.damage("realmforge:fire", 2.0, 0.1, 20))));\n'
    ) in java
    assert (
        '                    .modifier("minecraft:movement_speed", '
        '"realmforge:effect.test_sapped.minecraft.movement_speed", -0.2, '
        "AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL)\n"
    ) in java
    assert (
        "ALL = List.of(BATTLE_SHOUT, BURNING, CRACKED_STONE, DAMPENED, DEEP_WOUNDS, DISARMED, DISARMED_IMMUNITY, "
        "ENRAGED, FROZEN, FROZEN_IMMUNITY, ICE_BARRIER, ICY_VEINS, PETRIFIED, PETRIFIED_IMMUNITY, RALLIED, REND, "
        "SILENCED, SILENCED_IMMUNITY, STONE_WARD, STUN_IMMUNITY, STUNNED, TEST_BURNING, TEST_REGROWTH, "
        "TEST_SAPPED, WEIGHT_OF_STONE);"
    ) in java


def test_modifier_ids_name_the_effect_and_the_attribute() -> None:
    assert (
        modifier_id("test_sapped", "realmforge:spell_power")
        == "realmforge:effect.test_sapped.realmforge.spell_power"
    )


def test_names_and_icons(repo: RepoPaths) -> None:
    files = generate(repo)
    assert json.loads(files[LANG])["effect.realmforge.test_regrowth"] == "Test Regrowth"
    icon = files[f"{ICONS}/test_regrowth.png"]
    # Vanilla's effect icons are 18 by 18 (assets/minecraft/textures/mob_effect/).
    assert icon.startswith(b"\x89PNG") and struct.unpack(">II", icon[16:24]) == (18, 18)
    assert files[f"{ICONS}/test_burning.png"] != files[f"{ICONS}/test_regrowth.png"]


def test_expectations(repo: RepoPaths) -> None:
    expectations = generate(repo)[EXPECTATIONS].decode()
    assert (
        "            new EffectExpectation(\n"
        '                    "realmforge:test_regrowth",\n'
        '                    "effect.realmforge.test_regrowth",\n'
        '                    "beneficial",\n'
        "                    0x4FCF6F,\n"
        "                    List.of(),\n"
        '                    Optional.of(new PeriodicExpectation("heal", "realmforge:arcane", 2.0, 0.1, 20)),\n'
        "                    Optional.empty(),\n"
        "                    false,\n"
        "                    0.0,\n"
        "                    Optional.empty(),\n"
        "                    Optional.empty(),\n"
        "                    false,\n"
        "                    Optional.empty(),\n"
        "                    false,\n"
        "                    1.0,\n"
        "                    false,\n"
        "                    List.of())"
    ) in expectations
    assert (
        'new ModifierExpectation("realmforge:spell_power", "realmforge:effect.test_sapped.realmforge.spell_power", '
        '-1.0, "add_value", -2.0)'
    ) in expectations


def test_no_effects_still_compile(repo: RepoPaths) -> None:
    # The spells that apply them go too, with the class kits that teach some of them, and the mobs.
    for file in (repo.content / "effects").glob("*.yaml"):
        file.unlink()
    for name in (
        "test_lunge_rush",
        "test_ignite",
        "test_kindle",
        "test_ember_field",
        "test_regrow",
        "test_sap",
        "astone_cracked_stone",
        "astone_quake",
        "stoneform",
        "stone_ward",
        "test_titan_summon",
        "illusioner_mirror_images",
        "illusioner_rally",
        "illusioner_silence",
        "test_sentinel_decoy",
        "test_titan_decoy",
        "battle_shout",
        "fireball",
        "ice_barrier",
        "icy_veins",
        "shield_bash",
        "shatter",
        "test_rend",
        "test_lacerate",
        "test_deep_wound",
        "test_deep_wounds",
        "test_ice_lance",
        "test_frostbite",
        "test_bloodthirst",
        "cone_of_cold",
        "frost_nova",
        "ice_lance",
        "frostbite",
        "blizzard",
        "charge",
        "rend",
        "deep_wounds",
        "bloodthirst",
    ):
        (repo.content / "spells" / f"{name}.yaml").unlink()
    drop_class_kits(repo.content)
    # The Hewn cast, or enrage with, some of them (RLM-754), and Astone's boulder, the Hound's pounce and the
    # Lurker's roll spare their tag.
    for file in [*(repo.content / "mobs").glob("*.yaml"), *(repo.content / "bosses").glob("*.yaml")]:
        file.unlink()
    for name in ("astone_boulder", "hound_pounce", "lurker_roll"):
        (repo.content / "spells" / f"{name}.yaml").unlink()
    drop_mob_ranks(repo)
    drop_unused_mob_art(repo)
    files = generate(repo)
    assert "ALL = List.of();" in files[REGISTRATIONS].decode()
    assert "EFFECTS = List.of();" in files[EXPECTATIONS].decode()
    assert not any(path.startswith(ICONS) for path in files)
    assert not any("/tags/mob_effect/" in path for path in files)


# Stacks of damage over time (RLM-539)


@pytest.mark.parametrize(
    ("fields", "expected"),
    [
        (
            {
                "stacks": {"school": "realmforge:physical", "interval_seconds": 0.5},
                "periodic": {
                    "type": "damage",
                    "school": "realmforge:fire",
                    "amount": 1,
                    "interval_seconds": 1,
                },
            },
            "an effect's ticks come from periodic or from stacks, not both",
        ),
        (
            {
                "periodic": None,
                "category": "beneficial",
                "stacks": {"school": "realmforge:physical", "interval_seconds": 1},
            },
            "stacks deal damage over time, so the effect is harmful",
        ),
        (
            {"periodic": None, "stacks": {"school": "realmforge:physical", "interval_seconds": 0.1}},
            "interval_seconds is from 0.25 to 10 seconds",
        ),
    ],
)
def test_invalid_stacks_are_rejected(fields: dict, expected: str) -> None:
    with pytest.raises(ValueError) as excinfo:
        effect_model(**fields)
    assert expected in str(excinfo.value)


def test_stacks_and_a_look_are_generated(repo: RepoPaths) -> None:
    effect(
        repo,
        "test_bleed",
        'category: harmful\ncolor: "#8A0303"\nlook: ice\n'
        "stacks: {school: realmforge:physical, interval_seconds: 0.5, ignores_armor: true}\n",
    )
    files = generate(repo)
    registrations = files[REGISTRATIONS].decode()
    assert (
        '.looks(StatusEffect.Look.ICE)\n                    .stacks("realmforge:physical", 10, true)'
        in registrations
    )
    assert (
        'Optional.of(new StacksExpectation("realmforge:physical", 10, true))' in files[EXPECTATIONS].decode()
    )


def test_rend_and_deep_wounds_are_bleeds_of_their_own() -> None:
    """RLM-601: Bleeding split into two effects, each a bleed of the tag realmforge:bleeds."""
    content, universe = load_and_validate(RepoPaths())
    effects = {entry.model.id: entry.model for entry in content.effects}
    for name in ("rend", "deep_wounds"):
        bleed = effects[name]
        assert bleed.tags == ["realmforge:bleeds"], name
        assert bleed.stacks is not None and bleed.stacks.school == "realmforge:physical", name
        assert bleed.stacks.ignores_armor and bleed.stacks.interval_seconds == 0.5, name
    assert effects["rend"].name.en_us == "Rend"
    assert effects["deep_wounds"].name.en_us == "Deep Wounds"
    assert "bleeding" not in effects
    assert universe.contains_tag("minecraft:mob_effect", "realmforge:bleeds")


def test_an_effects_tags_are_generated_with_their_members(repo: RepoPaths) -> None:
    stacks = "stacks: {school: realmforge:physical, interval_seconds: 0.5, ignores_armor: true}\n"
    effect(repo, "test_gash", f'category: harmful\ncolor: "#8A0303"\n{stacks}tags: [realmforge:bleeds]\n')
    files = generate(repo)
    tag = json.loads(files["mod/src/generated/resources/data/realmforge/tags/mob_effect/bleeds.json"])
    assert tag == {"values": ["realmforge:deep_wounds", "realmforge:rend", "realmforge:test_gash"]}
    expectations = files[EXPECTATIONS].decode()
    assert 'List.of("realmforge:bleeds"))' in expectations
    assert "boolean noSprint, List<String> tags)" in expectations


@pytest.mark.parametrize(
    ("fields", "expected"),
    [
        ({"tags": ["minecraft:bleeds"]}, "tags are ours, realmforge:<name>: minecraft:bleeds"),
        ({"tags": ["realmforge:a", "realmforge:a"]}, "a tag is named once: realmforge:a"),
        ({"tags": ["realmforge:bleeds"]}, "an effect of realmforge:bleeds is a bleed"),
        (
            {
                "tags": ["realmforge:bleeds"],
                "periodic": None,
                "stacks": {"school": "realmforge:frost", "interval_seconds": 0.5, "ignores_armor": True},
            },
            "an effect of realmforge:bleeds is a bleed",
        ),
        (
            {
                "tags": ["realmforge:bleeds"],
                "periodic": None,
                "stacks": {"school": "realmforge:physical", "interval_seconds": 0.5},
            },
            "stacks of realmforge:physical damage with ignores_armor: true",
        ),
    ],
)
def test_invalid_tags_are_rejected(fields: dict, expected: str) -> None:
    with pytest.raises(ValueError) as excinfo:
        effect_model(**fields)
    assert expected in str(excinfo.value)


def test_the_stacks_school_must_exist(repo: RepoPaths) -> None:
    effect(
        repo,
        "test_bleed",
        'category: harmful\ncolor: "#8A0303"\nstacks: {school: realmforge:shadow, interval_seconds: 0.5}\n',
    )
    assert_problem(repo, "stacks.school")


def test_an_immunity_needs_no_modifiers_and_is_never_harmful() -> None:
    immunity = effect_model(periodic=None, category="beneficial", immune_to="realmforge:stunned")
    assert immunity.immune_to == "realmforge:stunned"
    with pytest.raises(ValueError) as excinfo:
        effect_model(periodic=None, immune_to="realmforge:stunned")
    assert "an immunity protects its holder, so it is beneficial or neutral" in str(excinfo.value)


@pytest.mark.parametrize(
    ("on_bosses", "expected"),
    [
        ({"duration_percent": 0, "immunity": "realmforge:a", "immunity_seconds": 10}, "greater than 0"),
        (
            {"duration_percent": 150, "immunity": "realmforge:a", "immunity_seconds": 10},
            "less than or equal to 100",
        ),
        (
            {"duration_percent": 50, "immunity": "realmforge:a", "immunity_seconds": 0},
            "immunity_seconds is above 0",
        ),
    ],
)
def test_invalid_rules_on_bosses_are_rejected(on_bosses: dict, expected: str) -> None:
    with pytest.raises(ValueError) as excinfo:
        effect_model(on_bosses=on_bosses)
    assert expected in str(excinfo.value)


def test_stun_and_frozen_are_halved_on_bosses_then_immune() -> None:
    """RLM-615 (Matěj, 2026-11-04): Stunned and Frozen last 50 % on a boss, then 10 s of their own immunity."""
    content, _ = load_and_validate(RepoPaths())
    effects = {entry.model.id: entry.model for entry in content.effects}
    for name, immunity in (
        ("stunned", "stun_immunity"),
        ("frozen", "frozen_immunity"),
        # RLM-754: by the same rule.
        ("petrified", "petrified_immunity"),
        ("silenced", "silenced_immunity"),
        ("disarmed", "disarmed_immunity"),
    ):
        rule = effects[name].on_bosses
        assert rule is not None
        assert (rule.duration_percent, rule.immunity, rule.immunity_seconds) == (
            50,
            f"realmforge:{immunity}",
            10,
        )
        assert effects[immunity].immune_to == f"realmforge:{name}"
        assert effects[immunity].category == "beneficial"


def test_an_immunity_and_a_rule_on_bosses_are_generated(repo: RepoPaths) -> None:
    effect(
        repo,
        "test_daze_immunity",
        'category: beneficial\ncolor: "#FFFFFF"\nimmune_to: realmforge:test_daze\n',
    )
    effect(
        repo,
        "test_daze",
        'category: harmful\ncolor: "#F4D35E"\nstun: true\n'
        "modifiers:\n"
        "  - {attribute: minecraft:movement_speed, operation: add_multiplied_total, amount_percent: -100}\n"
        "  - {attribute: minecraft:jump_strength, operation: add_multiplied_total, amount_percent: -100}\n"
        "on_bosses: {duration_percent: 25, immunity: realmforge:test_daze_immunity, immunity_seconds: 6}\n",
    )
    files = generate(repo)
    registrations = files[REGISTRATIONS].decode()
    assert '.immuneTo("realmforge:test_daze")' in registrations
    assert '.onBosses(0.25, "realmforge:test_daze_immunity", 120)' in registrations
    expectations = files[EXPECTATIONS].decode()
    assert 'Optional.of("realmforge:test_daze"),' in expectations
    assert 'Optional.of(new OnBossesExpectation(0.25, "realmforge:test_daze_immunity", 120))' in expectations
    assert files[LANG] and f"{ICONS}/test_daze_immunity.png" in files


def test_an_immunity_names_an_effect_that_exists(repo: RepoPaths) -> None:
    effect(
        repo, "test_daze_immunity", 'category: beneficial\ncolor: "#FFFFFF"\nimmune_to: realmforge:dazed\n'
    )
    assert_problem(repo, "immune_to: unknown id 'realmforge:dazed'")


def test_a_rule_on_bosses_names_an_immunity_to_its_effect(repo: RepoPaths) -> None:
    effect(
        repo,
        "test_slow",
        'category: harmful\ncolor: "#7FBFFF"\n'
        "modifiers: [{attribute: minecraft:movement_speed, operation: add_multiplied_total, amount_percent: -50}]\n"
        "on_bosses: {duration_percent: 50, immunity: realmforge:stun_immunity, immunity_seconds: 10}\n",
    )
    assert_problem(
        repo,
        "on_bosses.immunity: realmforge:stun_immunity is no immunity to realmforge:test_slow: its immune_to names "
        "realmforge:stunned",
    )
    effect(
        repo,
        "test_slow",
        'category: harmful\ncolor: "#7FBFFF"\n'
        "modifiers: [{attribute: minecraft:movement_speed, operation: add_multiplied_total, amount_percent: -50}]\n"
        "on_bosses: {duration_percent: 50, immunity: minecraft:resistance, immunity_seconds: 10}\n",
    )
    assert_problem(repo, "on_bosses.immunity: minecraft:resistance is no effect of content/effects/")


# Hindrances and shares of damage (RLM-754)


@pytest.mark.parametrize(
    ("fields", "expected"),
    [
        (
            {"category": "beneficial", "silence": True},
            "silence: it hinders its holder, so the effect is harmful",
        ),
        (
            {"category": "neutral", "disarm": True},
            "disarm: it hinders its holder",
        ),
        ({"category": "beneficial", "rage_gained_percent": 50}, "rage_gained_percent: it hinders its holder"),
        ({"category": "beneficial", "no_sprint": True}, "no_sprint: it hinders its holder"),
        ({"damage_taken": {"percent": 100}}, "Input should be less than 100"),
        ({"damage_taken": {"percent": 50, "hits": 0}}, "Input should be greater than or equal to 1"),
    ],
)
def test_invalid_hindrances_are_rejected(fields: dict, expected: str) -> None:
    with pytest.raises(ValueError) as excinfo:
        effect_model(periodic=None, **fields)
    assert expected in str(excinfo.value)


def test_each_hindrance_is_an_effect_of_its_own_and_is_generated(repo: RepoPaths) -> None:
    files = generate(repo)
    java = files[REGISTRATIONS].decode()
    for name, calls in {
        "SILENCED": ".silences()",
        "DISARMED": ".disarms()",
        "DAMPENED": ".rageGained(0.5)",
        "STONE_WARD": ".damageTaken(0.5, 3)",
        "PETRIFIED": ".damageTaken(0.5, 0)",
        "WEIGHT_OF_STONE": ".noSprint()",
    }.items():
        registration = java.split(f"MobEffect> {name} =")[1].split(";\n")[0]
        assert calls in registration, (name, registration)
    assert ".looks(StatusEffect.Look.STONE)" in java
    expectations = files[EXPECTATIONS].decode()
    assert "Optional.of(new DamageTakenExpectation(0.5, 3))" in expectations
    assert "Optional.of(new DamageTakenExpectation(0.5, 0))" in expectations


def test_the_eight_effects_have_drawn_icons() -> None:
    icons = RepoPaths().root / "art" / "textures" / "effect"
    for name in (
        "weight_of_stone",
        "dampened",
        "enraged",
        "stone_ward",
        "rallied",
        "silenced",
        "disarmed",
        "petrified",
    ):
        assert (icons / f"{name}.png").is_file(), name
