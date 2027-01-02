"""``realmforge:lunge`` (RLM-932) in the pipeline: a mob's rush or leap along a fixed line, its data and expectations,
whom its parts act on, and the spells that may use it."""

from __future__ import annotations

import json

import pytest

from realmforge_tools.project import RepoPaths
from realmforge_tools.schema.spell import SpellDef
from tests.test_spells import EXPECTATIONS, SPELL_DATA, assert_problem, generate, spell, spell_model

LUNGE = (
    "school: realmforge:physical\n"
    "scales_with: attack_damage\n"
    "targeting: {type: realmforge:ground_point, range: 12}\n"
    "cast: {type: cast_time, duration_seconds: 1}\n"
    "npc_only: true\n"
    "effects:\n"
    "  - type: realmforge:lunge\n"
    "    speed: 12\n"
    "    overshoot_blocks: 4\n"
    "    contact:\n"
    "      radius: 1\n"
    "      effects:\n"
    "        - {type: realmforge:damage, amount: 2, attack_damage_percent: 20}\n"
    "    landing:\n"
    "      radius: 1.25\n"
    "      effects:\n"
    "        - {type: realmforge:knockback, strength: 1}\n"
    "    end_effects:\n"
    "      - {type: realmforge:apply_effect, effect: realmforge:stunned, duration_seconds: 1.5}\n"
    "    blocked_effects:\n"
    "      - {type: realmforge:apply_effect, effect: realmforge:stunned, duration_seconds: 2.5}\n"
)


def test_a_lunge_is_in_game_units(repo: RepoPaths) -> None:
    spell(repo, "test_pounce", LUNGE)
    lunge = json.loads(generate(repo)[f"{SPELL_DATA}/test_pounce.json"])["effects"][0]
    assert (lunge["type"], lunge["speed"], lunge["overshoot_blocks"], lunge["lift_blocks"]) == (
        "realmforge:lunge",
        12,
        4,
        0,
    )
    assert lunge["contact"]["radius"] == 1
    assert lunge["contact"]["effects"][0]["attack_damage"] == 0.2
    assert lunge["landing"] == {"radius": 1.25, "effects": [{"type": "realmforge:knockback", "strength": 1}]}
    assert lunge["end_effects"][0]["duration_ticks"] == 30
    assert lunge["blocked_effects"][0]["duration_ticks"] == 50


def test_a_lunge_spares_a_tag_our_mobs_fill(repo: RepoPaths) -> None:
    spares = LUNGE.replace("    contact:", "    spares: realmforge:stone_creatures\n    contact:")
    spell(repo, "test_pounce", spares)
    files = generate(repo)
    assert json.loads(files[f"{SPELL_DATA}/test_pounce.json"])["effects"][0]["spares"] == (
        "realmforge:stone_creatures"
    )
    pounce = files[EXPECTATIONS].decode().split('"realmforge:test_pounce"')[1]
    assert 'Map.of("spares", "realmforge:stone_creatures")' in pounce
    spell(repo, "test_pounce", spares.replace("stone_creatures", "glass_creatures"))
    assert_problem(repo, "effects.0.spares: no mob in content/mobs/ is tagged realmforge:glass_creatures")


def test_unset_parts_of_a_lunge_are_left_out(repo: RepoPaths) -> None:
    """Without blocked_effects a wall runs end_effects, which an empty list would not say."""
    lunge = json.loads(generate(repo)[f"{SPELL_DATA}/test_lunge_leap.json"])["effects"][0]
    assert set(lunge) == {"type", "speed", "overshoot_blocks", "lift_blocks", "landing", "end_effects"}


def test_expectations_say_what_each_part_has(repo: RepoPaths) -> None:
    java = generate(repo)[EXPECTATIONS].decode()
    rush = java.split('"realmforge:test_lunge_rush"')[1]
    assert (
        'Map.of("blocked_effects", 1.0, "contact", 1.0, "contact_radius", 1.0, "end_effects", 1.0, '
        '"lift_blocks", 0.0, "overshoot_blocks", 4.0, "speed", 12.0)'
    ) in rush


def test_its_own_effects_come_in_the_games_order(repo: RepoPaths) -> None:
    lunge = {
        "type": "realmforge:lunge",
        "speed": 12,
        "contact": {"radius": 1, "effects": [{"type": "realmforge:damage", "amount": 1}]},
        "landing": {"radius": 2, "effects": [{"type": "realmforge:damage", "amount": 2}]},
        "end_effects": [{"type": "realmforge:heal", "amount": 3}],
        "blocked_effects": [{"type": "realmforge:heal", "amount": 4}],
    }
    model = lunging(effects=[lunge])
    assert [path for path, _ in model.all_effects()] == [
        "effects.0",
        "effects.0.contact.effects.0",
        "effects.0.landing.effects.0",
        "effects.0.end_effects.0",
        "effects.0.blocked_effects.0",
    ]


def lunging(**fields: object) -> SpellDef:
    data = {
        "targeting": {"type": "realmforge:ground_point", "range": 12},
        "npc_only": True,
        "effects": [{"type": "realmforge:lunge", "speed": 12}],
    }
    return spell_model(**(data | fields))


@pytest.mark.parametrize(
    ("fields", "expected"),
    [
        ({"npc_only": False}, "npc_only: realmforge:lunge moves a mob on the server"),
        (
            {"targeting": {"type": "realmforge:enemy", "range": 12}},
            "targeting.type: realmforge:lunge goes along a fixed line through a spot on the ground, so the targeting "
            "is realmforge:ground_point, not realmforge:enemy",
        ),
        (
            {"cast": {"type": "channel", "duration_seconds": 2, "interval_seconds": 1}},
            "cast.type: a channel would start its realmforge:lunge again at every tick",
        ),
        ({"effects": [{"type": "realmforge:lunge", "speed": 12}] * 2}, "at most one realmforge:lunge"),
        (
            {"description": {"en_us": "Within {radius} blocks."}},
            "{radius} reads the realmforge:lunge's landing or contact, and it has neither",
        ),
    ],
)
def test_a_spell_that_cannot_lunge_is_refused(fields: dict[str, object], expected: str) -> None:
    with pytest.raises(ValueError) as refusal:
        lunging(**fields)
    assert expected in str(refusal.value)


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        (("npc_only: true\n", ""), "npc_only"),
        (("realmforge:ground_point, range: 12", "realmforge:self"), "targeting"),
        (("speed: 12", "speed: 0"), "speed"),
        (("speed: 12", "speed: 61"), "speed"),
        (("overshoot_blocks: 4", "overshoot_blocks: 25"), "overshoot_blocks"),
        (("overshoot_blocks: 4", "overshoot_blocks: 4\n    lift_blocks: 9"), "lift_blocks"),
        (("radius: 1.25", "radius: 17"), "landing.radius"),
        (
            ("realmforge:knockback, strength: 1", "realmforge:heal, amount: 2"),
            "realmforge:heal cannot act on the enemies a lunge reaches",
        ),
        (
            (
                "realmforge:apply_effect, effect: realmforge:stunned, duration_seconds: 2.5",
                "realmforge:knockback, strength: 1",
            ),
            "effects.0.blocked_effects.0.type: realmforge:knockback cannot act on the caster itself",
        ),
        (
            (
                "effect: realmforge:stunned, duration_seconds: 1.5",
                "effect: realmforge:dizzy, duration_seconds: 1",
            ),
            "effects.0.end_effects.0.effect",
        ),
    ],
)
def test_invalid_lunges_are_rejected(repo: RepoPaths, change: tuple[str, str], expected: str) -> None:
    assert change[0] in LUNGE
    spell(repo, "test_pounce", LUNGE.replace(*change))
    assert_problem(repo, expected)
