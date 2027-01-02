"""Sounds (content/sounds/): our sound events, validation and generation (A3, ADR 0007, architecture 6.2)."""

from __future__ import annotations

import json

import pytest

from realmforge_tools.generate import generate_all
from realmforge_tools.problems import ValidationFailed
from realmforge_tools.project import RepoPaths
from realmforge_tools.schema.sound import SoundGroupDef, sound_id, subtitle_key
from realmforge_tools.sound.convert import ogg_info
from realmforge_tools.validate import load_and_validate
from tests.conftest import write

SOUNDS_JSON = "mod/src/generated/resources/assets/realmforge/sounds.json"
LANG = "mod/src/generated/resources/assets/realmforge/lang/en_us.json"
REGISTRATIONS = "mod/src/generated/java/io/github/matejkadlec/realmforge/generated/GeneratedSounds.java"

ROCK = """category: entity
events:
  hurt:
    subtitle: {en_us: Rock cracks}
    sounds:
      - {event: minecraft:block.deepslate.break, pitch: 0.8}
      - {event: minecraft:entity.iron_golem.hurt, volume: 0.5}
"""


def problems_for(repo: RepoPaths) -> list[str]:
    with pytest.raises(ValidationFailed) as excinfo:
        load_and_validate(repo)
    return [str(p) for p in excinfo.value.problems]


def generate(repo: RepoPaths) -> dict[str, bytes]:
    content, _ = load_and_validate(repo)
    return {repo.rel(path): data for path, data in generate_all(content, repo).items()}


def sounds(repo: RepoPaths, name: str, body: str) -> None:
    write(repo.content / "sounds" / f"{name}.yaml", f"id: {name}\n{body}")


def test_repository_sounds_are_the_first_spells_and_our_mobs(repo: RepoPaths) -> None:
    content, universe = load_and_validate(repo)
    ids = sorted(sound_id(entry.model, name) for entry in content.sounds for name in entry.model.events)
    assert ids == [
        "realmforge:entity.astone.ambient",
        "realmforge:entity.astone.attack",
        "realmforge:entity.astone.death",
        "realmforge:entity.astone.hurt",
        "realmforge:entity.astone.step",
        "realmforge:entity.boulder_lurker.ambient",
        "realmforge:entity.boulder_lurker.attack",
        "realmforge:entity.boulder_lurker.death",
        "realmforge:entity.boulder_lurker.hurt",
        "realmforge:entity.boulder_lurker.rumble",
        "realmforge:entity.boulder_lurker.step",
        "realmforge:entity.boulder_lurker.wake",
        "realmforge:entity.hewn_chanter.ambient",
        "realmforge:entity.hewn_chanter.death",
        "realmforge:entity.hewn_chanter.hurt",
        "realmforge:entity.hewn_hound.ambient",
        "realmforge:entity.hewn_hound.attack",
        "realmforge:entity.hewn_hound.death",
        "realmforge:entity.hewn_hound.hurt",
        "realmforge:entity.hewn_hound.pounce",
        "realmforge:entity.hewn_hound.step",
        "realmforge:entity.hewn_sentinel.ambient",
        "realmforge:entity.hewn_sentinel.attack",
        "realmforge:entity.hewn_sentinel.death",
        "realmforge:entity.hewn_sentinel.hurt",
        "realmforge:entity.hewn_sentinel.step",
        "realmforge:entity.illusioner.ambient",
        "realmforge:entity.illusioner.blink",
        "realmforge:entity.illusioner.cast",
        "realmforge:entity.illusioner.death",
        "realmforge:entity.illusioner.hurt",
        "realmforge:entity.illusioner.mirror",
        "realmforge:entity.illusioner.phase",
        "realmforge:entity.illusioner.silence",
        "realmforge:entity.illusioner.summon",
        "realmforge:entity.rubble_slime.attack",
        "realmforge:entity.rubble_slime.death",
        "realmforge:entity.rubble_slime.hurt",
        "realmforge:entity.rubble_slime.jump",
        "realmforge:entity.rubble_slime.land",
        "realmforge:entity.rubble_slime.split",
        "realmforge:spell.arcane_missiles.impact",
        "realmforge:spell.arcane_missiles.launch",
        "realmforge:spell.astone_boulder.form",
        "realmforge:spell.astone_boulder.impact",
        "realmforge:spell.astone_quake.rumble",
        "realmforge:spell.astone_rockfall.crack",
        "realmforge:spell.cast.instant",
        "realmforge:spell.cast.interrupt",
        "realmforge:spell.fireball.form",
        "realmforge:spell.fireball.impact",
        "realmforge:spell.frostbolt.form",
        "realmforge:spell.frostbolt.impact",
        "realmforge:spell.reckless_strike.hit",
        "realmforge:spell.reckless_strike.swing",
        "realmforge:spell.shield_bash.hit",
        "realmforge:spell.shield_bash.swing",
        "realmforge:spell.slam.hit",
        "realmforge:spell.slam.swing",
        "realmforge:spell.stoneform.form",
        "realmforge:spell.stoneform.impact",
    ]
    # Every event plays our own files now (RLM-445, RLM-621), and every file is in the copied art/sounds/; only the
    # Illusioner's are vanilla's until his own are picked (RLM-834).
    assert all(
        (ref.file is None) == (entry.model.id == "illusioner")
        for entry in content.sounds
        for e in entry.model.events.values()
        for ref in e.sounds
    )
    assert all(universe.contains("minecraft:sound_event", sound) for sound in ids)


def test_stoneforms_forming_sound_ends_before_its_stone_flies(repo: RepoPaths) -> None:
    content, _ = load_and_validate(repo)
    (spell,) = (e.model for e in content.spells if e.model.id == "stoneform")
    (group,) = (e.model for e in content.sounds if e.model.id == "stoneform")
    for ref in group.events["form"].sounds:
        seconds = ogg_info((repo.root / "art" / "sounds" / f"{ref.file}.ogg").read_bytes()).seconds
        assert 0 < seconds <= spell.cast.duration_seconds, ref.file


def test_an_event_becomes_its_registration_its_sounds_json_entry_and_its_subtitle(repo: RepoPaths) -> None:
    sounds(repo, "test_rock", ROCK)
    files = generate(repo)
    entry = json.loads(files[SOUNDS_JSON])["entity.test_rock.hurt"]
    assert entry == {
        "subtitle": "subtitles.realmforge.entity.test_rock.hurt",
        "sounds": [
            {"name": "minecraft:block.deepslate.break", "type": "event", "pitch": 0.8},
            {"name": "minecraft:entity.iron_golem.hurt", "type": "event", "volume": 0.5},
        ],
    }
    assert json.loads(files[LANG])["subtitles.realmforge.entity.test_rock.hurt"] == "Rock cracks"
    registrations = files[REGISTRATIONS].decode()
    assert 'ENTITY_TEST_ROCK_HURT =\n            register("entity.test_rock.hurt");' in registrations
    assert "SoundEvent.createVariableRangeEvent(Realmforge.id(path))" in registrations


def test_a_mob_may_play_our_event(repo: RepoPaths) -> None:
    sounds(repo, "test_rock", ROCK)
    write(
        repo.content / "mobs" / "test_rock.yaml",
        "id: test_rock\nname: {en_us: Test Rock}\narchetype: melee\nsize: {width: 1, height: 1}\n"
        "attributes: {max_health: 10, attack_damage: 1, movement_speed: 0.2}\nmodel: {color: '#808080'}\n"
        "sounds: {hurt: realmforge:entity.test_rock.hurt}\n",
    )
    load_and_validate(repo)


def test_an_event_plays_only_vanilla_events_that_exist(repo: RepoPaths) -> None:
    sounds(
        repo,
        "test_rock",
        ROCK.replace("minecraft:block.deepslate.break", "realmforge:entity.hewn_sentinel.hurt").replace(
            "minecraft:entity.iron_golem.hurt", "minecraft:entity.iron_golem.hurts"
        ),
    )
    problems = problems_for(repo)
    assert any(
        "events.hurt.sounds.0.event: realmforge:entity.hewn_sentinel.hurt: an event plays vanilla sound events"
        in p
        for p in problems
    ), problems
    assert any(
        "events.hurt.sounds.1.event: unknown id 'minecraft:entity.iron_golem.hurts'" in p for p in problems
    )


@pytest.mark.parametrize(
    ("fields", "expected"),
    [
        ({"category": "music"}, "Input should be 'entity', 'block', 'item', 'spell', 'ambient' or 'ui'"),
        ({"events": {}}, "at least 1 item"),
        ({"events": {"Hurt": {"subtitle": {"en_us": "x"}, "sounds": [{"event": "minecraft:a"}]}}}, "pattern"),
        ({"events": {"hurt": {"subtitle": {"en_us": "x"}, "sounds": []}}}, "at least 1 item"),
        (
            {
                "events": {
                    "hurt": {"subtitle": {"en_us": "x"}, "sounds": [{"event": "minecraft:a", "pitch": 3}]}
                }
            },
            "less than or equal to 2",
        ),
        (
            {
                "events": {
                    "hurt": {"subtitle": {"en_us": "x"}, "sounds": [{"event": "minecraft:a", "volume": 0}]}
                }
            },
            "greater than 0",
        ),
    ],
)
def test_invalid_sound_groups_are_rejected(fields: dict, expected: str) -> None:
    data = {
        "id": "test_rock",
        "category": "entity",
        "events": {"hurt": {"subtitle": {"en_us": "Rock cracks"}, "sounds": [{"event": "minecraft:a"}]}},
        **fields,
    }
    with pytest.raises(ValueError, match=expected):
        SoundGroupDef.model_validate(data)


def test_the_subtitles_group_is_the_sounds(repo: RepoPaths) -> None:
    write(repo.content / "texts" / "subtitles.yaml", "id: subtitles\ntexts:\n  rock: {en_us: Rock}\n")
    problems = problems_for(repo)
    assert any("content/sounds/" in p for p in problems), problems


def test_keys() -> None:
    group = SoundGroupDef.model_validate(
        {
            "id": "x",
            "category": "spell",
            "events": {"form": {"subtitle": {"en_us": "y"}, "sounds": [{"event": "a:b"}]}},
        }
    )
    assert sound_id(group, "form") == "realmforge:spell.x.form"
    assert subtitle_key(group, "form") == "subtitles.realmforge.spell.x.form"
